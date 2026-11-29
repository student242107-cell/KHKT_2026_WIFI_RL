"""Kiểm chứng độ tương thích phần cứng thực tế OpenWrt (`mt76`) & Sonoff S26AI."""
import argparse
import csv
import json
import os
import re
import sys
from typing import Any, Dict, List

_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

import yaml
from dotenv import load_dotenv

from src.modules import wifi_actuators as actuators
from src.modules.radio_utils import (
    bss_color_for_ip,
    parse_aql_txq_limit,
    parse_hostapd_conf,
    parse_iw_dev_interfaces,
    parse_iw_info,
)
from src.modules.telemetry import parse_station_rssi

load_dotenv()

CONFIG_PATH = "configs/network_config.yaml"
DEFAULT_OUT = "data/processed/hw_compat_report.json"


def _load_target_ips(ip_arg: str) -> List[str]:
    if ip_arg:
        return [x.strip() for x in ip_arg.split(",") if x.strip()]
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "r") as f:
            cfg = yaml.safe_load(f) or {}
        nodes = cfg.get("network_topology", {}).get("nodes", [])
        ips = [n["ip"] for n in nodes if n.get("ip")]
        if ips:
            return ips
    return [os.getenv("MASTER_ROUTER_IP", "192.168.2.1")]


def _split_markers(raw: str) -> Dict[str, str]:
    markers = re.findall(r"^===([A-Z0-9_]+)===$", raw, re.MULTILINE)
    out: Dict[str, str] = {}
    for idx, m in enumerate(markers):
        start_m = re.search(rf"^==={re.escape(m)}===$", raw, re.MULTILINE)
        if not start_m:
            continue
        start = start_m.end()
        if idx + 1 < len(markers):
            next_m = re.search(rf"^==={re.escape(markers[idx + 1])}===$", raw[start:], re.MULTILINE)
            end = start + next_m.start() if next_m else len(raw)
        else:
            end = len(raw)
        out[m] = raw[start:end].strip()
    return out


def _parse_connected_times(station_text: str) -> Dict[str, int]:
    res: Dict[str, int] = {}
    cur_mac = None
    for line in station_text.splitlines():
        m_st = re.match(r"^Station\s+([0-9a-fA-F:]{17})", line.strip())
        if m_st:
            cur_mac = m_st.group(1).upper()
            continue
        m_ct = re.search(r"connected time:\s*(\d+)\s*seconds", line)
        if m_ct and cur_mac:
            res[cur_mac] = int(m_ct.group(1))
    return res


