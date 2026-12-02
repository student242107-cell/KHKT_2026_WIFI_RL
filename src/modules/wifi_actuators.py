import logging
import re
from typing import Any, Dict, Optional, Tuple

import paramiko

from src.modules.radio_utils import (
    bss_color_for_ip,
    parse_airtime_flags,
    parse_aql_txq_limit,
    parse_hostapd_conf,
    parse_iw_info,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

LAST_APPLY_REPORT: Dict[str, Dict[str, Any]] = {}
HW_CAPABILITY: Dict[str, Dict[str, Any]] = {}


def _exec_ssh(
    ap_ip: str,
    username: str,
    password: str,
    command: str,
    timeout: int = 40,
) -> Tuple[int, str, str]:
    """Thực thi lệnh SSH và trả về `(exit_code, stdout, stderr)` (`exit_code=-1` nếu lỗi kết nối)."""
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        ssh.connect(ap_ip, username=username, password=password, timeout=8)
        _, stdout, stderr = ssh.exec_command(command, timeout=timeout)
        exit_status = stdout.channel.recv_exit_status()
        out_msg = stdout.read().decode("utf-8", errors="ignore")
        err_msg = stderr.read().decode("utf-8", errors="ignore").strip()
        return exit_status, out_msg, err_msg
    except Exception as e:
        logging.error(f"[-] Lỗi kết nối SSH tới {ap_ip}: {e}")
        return -1, "", str(e)
    finally:
        ssh.close()


def _exec_ssh_command(ap_ip, username, password, command, timeout: int = 40) -> bool:
    """Thực thi lệnh SSH, chỉ trả `True` khi `exit_status == 0`."""
    rc, _, err = _exec_ssh(ap_ip, username, password, command, timeout=timeout)
    if rc != 0:
        if err:
            logging.warning(f"[SSH Err - {ap_ip} (rc={rc})]: {err}")
        elif rc > 0:
            logging.warning(f"[SSH Err - {ap_ip}]: lệnh thoát với mã {rc}")
        return False
    return True


def _exec_ssh_output(ap_ip, username, password, command, timeout: int = 20) -> str:
    """Thực thi lệnh SSH và trả về chuỗi stdout (rỗng nếu lỗi kết nối)."""
    rc, out, err = _exec_ssh(ap_ip, username, password, command, timeout=timeout)
    if rc != 0 and err:
        logging.warning(f"[SSH Output Warn - {ap_ip} (rc={rc})]: {err}")
    return out.strip()


def compute_adaptive_aql(bandwidth="HE20", p_c=0.0, airtime_util=0.0, sta_count=1):
    """
    Tính toán Dynamic Adaptive AQL (Airtime Queue Limit):
    - Khi bão UDP hoặc nghẽn mạng nặng (`p_c > 0.20` hoặc `airtime_util > 0.50` hoặc `STAs >= 80`):
      Ép `aql_low = 1200us` (`aql_high = 2400us`, `aql_threshold = 12000us`) để triệt tiêu Bufferbloat.
    - Bình thường: HE20 -> 1600us, HE40 -> 2400us, HE80 -> 3200us.
    """
    try:
        is_congestion = (float(p_c) > 0.20) or (float(airtime_util) > 0.50) or (int(sta_count) >= 80)
        if is_congestion:
            return 1200
        if bandwidth == "HE20":
            return 1600
        elif bandwidth == "HE40":
            return 2400
        else:
            return 3200
    except Exception as e:
        logging.warning(f"[AQL] Lỗi tính toán adaptive AQL: {e}. Fallback về 1600us.")
        return 1600


def _extract_section(raw_out: str, marker: str) -> str:
    pattern = rf"==={re.escape(marker)}===\s*(.*?)(?=\n===[A-Z0-9_]+===|\Z)"
    m = re.search(pattern, raw_out, re.DOTALL)
    return m.group(1).strip() if m else ""


def _parse_rc_flags(raw_out: str) -> Dict[str, int]:
    flags: Dict[str, int] = {}
    for k, v in re.findall(r"\b(RC_[A-Z0-9_]+|RELOAD_DONE|RELOAD_SEC)=(\d+)", raw_out):
        flags[k] = int(v)
    return flags


def analyze_apply_readback(raw_out: str, expected: Dict[str, Any]) -> Dict[str, Any]:
    """
    Phân tích output đọc lại sau `apply_ai_profile_atomic` thành báo cáo kiểm chứng có cấu trúc:
      - `required_checks`: `channel`, `width_mhz`, `beacon_int` (quyết định `required_ok`)
      - `advisory_checks`: `he_su_beamformer`, `he_bss_color`, `obss_pd`, `aql_be`, `airtime_flags`, `txpower`
    """
    iw_info = parse_iw_info(_extract_section(raw_out, "IWINFO"))
    hapd_conf = parse_hostapd_conf(_extract_section(raw_out, "HAPD"))
    aql_table = parse_aql_txq_limit(_extract_section(raw_out, "AQL"))
    atf_raw = _extract_section(raw_out, "ATF").strip()
    txp_raw = _extract_section(raw_out, "TXP").strip()
    rc_flags = _parse_rc_flags(raw_out)

    required_checks = {
        "channel": iw_info.get("channel") == expected["channel"],
        "width_mhz": iw_info.get("width_mhz") == expected["width_mhz"],
        "beacon_int": hapd_conf.get("beacon_int") == str(expected["beacon_int"]),
    }

    expected_atf_int = 3 if expected["enable_atf"] else 0
    parsed_atf = parse_airtime_flags(atf_raw)

    exp_obss = expected.get("obss_pd_offset")
    if exp_obss is None:
        obss_ok = True
    else:
        try:
            sr_ctrl_val: Optional[int] = int(hapd_conf["he_spr_sr_control"])
        except (KeyError, TypeError, ValueError):
            sr_ctrl_val = None
        # OpenWrt 25.12 hostapd.uc tự OR bit 0 (PSR Disallowed) với bit 2 (Non-SRG OBSS-PD) -> 5
        obss_ok = (sr_ctrl_val is not None) and ((sr_ctrl_val & 4) != 0) and (
            int(exp_obss) == 0
            or hapd_conf.get("he_spr_non_srg_obss_pd_max_offset") == str(int(exp_obss))
        )

    iw_tx = iw_info.get("txpower_dbm")
    tx_ok = (iw_tx is not None) and (abs(iw_tx - float(expected["tx_power_dbm"])) <= 0.5)

    bf_str = str(expected["bf_val"])
    mu_bf_ok = (hapd_conf.get("he_mu_beamformer") == bf_str) if "he_mu_beamformer" in hapd_conf else True

    advisory_checks = {
        "he_su_beamformer": hapd_conf.get("he_su_beamformer") == bf_str,
        "he_mu_beamformer": mu_bf_ok,
        "he_bss_color": hapd_conf.get("he_bss_color") == str(expected["he_bss_color"]),
        "obss_pd": obss_ok,
        "aql_be": (
            aql_table.get("BE") == (expected["aql_low"], expected["aql_high"])
            and rc_flags.get("RC_AQL_LIMIT", 1) == 0
            and rc_flags.get("RC_AQL_THRESH", 1) == 0
        ),
        "airtime_flags": (parsed_atf == expected_atf_int) and (rc_flags.get("RC_ATF", 1) == 0),
        "txpower": tx_ok,
    }

    required_ok = all(required_checks.values())
    warnings = []
    if not tx_ok:
        warnings.append(f"HOT_TXPOWER_UNVERIFIED(got={iw_tx},want={expected['tx_power_dbm']})")
    if not advisory_checks["obss_pd"]:
        warnings.append(
            f"OBSS_PD_UNAPPLIED(sr_ctrl={hapd_conf.get('he_spr_sr_control')},"
            f"offset={hapd_conf.get('he_spr_non_srg_obss_pd_max_offset')})"
        )
    if not advisory_checks["aql_be"]:
        warnings.append(f"AQL_BE_MISMATCH(got={aql_table.get('BE')})")
    if not advisory_checks["airtime_flags"]:
        warnings.append(f"ATF_MISMATCH(parsed={parsed_atf},raw={atf_raw!r})")
    if not advisory_checks["he_bss_color"]:
        warnings.append(f"BSS_COLOR_MISMATCH(got={hapd_conf.get('he_bss_color')})")
    if not advisory_checks["he_su_beamformer"]:
        warnings.append(f"BF_MISMATCH(got={hapd_conf.get('he_su_beamformer')})")
    if not advisory_checks["he_mu_beamformer"]:
        warnings.append(f"MU_BF_MISMATCH(got={hapd_conf.get('he_mu_beamformer')})")

    return {
        "required_ok": required_ok,
        "required_checks": required_checks,
        "advisory_checks": advisory_checks,
        "warnings": warnings,
        "iw_info": iw_info,
        "hostapd_conf": hapd_conf,
        "aql_table": aql_table,
        "airtime_flags": atf_raw,
        "debugfs_txp": txp_raw,
        "rc_flags": rc_flags,
        "reload_done": bool(rc_flags.get("RELOAD_DONE", 0)),
        "reload_sec": rc_flags.get("RELOAD_SEC", 0),
    }


def apply_ai_profile_atomic(
    ap_ip, username, password,
    radio_band="radio1", interface="phy1-ap0",
    channel=44, bandwidth="HE20", tx_power_dbm=18,
    beacon_int=80, enable_bf=True,
    aql_limit=None, enable_atf=True,
    obss_pd_offset=None,
    he_bss_color: Optional[int] = None,
    verify: bool = True,
):
    """
    Thực thi nguyên tử 6 chiều cấu hình (chiều thứ 7 MCS Ceiling chạy qua `apply_mcs_ceiling`) +
    AQL / Airtime Flags trực tiếp trên kernel `mac80211` / driver `mt76`:
      - Dynamic AQL: `echo "$ac $low $high" > aql_txq_limit` (`ac in 1 2 3`) và 1 số vào `aql_threshold`.
      - Airtime Fairness: `echo 3|0 > /sys/kernel/debug/ieee80211/<phy>/airtime_flags` (không còn dùng file cũ `airtime_fairness`).
      - mac80211 iTXQ FQ-CoDel chạy mặc định trong kernel (không phụ thuộc gói `tc`).
      - Mỗi lần ghi xong đều đọc lại `iw dev info`, `hostapd-<phy>.conf` và `debugfs` để xác minh hiệu lực thật.
    """
    try:
        bf_val = 1 if enable_bf else 0
        phy_idx = "phy1" if ("1" in radio_band or "1" in interface) else "phy0"
        tx_mbm = int(round(float(tx_power_dbm) * 100))
        color_val = int(he_bss_color) if he_bss_color is not None else bss_color_for_ip(ap_ip)
        color_val = max(1, min(63, color_val))

        actual_bw = "HE20" if (int(channel) == 165 and bandwidth in ("HE40", "HE80")) else bandwidth
        width_mhz = 20 if actual_bw == "HE20" else (40 if actual_bw == "HE40" else 80)

        if aql_limit is None:
            aql_limit = 1600 if actual_bw == "HE20" else (2400 if actual_bw == "HE40" else 3200)
        aql_low = int(aql_limit)
        aql_high = int(aql_limit) * 2
        aql_thresh = 12000 if aql_low <= 1200 else 24000
        atf_val = 3 if enable_atf else 0

        if obss_pd_offset is not None:
            obss_off = int(max(0, min(20, int(obss_pd_offset))))
            obss_get = (
                f"CUR_SR=$(uci -q get wireless.{radio_band}.he_spr_sr_control); "
                f"CUR_OBSS=$(uci -q get wireless.{radio_band}.he_spr_non_srg_obss_pd_max_offset); "
            )
            obss_set = (
                f"uci set wireless.{radio_band}.he_spr_sr_control='4'; "
                f"uci set wireless.{radio_band}.he_spr_non_srg_obss_pd_max_offset='{obss_off}'; "
            )
            obss_cmp = f" || [ \"$CUR_SR\" != \"4\" ] || [ \"$CUR_OBSS\" != \"{obss_off}\" ]"
        else:
            obss_off = None
            obss_get, obss_set, obss_cmp = "", "", ""

        dbg_dir = f"/sys/kernel/debug/ieee80211/{phy_idx}"
        hapd_conf_path = f"/var/run/hostapd-{phy_idx}.conf"

        cmd = (
            f"CUR_CH=$(uci -q get wireless.{radio_band}.channel); "
            f"CUR_BW=$(uci -q get wireless.{radio_band}.htmode); "
            f"CUR_BCN=$(uci -q get wireless.{radio_band}.beacon_int); "
            f"CUR_BF=$(uci -q get wireless.{radio_band}.he_su_beamformer); "
            f"CUR_MUBF=$(uci -q get wireless.{radio_band}.he_mu_beamformer); "
            f"CUR_COL=$(uci -q get wireless.{radio_band}.he_bss_color); "
            f"{obss_get}"
            f"uci set wireless.{radio_band}.channel='{channel}'; "
            f"uci set wireless.{radio_band}.htmode='{actual_bw}'; "
            f"uci set wireless.{radio_band}.txpower='{tx_power_dbm}'; "
            f"uci set wireless.{radio_band}.beacon_int='{beacon_int}'; "
            f"uci set wireless.{radio_band}.he_bss_color='{color_val}'; "
            f"uci set wireless.{radio_band}.he_su_beamformer='{bf_val}'; "
            f"uci set wireless.{radio_band}.he_mu_beamformer='{bf_val}'; "
            f"uci set wireless.{radio_band}.su_beamformer='{bf_val}'; "
            f"uci set wireless.{radio_band}.mu_beamformer='{bf_val}'; "
            f"{obss_set}"
            f"uci -q delete wireless.{radio_band}.airtime_fairness || true; "
            f"uci -q delete wireless.default_{radio_band}.airtime_fairness || true; "
            f"uci commit wireless; "
            f"RELOAD_DONE=0; RELOAD_SEC=0; "
            f"if [ \"$CUR_CH\" != \"{channel}\" ] || [ \"$CUR_BW\" != \"{actual_bw}\" ] "
            f"|| [ \"$CUR_BCN\" != \"{beacon_int}\" ] || [ \"$CUR_BF\" != \"{bf_val}\" ] "
            f"|| [ \"$CUR_MUBF\" != \"{bf_val}\" ] || [ \"$CUR_COL\" != \"{color_val}\" ]{obss_cmp}; then "
            f"  RELOAD_DONE=1; "
            f"  wifi reload; "
            f"  i=0; "
            f"  while [ $i -lt 25 ]; do "
            f"    INF=$(iw dev {interface} info 2>/dev/null); "
            f"    if echo \"$INF\" | grep -q \"channel {channel} \" && echo \"$INF\" | grep -q \"width: {width_mhz} MHz\"; then "
            f"      break; "
            f"    fi; "
            f"    sleep 1; i=$((i + 1)); "
            f"  done; "
            f"  RELOAD_SEC=$i; "
            f"fi; "
            f"echo RELOAD_DONE=$RELOAD_DONE RELOAD_SEC=$RELOAD_SEC; "
            f"iw phy {phy_idx} set txpower fixed {tx_mbm}; echo RC_TXP_PHY=$?; "
            f"iw dev {interface} set txpower fixed {tx_mbm}; echo RC_TXP_DEV=$?; "
            f"echo {atf_val} > {dbg_dir}/airtime_flags; echo RC_ATF=$?; "
            f"echo 1 > {dbg_dir}/aql_enable; echo RC_AQL_EN=$?; "
            f"RC_AQL_LIMIT=0; "
            f"for ac in 1 2 3; do "
            f"  echo \"$ac {aql_low} {aql_high}\" > {dbg_dir}/aql_txq_limit || RC_AQL_LIMIT=1; "
            f"done; echo RC_AQL_LIMIT=$RC_AQL_LIMIT; "
            f"echo {aql_thresh} > {dbg_dir}/aql_threshold; echo RC_AQL_THRESH=$?; "
            f"iw phy {phy_idx} set txq limit 2048 2>/dev/null || true; "
            f"echo '===IWINFO==='; iw dev {interface} info; "
            f"echo '===HAPD==='; grep -E '^(channel|beacon_int|he_bss_color|he_su_beamformer|he_mu_beamformer|vht_capab|he_spr_sr_control|he_spr_non_srg_obss_pd_max_offset|he_oper_chwidth|vht_oper_chwidth)=' {hapd_conf_path} 2>/dev/null || true; "
            f"echo '===AQL==='; cat {dbg_dir}/aql_txq_limit 2>/dev/null || true; "
            f"echo '===ATF==='; cat {dbg_dir}/airtime_flags 2>/dev/null || true; "
            f"echo '===TXP==='; cat {dbg_dir}/netdev:{interface}/user_power_level {dbg_dir}/netdev:{interface}/txpower 2>/dev/null || true"
        )

        rc, raw_out, err = _exec_ssh(ap_ip, username, password, cmd, timeout=45)
        if rc != 0:
            logging.error(f"[-] AP {ap_ip}: SSH thất bại trong apply_ai_profile_atomic (rc={rc}): {err}")
            LAST_APPLY_REPORT[ap_ip] = {"required_ok": False, "rc": rc, "stderr": err, "raw_out": raw_out}
            return False

        expected = {
            "channel": int(channel),
            "width_mhz": int(width_mhz),
            "beacon_int": int(beacon_int),
            "bf_val": int(bf_val),
            "he_bss_color": int(color_val),
            "obss_pd_offset": obss_off,
            "aql_low": aql_low,
            "aql_high": aql_high,
            "enable_atf": bool(enable_atf),
            "tx_power_dbm": float(tx_power_dbm),
        }
        report = analyze_apply_readback(raw_out, expected)
        report["rc"] = rc
        LAST_APPLY_REPORT[ap_ip] = report
        HW_CAPABILITY[ap_ip] = {
            "hot_txpower_ok": report["advisory_checks"]["txpower"],
            "obss_pd_ok": report["advisory_checks"]["obss_pd"],
            "aql_be_ok": report["advisory_checks"]["aql_be"],
            "airtime_flags_ok": report["advisory_checks"]["airtime_flags"],
            "he_bss_color_ok": report["advisory_checks"]["he_bss_color"],
        }

        if not verify:
            return True

        req_str = " ".join(f"{k}={'PASS' if v else 'FAIL'}" for k, v in report["required_checks"].items())
        adv_str = " ".join(f"{k}={'PASS' if v else 'WARN'}" for k, v in report["advisory_checks"].items())
        if report["warnings"]:
            logging.warning(f"   [HW-VERIFY {ap_ip}] Cảnh báo phụ: {', '.join(report['warnings'])}")

        if report["required_ok"]:
            logging.info(
                f"   [+] AP {ap_ip} ({radio_band}): CH={channel}, BW={actual_bw}, Tx={tx_power_dbm}dBm, "
                f"Bcn={beacon_int}ms, BF={'ON' if bf_val else 'OFF'}, Color={color_val}, "
                f"OBSS-off={obss_off} | mac80211 iTXQ FQ-CoDel (kernel default) + "
                f"AQL BE low/high={aql_low}/{aql_high}us | Req[{req_str}] Adv[{adv_str}]"
            )
            return True

        logging.error(
            f"   [!] AP {ap_ip} ({radio_band}) KHÔNG ĐẠT kiểm chứng bắt buộc: Req[{req_str}] | Adv[{adv_str}]"
        )
        return False
    except Exception as e:
        logging.error(f"[-] Ngoại lệ trong apply_ai_profile_atomic ({ap_ip}): {e}")
        return False


def apply_mcs_ceiling(ap_ip, username, password, interface="phy1-ap0", mcs_index=7):
    """
    Khóa trần HE-MCS qua `iw dev <if> set bitrates` (áp nóng, không reload).
      - `mcs_index >= 11`: gỡ giới hạn (`iw dev <if> set bitrates`).
      - Ngược lại: `iw dev <if> set bitrates he-mcs-5|he-mcs-2.4 1:0-N 2:0-N`.
    Trả về `True` chỉ khi lệnh thành công (`rc == 0`).
    """
    try:
        mcs = int(max(0, min(11, int(mcs_index))))
        band_key = "he-mcs-2.4" if ("phy0" in interface or interface.startswith("wlan0")) else "he-mcs-5"
        if mcs >= 11:
            cmd = f"iw dev {interface} set bitrates"
        else:
            cmd = f"iw dev {interface} set bitrates {band_key} 1:0-{mcs} 2:0-{mcs}"
        return _exec_ssh_command(ap_ip, username, password, cmd)
    except Exception as e:
        logging.warning(f"[MCS] Không áp được trần MCS cho {ap_ip}: {e}")
        return False


def get_teacher_active_clients(ap_ip, username, password, teacher_ssid="School_Teacher"):
    """
    Kiểm tra trực tiếp trên AP xem giao diện phát SSID `teacher_ssid` hiện có
    thiết bị nào đang kết nối và trả về danh sách MAC của các thiết bị đó.
    """
    cmd = (
        "for dev in $(iw dev | awk '$1==\"Interface\"{print $2}'); do "
        f"  ssid=$(iw dev \"$dev\" info | awk '$1==\"ssid\"{{$1=\"\"; sub(/^ /, \"\"); print}}'); "
        f"  if [ \"$ssid\" = \"{teacher_ssid}\" ]; then "
        "    iw dev \"$dev\" station dump | awk '$1==\"Station\"{print toupper($2)}'; "
        "  fi; "
        "done"
    )
    out = _exec_ssh_output(ap_ip, username, password, cmd)
    macs = [line.strip() for line in out.splitlines() if re.match(r"^([0-9A-F]{2}:){5}[0-9A-F]{2}$", line.strip())]
    return macs


def prune_unused_ssid(
    ap_ip,
    username,
    password,
    vap_section="teacher_5g",
    disable=True,
    radio_band="radio1",
    teacher_ssid="School_Teacher",
):
    """
    Quản lý vòng đời VAP `teacher_5g` (Dynamic VAP Pruning):
      - Nếu `disable=True`: kiểm tra chắc chắn `0` client GV trước khi tắt.
      - Đường chính trên OpenWrt chuẩn (`mac80211`/`netifd`): cập nhật UCI
        `wireless.<vap_section>.disabled` + `uci commit wireless` + `wifi reload`
        (chỉ dùng `hostapd_cli` nếu thực sự có mặt trong hệ thống), sau đó chờ tối đa 20s
        để kiểm chứng `teacher_ssid` xuất hiện/biến mất thực sự trong `iw dev`.
      - Chỉ thêm/bớt BSS; mức gián đoạn mạng Học sinh được đo bằng `scripts/verify_hardware_compat.py --active`.
    """
    if disable:
        active_macs = get_teacher_active_clients(ap_ip, username, password, teacher_ssid=teacher_ssid)
        if len(active_macs) > 0:
            logging.info(
                f"   [🛡️ USER-CENTRIC GUARD] Phát hiện {len(active_macs)} thiết bị GV ({active_macs}) "
                f"vẫn đang kết nối tại AP {ap_ip}. TUYỆT ĐỐI KHÔNG TẮT mạng {teacher_ssid}!"
            )
            return False

    val = "1" if disable else "0"
    state_str = "TẮT VAP" if disable else "BẬT VAP"
    expect_present = "0" if disable else "1"

    cmd = (
        f"CUR=$(uci -q get wireless.{vap_section}.disabled); "
        f"uci set wireless.{vap_section}.disabled='{val}'; "
        f"uci commit wireless; "
        f"if [ \"$CUR\" != \"{val}\" ]; then "
        f"  DONE=0; "
        f"  if which hostapd_cli >/dev/null 2>&1; then "
        f"    for dev in $(ls /var/run/hostapd/ 2>/dev/null); do "
        f"      s=$(iw dev \"$dev\" info 2>/dev/null | awk '$1==\"ssid\"{{$1=\"\"; sub(/^ /, \"\"); print}}'); "
        f"      if [ \"$s\" = \"{teacher_ssid}\" ]; then "
        f"        hostapd_cli -i \"$dev\" {'disable' if disable else 'enable'} 2>/dev/null | grep -q 'OK' && DONE=1; "
        f"      fi; "
        f"    done; "
        f"  fi; "
        f"  if [ \"$DONE\" -eq 0 ]; then "
        f"    wifi reload; "
        f"  fi; "
        f"fi; "
        f"OK_VAP=0; "
        f"i=0; "
        f"while [ $i -lt 20 ]; do "
        f"  FOUND=0; "
        f"  for dev in $(iw dev | awk '$1==\"Interface\"{{print $2}}'); do "
        f"    s=$(iw dev \"$dev\" info 2>/dev/null | awk '$1==\"ssid\"{{$1=\"\"; sub(/^ /, \"\"); print}}'); "
        f"    if [ \"$s\" = \"{teacher_ssid}\" ]; then FOUND=1; break; fi; "
        f"  done; "
        f"  if [ \"$FOUND\" = \"{expect_present}\" ]; then OK_VAP=1; break; fi; "
        f"  sleep 1; i=$((i + 1)); "
        f"done; "
        f"echo VAP_VERIFIED=$OK_VAP WAIT_SEC=$i"
    )
    rc, out, err = _exec_ssh(ap_ip, username, password, cmd, timeout=35)
    verified = (rc == 0) and ("VAP_VERIFIED=1" in out)
    if verified:
        logging.info(f"   [+] AP {ap_ip}: Đã {state_str} '{vap_section}' ({teacher_ssid}) & xác minh thành công.")
    else:
        logging.warning(f"   [!] AP {ap_ip}: {state_str} '{vap_section}' chưa được xác minh (rc={rc}, out={out!r}, err={err!r}).")
    return verified


def optimize_tx_power(ap_ip, username, password, radio_band="radio1", target_power_dbm=20):
    cmd = f"uci set wireless.{radio_band}.txpower='{target_power_dbm}' && uci commit wireless && wifi reload"
    return _exec_ssh_command(ap_ip, username, password, cmd)


def adjust_beacon_interval(ap_ip, username, password, radio_band="radio1", interval=100):
    cmd = f"uci set wireless.{radio_band}.beacon_int='{interval}' && uci commit wireless && wifi reload"
    return _exec_ssh_command(ap_ip, username, password, cmd)


def adaptive_bandwidth_fallback(ap_ip, username, password, radio_band="radio1", htmode="HE20"):
    cmd = f"uci set wireless.{radio_band}.htmode='{htmode}' && uci commit wireless && wifi reload"
    return _exec_ssh_command(ap_ip, username, password, cmd)


def ai_action_toggle_beamforming(ap_ip, username, password, radio_band="radio1", enable=True):
    val = "1" if enable else "0"
    cmd = (
        f"uci set wireless.{radio_band}.he_su_beamformer='{val}' && "
        f"uci set wireless.{radio_band}.he_mu_beamformer='{val}' && "
        f"uci set wireless.{radio_band}.su_beamformer='{val}' && "
        f"uci set wireless.{radio_band}.mu_beamformer='{val}' && "
        f"uci commit wireless && wifi reload"
    )
    return _exec_ssh_command(ap_ip, username, password, cmd)
