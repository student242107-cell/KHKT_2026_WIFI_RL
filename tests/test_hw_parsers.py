"""Kiểm thử offline bộ parse phần cứng OpenWrt/mt76 bằng chính output SSH thực tế."""
from unittest.mock import MagicMock, patch

from src.modules import wifi_actuators as actuators
from src.modules.radio_utils import (
    bss_color_for_ip,
    parse_airtime_flags,
    parse_aql_txq_limit,
    parse_hostapd_conf,
    parse_iw_dev_interfaces,
    parse_iw_info,
    parse_iw_phy_channels,
)
from src.modules.telemetry import MultiAPTelemetryETL, parse_station_rssi

REAL_STATION_DUMP = """\
Station 02:8b:79:e1:43:d5 (on phy1-ap0)
        authorized:     yes
        authenticated:  yes
        associated:     yes
        preamble:       long
        WMM/WME:        yes
        MFP:            yes
        TDLS peer:      no
        inactive time:  3040 ms
        rx bytes:       12820
        rx packets:     240
        tx bytes:       7340
        tx packets:     77
        tx retries:     17
        tx failed:      17
        rx drop misc:   2
        signal:         -51 [-58, -52] dBm
        signal avg:     -49 [-55, -50] dBm
        tx bitrate:     516.0 MBit/s 40MHz HE-MCS 10 HE-NSS 2 HE-GI 0 HE-DCM 0
        tx duration:    27797 us
        rx bitrate:     573.5 MBit/s 40MHz HE-MCS 11 HE-NSS 2 HE-GI 0 HE-DCM 0
        rx duration:    73473 us
        last ack signal:-46 dBm
        avg ack signal: -47 dBm
        airtime weight: 256
"""

REAL_SURVEY_DUMP = """\
Survey data from phy1-ap0
        frequency:                      5180 MHz [in use]
        noise:                          -92 dBm
        channel active time:            236630 ms
        channel busy time:              9465 ms
        channel receive time:           8177 ms
        channel BSS receive time:       0 ms
        channel transmit time:          1232 ms
Survey data from phy1-ap0
        frequency:                      5200 MHz
        noise:                          -92 dBm
        channel active time:            179 ms
        channel busy time:              5 ms
        channel receive time:           5 ms
        channel BSS receive time:       0 ms
        channel transmit time:          0 ms
"""

REAL_AQL_TABLE = """\
AC      AQL limit low   AQL limit high
VO      5000            12000
VI      5000            12000
BE      1600            3200
BK      5000            12000
BC/MC   50000
"""

REAL_IW_DEV = """\
phy#1
        Interface phy1-ap0
                ifindex 12
                wdev 0x100000001
                addr d4:53:2a:b2:92:df
                ssid KHKT_Testbed 5GHz
                type AP
                channel 36 (5180 MHz), width: 40 MHz, center1: 5190 MHz
                txpower 20.00 dBm
phy#0
        Interface phy0-ap1
                ifindex 10
                wdev 0x2
                addr d6:53:2a:b2:92:de
                ssid School_Onboarding
                type AP
                channel 6 (2437 MHz), width: 20 MHz, center1: 2437 MHz
                txpower 14.00 dBm
        Interface phy0-ap0
                ifindex 9
                wdev 0x1
                addr d4:53:2a:b2:92:de
                ssid KHKT_Testbed 2.4 GHz
                type AP
                channel 6 (2437 MHz), width: 20 MHz, center1: 2437 MHz
                txpower 14.00 dBm
"""

REAL_IW_INFO_5G = """\
Interface phy1-ap0
        ifindex 12
        wdev 0x100000001
        addr d4:53:2a:b2:92:df
        ssid KHKT_Testbed 5GHz
        type AP
        channel 36 (5180 MHz), width: 40 MHz, center1: 5190 MHz
        txpower 20.00 dBm
"""

REAL_HAPD_CONF = """\
beacon_int=80
channel=36
he_bss_color=8
he_spr_sr_control=3
he_su_beamformer=1
"""


