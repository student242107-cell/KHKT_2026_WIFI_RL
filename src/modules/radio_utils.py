"""Tiện ích parse dữ liệu phần cứng OpenWrt (`iw`, `hostapd.conf`, `debugfs`) và điều khiển kênh USB Monitor."""
import logging
import re
import subprocess
from typing import Any, Dict, List, Optional, Tuple


def parse_iw_info(text: str) -> Dict[str, Any]:
    """Trích xuất `ssid`, `addr`, `channel`, `width_mhz`, `txpower_dbm`, `wiphy` từ output `iw dev <if> info`."""
    info: Dict[str, Any] = {
        "ssid": None,
        "addr": None,
        "channel": None,
        "width_mhz": None,
        "txpower_dbm": None,
        "wiphy": None,
    }
    if not text:
        return info

    m_ssid = re.search(r"^\s*ssid\s+(.+)$", text, re.MULTILINE)
    if m_ssid:
        info["ssid"] = m_ssid.group(1).strip()

    m_addr = re.search(r"^\s*addr\s+([0-9a-fA-F:]{17})", text, re.MULTILINE)
    if m_addr:
        info["addr"] = m_addr.group(1).upper()

    m_ch = re.search(r"^\s*channel\s+(\d+)\s+\(\d+\s*MHz\)(?:,\s*width:\s*(\d+)\s*MHz)?", text, re.MULTILINE)
    if m_ch:
        info["channel"] = int(m_ch.group(1))
        if m_ch.group(2):
            info["width_mhz"] = int(m_ch.group(2))

    m_tx = re.search(r"^\s*txpower\s+([-\d.]+)\s*dBm", text, re.MULTILINE)
    if m_tx:
        info["txpower_dbm"] = float(m_tx.group(1))

    m_phy = re.search(r"^\s*wiphy\s+(\d+)", text, re.MULTILINE)
    if m_phy:
        info["wiphy"] = int(m_phy.group(1))

    return info


def parse_iw_dev_interfaces(text: str) -> List[Dict[str, Any]]:
    """
    Phân tích output `iw dev` thành danh sách dict cho từng interface:
    {`name`, `addr`, `ssid`, `channel`, `width_mhz`, `phy`}.
    """
    if not text:
        return []

    interfaces: List[Dict[str, Any]] = []
    current_phy: Optional[int] = None
    cur: Optional[Dict[str, Any]] = None

    for raw_line in text.splitlines():
        line = raw_line.strip()
        m_phy = re.match(r"^phy#(\d+)$", line)
        if m_phy:
            current_phy = int(m_phy.group(1))
            continue

        m_if = re.match(r"^Interface\s+(\S+)$", line)
        if m_if:
            if cur is not None:
                interfaces.append(cur)
            cur = {
                "name": m_if.group(1),
                "addr": None,
                "ssid": None,
                "channel": None,
                "width_mhz": None,
                "phy": current_phy,
            }
            continue

        if cur is None:
            continue

        m_addr = re.match(r"^addr\s+([0-9a-fA-F:]{17})$", line)
        if m_addr:
            cur["addr"] = m_addr.group(1).upper()
            continue

        m_ssid = re.match(r"^ssid\s+(.+)$", line)
        if m_ssid:
            cur["ssid"] = m_ssid.group(1).strip()
            continue

        m_ch = re.match(r"^channel\s+(\d+)\s+\(\d+\s*MHz\)(?:,\s*width:\s*(\d+)\s*MHz)?", line)
        if m_ch:
            cur["channel"] = int(m_ch.group(1))
            if m_ch.group(2):
                cur["width_mhz"] = int(m_ch.group(2))

    if cur is not None:
        interfaces.append(cur)

    return interfaces


def parse_aql_txq_limit(text: str) -> Dict[str, Any]:
    """
    Phân tích nội dung `/sys/kernel/debug/ieee80211/phy*/aql_txq_limit`.
    Trả về dict dạng `{"VO": (low, high), "VI": ..., "BE": ..., "BK": ..., "BC/MC": val}`.
    """
    result: Dict[str, Any] = {}
    if not text:
        return result

    for raw_line in text.splitlines():
        line = raw_line.strip()
        m_ac = re.match(r"^(VO|VI|BE|BK)\s+(\d+)\s+(\d+)$", line)
        if m_ac:
            result[m_ac.group(1)] = (int(m_ac.group(2)), int(m_ac.group(3)))
            continue
        m_bc = re.match(r"^(BC/MC)\s+(\d+)$", line)
        if m_bc:
            result["BC/MC"] = int(m_bc.group(2))

    return result


def parse_hostapd_conf(text: str) -> Dict[str, str]:
    """Phân tích các cặp `key=value` từ `/var/run/hostapd-phy*.conf`."""
    conf: Dict[str, str] = {}
    if not text:
        return conf

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        conf[k.strip()] = v.strip()
    return conf