def inspect_ap_readonly(ip: str, user: str, pwd: str) -> Dict[str, Any]:
    cmd = (
        "echo '===RELEASE==='; cat /etc/openwrt_release 2>/dev/null || true; "
        "echo '===IWDEV==='; iw dev 2>/dev/null || true; "
        "echo '===IWINFO5G==='; iw dev phy1-ap0 info 2>/dev/null || true; "
        "echo '===STATIONS==='; "
        "for dev in $(ls /sys/class/net/ 2>/dev/null | grep -E '^phy[01]-ap'); do "
        "  echo \"-- $dev --\"; iw dev \"$dev\" station dump 2>/dev/null || true; "
        "done; "
        "echo '===SURVEY5G==='; iw dev phy1-ap0 survey dump 2>/dev/null || true; "
        "echo '===DBG_PHY1==='; "
        "for f in rate_ctrl_alg aql_txq_limit aql_threshold aql_enable airtime_flags aqm; do "
        "  echo \"[$f]\"; cat /sys/kernel/debug/ieee80211/phy1/$f 2>/dev/null || echo 'MISSING'; "
        "done; "
        "echo '===MURU==='; head -n 80 /sys/kernel/debug/ieee80211/phy1/mt76/muru_stats 2>/dev/null || echo 'MISSING'; "
        "echo '===TXSTATS==='; head -n 60 /sys/kernel/debug/ieee80211/phy1/mt76/tx_stats 2>/dev/null || echo 'MISSING'; "
        "echo '===HESPR==='; grep -rn 'he_spr' /usr/share/schema /lib/netifd /usr/share/hostap /usr/share/ucode 2>/dev/null | head -n 20 || true; "
        "echo '===HAPD==='; grep -E '^(channel|beacon_int|he_bss_color|he_su_beamformer|he_mu_beamformer|vht_capab|he_spr_sr_control|he_spr_non_srg_obss_pd_max_offset|he_oper_chwidth|vht_oper_chwidth)=' /var/run/hostapd-phy1.conf 2>/dev/null || true; "
        "echo '===PKGS==='; (apk info 2>/dev/null || opkg list-installed 2>/dev/null) | grep -E '^(wpad|hostapd|iw|dnsmasq|firewall|dropbear|kmod-mt76)' || true; "
        "echo '===OVERLAY==='; df -h /overlay 2>/dev/null || true; "
        "echo '===TOOLS==='; which hostapd_cli tc pgrep pkill ubus jsonfilter 2>&1 || true; "
        "echo '===UBUS_HAPD==='; ubus list 'hostapd.*' 2>/dev/null || true; "
        "echo '===TXP==='; "
        "echo -n 'user_power_level='; cat /sys/kernel/debug/ieee80211/phy1/netdev:phy1-ap0/user_power_level 2>/dev/null || echo 'MISSING'; "
        "echo -n 'txpower='; cat /sys/kernel/debug/ieee80211/phy1/netdev:phy1-ap0/txpower 2>/dev/null || echo 'MISSING'"
    )
    rc, raw_out, err = actuators._exec_ssh(ip, user, pwd, cmd, timeout=25)
    sec = _split_markers(raw_out)

    iw_ifaces = parse_iw_dev_interfaces(sec.get("IWDEV", ""))
    iw_5g = parse_iw_info(sec.get("IWINFO5G", ""))
    hapd_conf = parse_hostapd_conf(sec.get("HAPD", ""))

    dbg = sec.get("DBG_PHY1", "")
    aql_block = ""
    if "[aql_txq_limit]" in dbg:
        aql_block = dbg.split("[aql_txq_limit]", 1)[1].split("[", 1)[0]
    aql_table = parse_aql_txq_limit(aql_block)

    stations_txt = sec.get("STATIONS", "")
    part_5g = stations_txt.split("-- phy1-ap0 --", 1)[1].split("-- phy", 1)[0] if "-- phy1-ap0 --" in stations_txt else ""
    rssi_5g = parse_station_rssi(part_5g)

    noise_5g = None
    active_ms, busy_ms = 0, 0
    for blk in sec.get("SURVEY5G", "").split("Survey data from"):
        if "[in use]" in blk:
            nm = re.search(r"noise:\s*([-\d]+)", blk)
            am = re.search(r"channel active time:\s*(\d+)", blk)
            bm = re.search(r"channel busy time:\s*(\d+)", blk)
            if nm:
                noise_5g = float(nm.group(1))
            if am:
                active_ms = int(am.group(1))
            if bm:
                busy_ms = int(bm.group(1))
            break

    return {
        "ip": ip,
        "ssh_rc": rc,
        "ssh_err": err,
        "interfaces": iw_ifaces,
        "phy1_info": iw_5g,
        "hostapd_conf": hapd_conf,
        "aql_table": aql_table,
        "observed_5g": {
            "sta_count": len(re.findall(r"^Station\s+", part_5g, re.MULTILINE)),
            "rssi_list_dbm": rssi_5g,
            "noise_floor_dbm": noise_5g,
            "survey_active_ms": active_ms,
            "survey_busy_ms": busy_ms,
        },
        "debugfs_phy1": dbg,
        "muru_stats": sec.get("MURU", ""),
        "tx_stats": sec.get("TXSTATS", ""),
        "he_spr_schema": sec.get("HESPR", ""),
        "tools": sec.get("TOOLS", ""),
        "ubus_hostapd": sec.get("UBUS_HAPD", ""),
        "installed_pkgs": sec.get("PKGS", ""),
        "overlay_df": sec.get("OVERLAY", ""),
        "txp_debugfs": sec.get("TXP", ""),
        "release": sec.get("RELEASE", ""),
    }