def test_station_rssi_and_telemetry_section():
    rssi_list = parse_station_rssi(REAL_STATION_DUMP)
    assert rssi_list == [-51.0], f"Kỳ vọng [-51.0], nhận {rssi_list}"

    etl = MultiAPTelemetryETL(mode="openwrt")
    sec1 = REAL_STATION_DUMP + "\n===SURVEY===\n" + REAL_SURVEY_DUMP
    assert etl._parse_iface_section("D4:53:2A:B2:92:DF", "5G", sec1) is None

    station_2 = REAL_STATION_DUMP.replace("tx packets:     77", "tx packets:     177").replace(
        "rx packets:     240", "rx packets:     440"
    )
    survey_2 = REAL_SURVEY_DUMP.replace("236630 ms", "239630 ms").replace("9465 ms", "10065 ms")
    m2 = etl._parse_iface_section("D4:53:2A:B2:92:DF", "5G", station_2 + "\n===SURVEY===\n" + survey_2)
    assert m2 is not None
    assert m2["noise_floor"] == -92.0, f"noise_floor={m2['noise_floor']}"
    assert m2["avg_rssi"] == -51.0, f"avg_rssi={m2['avg_rssi']}"
    assert m2["sta_count"] == 1
    print("[PASS 1] Station RSSI tách sạch ACK & Survey [in use] parse chính xác (-92 dBm).")


def test_aql_iw_hostapd_and_bssid_selection():
    aql = parse_aql_txq_limit(REAL_AQL_TABLE)
    assert aql["BE"] == (1600, 3200) and aql["VO"] == (5000, 12000) and aql["BC/MC"] == 50000

    info = parse_iw_info(REAL_IW_INFO_5G)
    assert info["channel"] == 36 and info["width_mhz"] == 40 and info["txpower_dbm"] == 20.0

    hapd = parse_hostapd_conf(REAL_HAPD_CONF)
    assert hapd["he_spr_sr_control"] == "3" and hapd["he_bss_color"] == "8" and hapd["beacon_int"] == "80"

    ifaces = parse_iw_dev_interfaces(REAL_IW_DEV)
    bssid_5g = next(i["addr"] for i in ifaces if i["name"] == "phy1-ap0")
    bssid_2g = next(i["addr"] for i in ifaces if i["name"] == "phy0-ap0")
    assert bssid_5g == "D4:53:2A:B2:92:DF"
    assert bssid_2g == "D4:53:2A:B2:92:DE"  # Khong bi phy0-ap1 D6:... ghi de

    assert parse_airtime_flags("AIRTIME_TX\t(1)\nAIRTIME_RX\t(2)") == 3
    assert parse_airtime_flags("") == 0
    assert parse_airtime_flags("3") == 3
    assert parse_airtime_flags("0") == 0
    print("[PASS 2] AQL table, iw info, hostapd.conf, airtime_flags và ưu tiên BSSID `-ap0` hoạt động chính xác.")


def test_phy_channels_synthetic_fixture():
    # Synthetic test fixture (not captured from user's router)
    synthetic_phy = """\
        * 5180 MHz [36] (23.0 dBm)
        * 5260 MHz [52] (20.0 dBm) (no IR, radar detection)
        * 5500 MHz [100] (disabled)
        * 5825 MHz [165] (23.0 dBm)
    """
    parsed = parse_iw_phy_channels(synthetic_phy)
    usable_no_ir = [e["channel"] for e in parsed if not e["disabled"] and not e["no_ir"]]
    assert usable_no_ir == [36, 165], f"usable={usable_no_ir}"
    print("[PASS 3] Bộ lọc kênh `disabled` / `no IR` hoạt động chuẩn xác.")