def parse_iw_phy_channels(text: str) -> List[Dict[str, Any]]:
    """
    Phân tích danh sách kênh từ `iw phy phy<N> channels` hoặc `iw phy phy<N> info`:
    Dạng dòng: `* 5180 MHz [36] (23.0 dBm)` hoặc `* 5260 MHz [52] (20.0 dBm) (no IR, radar detection)`
    """
    channels: List[Dict[str, Any]] = []
    if not text:
        return channels

    for raw_line in text.splitlines():
        line = raw_line.strip()
        m = re.search(r"^\*\s+(\d+(?:\.\d+)?)\s+MHz\s+\[(\d+)\](.*)$", line)
        if not m:
            continue
        freq = float(m.group(1))
        ch = int(m.group(2))
        tail = m.group(3).lower()
        channels.append({
            "freq": freq,
            "channel": ch,
            "disabled": ("(disabled)" in tail) or ("disabled" in tail and "no ir" not in tail and "radar" not in tail),
            "no_ir": ("no ir" in tail) or ("passive scan" in tail),
            "radar": ("radar detection" in tail),
        })
    return channels


def set_monitor_channel(iface: str, ch: int) -> bool:
    """Chuyển kênh USB Wi-Fi Monitor Mode ưu tiên bằng `iw dev <if> set channel <ch>`, fallback `iwconfig`."""
    ch_str = str(int(ch))
    try:
        res_iw = subprocess.run(
            ["iw", "dev", iface, "set", "channel", ch_str],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        if res_iw.returncode == 0:
            return True
    except Exception:
        pass

    try:
        res_iwcfg = subprocess.run(
            ["iwconfig", iface, "channel", ch_str],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        if res_iwcfg.returncode == 0:
            return True
        logging.warning(
            f"[Monitor] Không đổi được kênh {ch} trên {iface}: "
            f"{(res_iwcfg.stderr or res_iwcfg.stdout).strip()}"
        )
    except Exception as e:
        logging.warning(f"[Monitor] Lỗi đổi kênh {ch} trên {iface}: {e}")
    return False


def list_usable_channels(iface: str, allow_no_ir: bool = True) -> List[int]:
    """Lấy danh sách số kênh hợp lệ của card USB Wi-Fi từ `iw phy phy<N> channels` (loại `disabled`)."""
    try:
        res_info = subprocess.run(
            ["iw", "dev", iface, "info"],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        wiphy = parse_iw_info(res_info.stdout).get("wiphy") if res_info.returncode == 0 else None
        if wiphy is None:
            return []

        phy_name = f"phy{wiphy}"
        res_ch = subprocess.run(
            ["iw", "phy", phy_name, "channels"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        raw_text = res_ch.stdout if (res_ch.returncode == 0 and res_ch.stdout.strip()) else ""
        if not raw_text:
            res_pinfo = subprocess.run(
                ["iw", "phy", phy_name, "info"],
                capture_output=True,
                text=True,
                timeout=3,
                check=False,
            )
            raw_text = res_pinfo.stdout if res_pinfo.returncode == 0 else ""

        parsed = parse_iw_phy_channels(raw_text)
        out: List[int] = []
        for entry in parsed:
            if entry["disabled"]:
                continue
            if not allow_no_ir and (entry["no_ir"] or entry["radar"]):
                continue
            if entry["channel"] not in out:
                out.append(entry["channel"])
        return out
    except Exception as e:
        logging.warning(f"[Monitor] Không liệt kê được kênh hỗ trợ cho {iface}: {e}")
        return []


def bss_color_for_ip(ip: str) -> int:
    """Sinh mã màu HE BSS Color phân biệt (1..63) ổn định từ octet cuối của IP quản trị AP."""
    try:
        last_octet = int(str(ip).strip().split(".")[-1])
    except Exception:
        last_octet = 1
    return (last_octet % 63) + 1


def parse_airtime_flags(text: str) -> Optional[int]:
    """
    Phân tích nội dung `/sys/kernel/debug/ieee80211/phy*/airtime_flags`:
      - Chuỗi rỗng `""` (nhân mac80211 khi cờ = 0) -> `0`
      - Chuỗi số nguyên thuần (`"3"`, `"0"`) -> `int`
      - Dạng bitmask nhãn (`"AIRTIME_TX\\t(1)\\nAIRTIME_RX\\t(2)"`) -> bitwise-OR các số trong ngoặc (`3`).
    """
    s = (text or "").strip()
    if s == "":
        return 0
    if re.fullmatch(r"\d+", s):
        return int(s)

    masks = [int(m) for m in re.findall(r"\((\d+)\)", s)]
    if masks:
        val = 0
        for m in masks:
            val |= m
        return val
    return None