def run_active_checks(ip: str, user: str, pwd: str) -> Dict[str, Any]:
    snap_cmd = (
        "for k in channel htmode txpower beacon_int he_su_beamformer he_mu_beamformer su_beamformer mu_beamformer he_bss_color he_spr_sr_control he_spr_non_srg_obss_pd_max_offset; do "
        "  echo \"$k=$(uci -q get wireless.radio1.$k)\"; "
        "done; "
        "echo \"teacher_disabled=$(uci -q get wireless.teacher_5g.disabled)\""
    )
    _, snap_raw, _ = actuators._exec_ssh(ip, user, pwd, snap_cmd, timeout=15)
    snap: Dict[str, str] = {}
    for line in snap_raw.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            snap[k.strip()] = v.strip()

    results: Dict[str, Any] = {"snapshot": snap, "tests": {}}
    try:
        # (a) Tx nong 17 dBm
        _, out_txp, _ = actuators._exec_ssh(
            ip, user, pwd,
            "iw phy phy1 set txpower fixed 1700; iw dev phy1-ap0 set txpower fixed 1700; "
            "iw dev phy1-ap0 info; "
            "cat /sys/kernel/debug/ieee80211/phy1/netdev:phy1-ap0/user_power_level "
            "/sys/kernel/debug/ieee80211/phy1/netdev:phy1-ap0/txpower 2>/dev/null || true",
            timeout=15,
        )
        txp_info = parse_iw_info(out_txp)
        results["tests"]["hot_txpower_17dbm"] = {
            "pass": txp_info.get("txpower_dbm") == 17.0,
            "iw_txpower_dbm": txp_info.get("txpower_dbm"),
            "raw": out_txp.strip(),
        }

        # (b) AQL 3-cot + 1-so threshold
        _, out_aql, _ = actuators._exec_ssh(
            ip, user, pwd,
            "for ac in 1 2 3; do echo \"$ac 1600 3200\" > /sys/kernel/debug/ieee80211/phy1/aql_txq_limit; done; "
            "echo 24000 > /sys/kernel/debug/ieee80211/phy1/aql_threshold; "
            "cat /sys/kernel/debug/ieee80211/phy1/aql_txq_limit",
            timeout=15,
        )
        aql_tab = parse_aql_txq_limit(out_aql)
        results["tests"]["aql_readback"] = {
            "pass": aql_tab.get("BE") == (1600, 3200),
            "aql_table": aql_tab,
        }

        # (c) MCS ceiling 7 roi reset
        mcs_ok = actuators.apply_mcs_ceiling(ip, user, pwd, "phy1-ap0", 7)
        mcs_rst = actuators.apply_mcs_ceiling(ip, user, pwd, "phy1-ap0", 11)
        results["tests"]["mcs_ceiling_7"] = {"pass": bool(mcs_ok and mcs_rst), "set_ok": mcs_ok, "reset_ok": mcs_rst}

        # (d) Full profile reload + STA connected_time check
        sta_before_raw = actuators._exec_ssh_output(ip, user, pwd, "iw dev phy1-ap0 station dump 2>/dev/null || true")
        ct_before = _parse_connected_times(sta_before_raw)
        prof_ok = actuators.apply_ai_profile_atomic(
            ap_ip=ip, username=user, password=pwd,
            radio_band="radio1", interface="phy1-ap0",
            channel=44, bandwidth="HE40", tx_power_dbm=17,
            beacon_int=300, enable_bf=False, aql_limit=1600,
            enable_atf=True, obss_pd_offset=10, he_bss_color=bss_color_for_ip(ip),
        )
        sta_after_raw = actuators._exec_ssh_output(ip, user, pwd, "iw dev phy1-ap0 station dump 2>/dev/null || true")
        ct_after = _parse_connected_times(sta_after_raw)
        results["tests"]["full_profile_reload"] = {
            "pass": bool(prof_ok),
            "report": actuators.LAST_APPLY_REPORT.get(ip),
            "sta_connected_before_s": ct_before,
            "sta_connected_after_s": ct_after,
        }

        # (e) VAP pruning (neu UCI co section teacher_5g)
        rc_vap, has_vap, _ = actuators._exec_ssh(ip, user, pwd, "uci -q get wireless.teacher_5g", timeout=10)
        if rc_vap == 0 and has_vap.strip():
            ct_stu_before = _parse_connected_times(
                actuators._exec_ssh_output(ip, user, pwd, "iw dev phy1-ap0 station dump 2>/dev/null || true")
            )
            on_ok = actuators.prune_unused_ssid(ip, user, pwd, vap_section="teacher_5g", disable=False)
            off_ok = actuators.prune_unused_ssid(ip, user, pwd, vap_section="teacher_5g", disable=True)
            ct_stu_after = _parse_connected_times(
                actuators._exec_ssh_output(ip, user, pwd, "iw dev phy1-ap0 station dump 2>/dev/null || true")
            )
            results["tests"]["vap_pruning"] = {
                "pass": bool(on_ok and off_ok),
                "enable_ok": on_ok,
                "disable_ok": off_ok,
                "student_sta_before_s": ct_stu_before,
                "student_sta_after_s": ct_stu_after,
            }
        else:
            results["tests"]["vap_pruning"] = {"skipped": True, "reason": "teacher_5g chưa có trong UCI"}
    finally:
        # Khoi phuc snapshot goc
        restore_cmds = []
        for k in (
            "channel",
            "htmode",
            "txpower",
            "beacon_int",
            "he_su_beamformer",
            "he_mu_beamformer",
            "su_beamformer",
            "mu_beamformer",
            "he_bss_color",
            "he_spr_sr_control",
            "he_spr_non_srg_obss_pd_max_offset",
        ):
            v = snap.get(k, "")
            if v:
                restore_cmds.append(f"uci set wireless.radio1.{k}='{v}'")
            else:
                restore_cmds.append(f"uci -q delete wireless.radio1.{k} || true")
        if snap.get("teacher_disabled", "") in ("0", "1"):
            restore_cmds.append(f"uci set wireless.teacher_5g.disabled='{snap['teacher_disabled']}'")
        restore_cmds.extend([
            "uci commit wireless",
            "wifi reload",
            "sleep 3",
            "for ac in 0 1 2 3; do echo \"$ac 5000 12000\" > /sys/kernel/debug/ieee80211/phy1/aql_txq_limit 2>/dev/null || true; done",
            "echo 24000 > /sys/kernel/debug/ieee80211/phy1/aql_threshold 2>/dev/null || true",
            "iw dev phy1-ap0 set bitrates 2>/dev/null || true",
            "iw dev phy1-ap0 info",
        ])
        rc_rst, rst_out, _ = actuators._exec_ssh(ip, user, pwd, "; ".join(restore_cmds), timeout=35)
        results["restored_iw_info"] = parse_iw_info(rst_out)
        results["restore_rc"] = rc_rst

    return results