def test_actuator_cmd_ssh_exit_and_readback():
    captured_cmds = []

    def fake_exec_ssh(ip, user, pwd, cmd, timeout=40):
        captured_cmds.append(cmd)
        fake_out = (
            "RELOAD_DONE=1 RELOAD_SEC=2\n"
            "RC_TXP_PHY=0\nRC_TXP_DEV=0\nRC_ATF=0\nRC_AQL_EN=0\nRC_AQL_LIMIT=0\nRC_AQL_THRESH=0\n"
            "===IWINFO===\n"
            + REAL_IW_INFO_5G.replace("channel 36 (5180 MHz)", "channel 44 (5220 MHz)").replace("txpower 20.00 dBm", "txpower 18.00 dBm")
            + "===HAPD===\nbeacon_int=80\nchannel=44\nhe_bss_color=3\nhe_su_beamformer=1\nhe_spr_sr_control=4\nhe_spr_non_srg_obss_pd_max_offset=10\n"
            "===AQL===\n" + REAL_AQL_TABLE +
            "===ATF===\n3\n===TXP===\n18\n"
        )
        return 0, fake_out, ""

    with patch.object(actuators, "_exec_ssh", side_effect=fake_exec_ssh):
        ok = actuators.apply_ai_profile_atomic(
            "192.168.2.2", "root", "pw",
            channel=44, bandwidth="HE40", tx_power_dbm=18, beacon_int=80,
            enable_bf=True, aql_limit=1600, enable_atf=True, obss_pd_offset=10,
        )
    assert ok is True
    assert len(captured_cmds) == 1
    cmd = captured_cmds[0]
    assert "for ac in 1 2 3;" in cmd and "1600 3200" in cmd
    assert "airtime_flags" in cmd
    assert f"he_bss_color='{bss_color_for_ip('192.168.2.2')}'" in cmd
    assert "tc qdisc" not in cmd
    assert "/airtime_fairness" not in cmd
    assert "1600 1600" not in cmd
    assert "he_mu_beamformer=" in cmd
    assert "su_beamformer=" in cmd
    assert "mu_beamformer=" in cmd

    # Kiem tra readback thuc te OpenWrt 25.12.5 (he_spr_sr_control=5 & AIRTIME_TX/RX bitmask)
    real_25_12_out = (
        "RELOAD_DONE=1 RELOAD_SEC=1\n"
        "RC_TXP_PHY=0\nRC_TXP_DEV=0\nRC_ATF=0\nRC_AQL_EN=0\nRC_AQL_LIMIT=0\nRC_AQL_THRESH=0\n"
        "===IWINFO===\n"
        + REAL_IW_INFO_5G.replace("channel 36 (5180 MHz)", "channel 44 (5220 MHz)").replace("txpower 20.00 dBm", "txpower 17.00 dBm")
        + "===HAPD===\nbeacon_int=300\nchannel=44\nhe_bss_color=2\n"
        "he_su_beamformer=0\nhe_mu_beamformer=0\nhe_spr_sr_control=5\nhe_spr_non_srg_obss_pd_max_offset=10\n"
        "===AQL===\n" + REAL_AQL_TABLE +
        "===ATF===\nAIRTIME_TX\t(1)\nAIRTIME_RX\t(2)\n===TXP===\n17\n17\n"
    )
    rep_real = actuators.analyze_apply_readback(real_25_12_out, {
        "channel": 44, "width_mhz": 40, "beacon_int": 300,
        "bf_val": 0, "he_bss_color": 2, "obss_pd_offset": 10,
        "aql_low": 1600, "aql_high": 3200, "enable_atf": True, "tx_power_dbm": 17.0,
    })
    assert rep_real["required_ok"] is True
    assert rep_real["advisory_checks"]["obss_pd"] is True
    assert rep_real["advisory_checks"]["airtime_flags"] is True
    assert rep_real["advisory_checks"]["he_su_beamformer"] is True
    assert rep_real["advisory_checks"]["he_mu_beamformer"] is True
    assert rep_real["warnings"] == [], f"warnings={rep_real['warnings']}"

    # Kiem tra mock Paramiko tra ve exit_status=1 -> _exec_ssh_command tra ve False
    mock_ssh = MagicMock()
    mock_stdout = MagicMock()
    mock_stdout.channel.recv_exit_status.return_value = 1
    mock_stdout.read.return_value = b""
    mock_stderr = MagicMock()
    mock_stderr.read.return_value = b"Invalid argument"
    mock_ssh.exec_command.return_value = (MagicMock(), mock_stdout, mock_stderr)
    with patch("src.modules.wifi_actuators.paramiko.SSHClient", return_value=mock_ssh):
        assert actuators._exec_ssh_command("192.168.2.1", "root", "pw", "iw dev phy1-ap0 set bitrates bad") is False

    # Kiem tra analyze_apply_readback khi Tx power khong doi va sai channel
    bad_readback = (
        "RC_AQL_LIMIT=0\nRC_AQL_THRESH=0\nRC_ATF=0\n"
        "===IWINFO===\n" + REAL_IW_INFO_5G +
        "===HAPD===\nbeacon_int=300\n"
        "===AQL===\n" + REAL_AQL_TABLE +
        "===ATF===\n3\n===TXP===\n20\n"
    )
    rep = actuators.analyze_apply_readback(bad_readback, {
        "channel": 44, "width_mhz": 40, "beacon_int": 80,
        "bf_val": 1, "he_bss_color": 2, "obss_pd_offset": 10,
        "aql_low": 1600, "aql_high": 3200, "enable_atf": True, "tx_power_dbm": 18.0,
    })
    assert rep["required_ok"] is False
    assert rep["advisory_checks"]["txpower"] is False
    assert rep["advisory_checks"]["aql_be"] is True
    print("[PASS 4] Sinh lệnh AQL/airtime_flags/BSS Color đúng chuẩn, SSH exit!=0 trả False và readback phân loại PASS/FAIL chuẩn.")


if __name__ == "__main__":
    test_station_rssi_and_telemetry_section()
    test_aql_iw_hostapd_and_bssid_selection()
    test_phy_channels_synthetic_fixture()
    test_actuator_cmd_ssh_exit_and_readback()
    print("=== TẤT CẢ KIỂM THỬ PARSER & ACTUATOR PHẦN CỨNG ĐẠT 100% ===")