def _write_csv_summary(full_report: Dict[str, Any], csv_path: str) -> None:
    """Xuất bảng tóm tắt kiểm chứng phần cứng ra file CSV song song với JSON."""
    headers = [
        "AP_IP",
        "OpenWrt_Release",
        "Channel_5G",
        "Width_MHz",
        "TxPower_dBm",
        "STA_Count_5G",
        "Noise_Floor_dBm",
        "AQL_BE",
        "Has_Hostapd_CLI",
        "Hot_TxPower_Pass",
        "AQL_Readback_Pass",
        "MCS_Ceiling_Pass",
        "Full_Profile_Pass",
        "VAP_Pruning_Pass",
        "Warnings",
    ]
    out_dir = os.path.dirname(csv_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    def _test_status(tests_dict: Dict[str, Any], key: str) -> str:
        if not tests_dict or key not in tests_dict:
            return "SKIPPED"
        entry = tests_dict[key]
        if entry.get("skipped"):
            return "SKIPPED"
        return "PASS" if entry.get("pass") else "FAIL"

    with open(csv_path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for ip, ap_data in full_report.get("aps", {}).items():
            ro = ap_data.get("readonly", {})
            phy1 = ro.get("phy1_info", {})
            obs5 = ro.get("observed_5g", {})
            aql_be = ro.get("aql_table", {}).get("BE")
            rel_line = ""
            for ln in str(ro.get("release", "")).splitlines():
                if ln.startswith("DISTRIB_DESCRIPTION="):
                    rel_line = ln.split("=", 1)[1].strip("'\"")
                    break
            has_cli = "hostapd_cli" in str(ro.get("tools", ""))

            tests = ap_data.get("active", {}).get("tests", {})
            warnings_list = tests.get("full_profile_reload", {}).get("report", {}).get("warnings", [])
            writer.writerow([
                ip,
                rel_line,
                phy1.get("channel", ""),
                phy1.get("width_mhz", ""),
                phy1.get("txpower_dbm", ""),
                obs5.get("sta_count", ""),
                obs5.get("noise_floor_dbm", ""),
                f"{aql_be[0]}/{aql_be[1]}" if isinstance(aql_be, (list, tuple)) and len(aql_be) == 2 else "",
                has_cli,
                _test_status(tests, "hot_txpower_17dbm"),
                _test_status(tests, "aql_readback"),
                _test_status(tests, "mcs_ceiling_7"),
                _test_status(tests, "full_profile_reload"),
                _test_status(tests, "vap_pruning"),
                "; ".join(str(w) for w in warnings_list),
            ])


def main() -> None:
    parser = argparse.ArgumentParser(description="Kiểm chứng độ tương thích phần cứng OpenWrt/mt76 & Sonoff")
    parser.add_argument("--ip", type=str, default="", help="IP AP (hoặc danh sách cách nhau dấu phẩy). Mặc định đọc từ network_config.yaml")
    parser.add_argument("--active", action="store_true", help="Chạy kiểm thử ghi cấu hình thật rồi tự khôi phục snapshot UCI")
    parser.add_argument("--sonoff", action="store_true", help="Kiểm tra kết nối đọc thông tin Sonoff S26AI (/zeroconf/info)")
    parser.add_argument("--out", type=str, default=DEFAULT_OUT, help="File JSON lưu báo cáo chi tiết")
    parser.add_argument("--csv-out", type=str, default="", help="File CSV lưu bảng tóm tắt (mặc định đổi đuôi từ --out sang .csv)")
    args = parser.parse_args()

    user = os.getenv("ROUTER_USER", "root")
    pwd = os.getenv("ROUTER_PASS", "")
    ips = _load_target_ips(args.ip)

    report: Dict[str, Any] = {"aps": {}}
    for ip in ips:
        print(f"\n=== [READ-ONLY] Kiểm tra AP {ip} ===")
        ro = inspect_ap_readonly(ip, user, pwd)
        ap_entry: Dict[str, Any] = {"readonly": ro}
        print(f"  SSH rc={ro['ssh_rc']} | 5G info={ro['phy1_info']} | observed_5g={ro['observed_5g']}")
        print(f"  AQL table={ro['aql_table']} | hostapd={ro['hostapd_conf']}")

        if args.active:
            print(f"\n⚠️  [ACTIVE TEST] Cảnh báo: chuẩn bị thay đổi tạm thời cấu hình radio1 trên AP {ip} rồi khôi phục...")
            act = run_active_checks(ip, user, pwd)
            ap_entry["active"] = act
            print("\n  --- BẢNG KẾT QUẢ ACTIVE ---")
            for name, res in act.get("tests", {}).items():
                status = "SKIP" if res.get("skipped") else ("PASS" if res.get("pass") else "FAIL")
                print(f"  * {name:22s}: {status} -> {res}")
            print(f"  * Restored radio1     : {act.get('restored_iw_info')}")

        report["aps"][ip] = ap_entry

    if args.sonoff:
        from src.modules.sonoff_controller import SonoffSmartPlug
        plug = SonoffSmartPlug(auto_discover=False)
        info = plug.get_info()
        report["sonoff"] = {"ip": plug.ip, "port": plug.port, "reachable": info is not None, "info": info}
        print(f"\n=== [SONOFF /zeroconf/info] === {report['sonoff']}")

    out_dir = os.path.dirname(args.out)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"\n[+] Đã lưu báo cáo kiểm chứng phần cứng JSON tại: {args.out}")

    csv_path = args.csv_out.strip() if args.csv_out else (os.path.splitext(args.out)[0] + ".csv")
    _write_csv_summary(report, csv_path)
    print(f"[+] Đã lưu bảng tóm tắt kiểm chứng phần cứng CSV tại: {csv_path}")


if __name__ == "__main__":
    main()
