import csv
import json
import os
import time

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Cognitive Wi-Fi | KHKT 2026",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .block-container { padding-top: 1.5rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("📡 Cognitive Wi-Fi (KHKT 2026) — Trạm Điều Hành Thời Gian Thực")
st.markdown("*Điều phối Vô tuyến Liên tầng Dual-Sensing 8D / 7D-Action (PPO + Neuro-Symbolic Guardrail trên OpenWrt)*")
st.markdown("---")

TELEMETRY_CSV = "data/processed/telemetry_history.csv"
PER_AP_JSON = "data/processed/per_ap_state.json"
QOE_CSV = "data/processed/qoe_metrics.csv"
AI_LOG_CSV = "data/processed/ai_actions_log.csv"
HW_COMPAT_CSV = "data/processed/hw_compat_report.csv"
HW_COMPAT_JSON = "data/processed/hw_compat_report.json"
FAILSAFE_LOG = "data/processed/failsafe_events.log"

CHANNELS_5G = [36, 40, 44, 48, 149, 153, 157, 161, 165]
BW_LABELS = ["HE20", "HE40", "HE80"]
BEACON_LABELS = ["80 ms", "300 ms"]


def _read_csv_tolerant(path: str, tail_n: int = 300) -> pd.DataFrame:
    """Đọc CSV chịu lỗi lệch số cột giữa log cũ và log mở rộng v3."""
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return pd.DataFrame()
    try:
        with open(path, mode="r", encoding="utf-8", errors="ignore", newline="") as f:
            rows = list(csv.reader(f))
        if len(rows) < 2:
            return pd.DataFrame()

        header = [h.strip() for h in rows[0]]
        data_rows = rows[1:]
        if tail_n:
            data_rows = data_rows[-tail_n:]

        max_cols = max(len(header), max((len(r) for r in data_rows), default=len(header)))
        while len(header) < max_cols:
            header.append(f"extra_{len(header)}")

        normalized = []
        for r in data_rows:
            row = list(r[:max_cols])
            if len(row) < max_cols:
                row.extend([""] * (max_cols - len(row)))
            normalized.append(row)

        return pd.DataFrame(normalized, columns=header)
    except Exception as exc:
        st.error(f"Lỗi đọc `{path}`: {exc}")
        return pd.DataFrame()


@st.cache_data(ttl=5)
def load_telemetry_history(tail_n: int = 300) -> pd.DataFrame:
    df = _read_csv_tolerant(TELEMETRY_CSV, tail_n=tail_n)
    if df.empty:
        return df
    df["Timestamp"] = pd.to_datetime(df["Timestamp"], errors="coerce")
    for col in ("avg_rssi", "p_c", "retry_rate", "airtime_util", "sta_count", "Hour", "Minute"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df.dropna(subset=["Timestamp"]).reset_index(drop=True)


@st.cache_data(ttl=5)
def load_per_ap_state() -> dict:
    if not os.path.exists(PER_AP_JSON):
        return {}
    try:
        with open(PER_AP_JSON, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


@st.cache_data(ttl=5)
def load_qoe_metrics(tail_n: int = 300) -> pd.DataFrame:
    df = _read_csv_tolerant(QOE_CSV, tail_n=tail_n)
    if df.empty:
        return df
    df["Timestamp"] = pd.to_datetime(df["Timestamp"], errors="coerce")
    for col in df.columns:
        if col != "Timestamp":
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df.dropna(subset=["Timestamp"]).reset_index(drop=True)


@st.cache_data(ttl=5)
def load_ai_actions(tail_n: int = 100) -> pd.DataFrame:
    df = _read_csv_tolerant(AI_LOG_CSV, tail_n=tail_n)
    if df.empty:
        return df
    for col in ("CH_Idx", "BW_Idx", "TxPower_Idx", "MCS_Idx", "Beacon_Idx", "STA_Count", "RSSI", "p_c", "Airtime_Util", "Expected_Reward"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    if "CH_Idx" in df.columns:
        df["Channel"] = df["CH_Idx"].apply(lambda x: CHANNELS_5G[int(x)] if pd.notna(x) and 0 <= int(x) < len(CHANNELS_5G) else "-")
    if "BW_Idx" in df.columns:
        df["Bandwidth"] = df["BW_Idx"].apply(lambda x: BW_LABELS[int(x)] if pd.notna(x) and 0 <= int(x) < len(BW_LABELS) else "-")
    if "TxPower_Idx" in df.columns:
        df["TxPower_dBm"] = df["TxPower_Idx"].apply(lambda x: f"{14 + int(x)} dBm" if pd.notna(x) else "-")
    if "MCS_Idx" in df.columns:
        df["MCS_Ceiling"] = df["MCS_Idx"].apply(lambda x: f"HE-MCS {int(x)}" if pd.notna(x) else "-")
    if "Beacon_Idx" in df.columns:
        df["Beacon"] = df["Beacon_Idx"].apply(lambda x: BEACON_LABELS[int(x)] if pd.notna(x) and 0 <= int(x) < len(BEACON_LABELS) else "-")
    return df


@st.cache_data(ttl=15)
def load_hw_compat() -> tuple[pd.DataFrame, dict]:
    df_csv = _read_csv_tolerant(HW_COMPAT_CSV, tail_n=50)
    raw_json = {}
    if os.path.exists(HW_COMPAT_JSON):
        try:
            with open(HW_COMPAT_JSON, "r", encoding="utf-8") as f:
                raw_json = json.load(f)
        except Exception:
            raw_json = {}
    return df_csv, raw_json


def load_failsafe_tail(n_lines: int = 30) -> str:
    if not os.path.exists(FAILSAFE_LOG):
        return ""
    try:
        with open(FAILSAFE_LOG, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()[-n_lines:]
        return "".join(lines).strip()
    except Exception:
        return ""


st.sidebar.header("⚙️ CẤU HÌNH GIÁM SÁT")
auto_refresh = st.sidebar.checkbox("Bật Auto-Refresh (5s)", value=True)

df_tel = load_telemetry_history()
per_ap_state = load_per_ap_state()
df_qoe = load_qoe_metrics()
df_ai = load_ai_actions()
df_hw, hw_json = load_hw_compat()
failsafe_tail = load_failsafe_tail()

st.sidebar.markdown("---")
st.sidebar.info("🧠 AI Policy: **PPO Dual-Sensing (v3)**\n\n🛡️ Guardrail & Watchdog: **Armed**")
if not df_hw.empty:
    st.sidebar.success(f"🔧 Kiểm chứng phần cứng: **{len(df_hw)} AP** trong `hw_compat_report.csv`")
else:
    st.sidebar.warning("🔧 Chưa có `hw_compat_report.csv`. Hãy chạy `verify_hardware_compat.py`.")

tab_rt, tab_ai, tab_hw = st.tabs([
    "📡 Giám sát 8D & QoE SLA",
    "🧠 Hộp đen Quyết định 7D AI",
    "🔧 Tương thích Phần cứng & Fail-Safe",
])

with tab_rt:
    if df_tel.empty and not per_ap_state:
        st.warning("⏳ Đang chờ dữ liệu từ Telemetry (`per_ap_state.json` / `telemetry_history.csv`)...")
    else:
        ap_candidates = list(per_ap_state.keys()) if per_ap_state else []
        if not df_tel.empty and "AP_MAC" in df_tel.columns:
            for mac in df_tel["AP_MAC"].dropna().unique():
                if mac not in ap_candidates:
                    ap_candidates.append(mac)

        selected_ap = st.sidebar.selectbox("Chọn BSSID / Trạm phát sóng (AP):", ap_candidates)
        ap_live = per_ap_state.get(selected_ap, {})
        df_ap = df_tel[df_tel["AP_MAC"] == selected_ap].copy() if (not df_tel.empty and "AP_MAC" in df_tel.columns) else pd.DataFrame()
        latest_row = df_ap.iloc[-1] if not df_ap.empty else {}

        sta_val = int(ap_live.get("sta_count", latest_row.get("sta_count", 0) or 0))
        pc_val = float(ap_live.get("p_c", latest_row.get("p_c", 0.0) or 0.0))
        air_val = float(ap_live.get("airtime_util", latest_row.get("airtime_util", 0.0) or 0.0))
        rssi_val = float(ap_live.get("avg_rssi", latest_row.get("avg_rssi", -90.0) or -90.0))
        nf_val = float(ap_live.get("noise_floor", -92.0))
        retry_val = float(ap_live.get("retry_rate", latest_row.get("retry_rate", 0.0) or 0.0))
        ofdma_val = float(ap_live.get("ofdma_ratio", 0.0))
        break_val = int(ap_live.get("is_break_time", 0))

        st.subheader(f"Vector Trạng thái Kép 8D Hiện hành (`{selected_ap}`)")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("👥 STA Count", f"{sta_val}", delta="Giờ giải lao" if break_val else "Trong giờ học")
        c2.metric("📶 RSSI Trung bình", f"{rssi_val:.1f} dBm", delta=f"NF: {nf_val:.0f} dBm")
        c3.metric("⚠️ Va chạm CSMA/CA (p_c)", f"{pc_val * 100:.1f}%", delta="Cảnh báo" if pc_val > 0.15 else "An toàn", delta_color="inverse")
        c4.metric("⏱️ Chiếm dụng Airtime", f"{air_val * 100:.1f}%", delta=f"Retry: {retry_val * 100:.1f}% | OFDMA: {ofdma_val * 100:.0f}%")

        prov = ap_live.get("measurement_provenance")
        if isinstance(prov, dict):
            st.caption(
                f"Nguồn gốc phép đo: `avg_rssi={prov.get('avg_rssi')}` | "
                f"`noise_floor={prov.get('noise_floor')}` | `p_c={prov.get('p_c')}` | `ofdma_ratio={prov.get('ofdma_ratio')}`"
            )

        if not df_ap.empty:
            fig_col1, fig_col2 = st.columns(2)
            with fig_col1:
                fig_pc = px.line(
                    df_ap,
                    x="Timestamp",
                    y=["p_c", "retry_rate"],
                    title=f"Xác suất Va chạm p_c & Tỷ lệ Retry ({selected_ap})",
                    labels={"value": "Tỷ lệ (0 - 1.0)", "variable": "Chỉ số"},
                    color_discrete_map={"p_c": "red", "retry_rate": "orange"},
                )
                fig_pc.add_hline(y=0.15, line_dash="dot", annotation_text="Ngưỡng AI lưu ý (15%)")
                st.plotly_chart(fig_pc, width="stretch")

            with fig_col2:
                fig_air = px.area(
                    df_ap,
                    x="Timestamp",
                    y="sta_count",
                    title=f"Số lượng Thiết bị Kết nối Theo Thời gian ({selected_ap})",
                    labels={"sta_count": "STA Count"},
                    color_discrete_sequence=["#007bff"],
                )
                st.plotly_chart(fig_air, width="stretch")

    st.markdown("---")
    st.subheader("🎯 Cam kết Chất lượng Trải nghiệm (QoE SLA: P99 ≤ 15 ms & Loss < 1%)")
    if df_qoe.empty:
        st.info("Chưa có dữ liệu trong `data/processed/qoe_metrics.csv`. Khi chạy `deploy_hil_agent.py`, daemon QoE sẽ tự động ghi.")
    else:
        q_last = df_qoe.iloc[-1]
        sla_ok = float((df_qoe["latency_p99_ms"] <= 15.0).mean() * 100.0)
        qc1, qc2, qc3, qc4 = st.columns(4)
        qc1.metric("Latency P99 hiện tại", f"{q_last['latency_p99_ms']:.2f} ms", delta="Đạt SLA" if q_last["latency_p99_ms"] <= 15.0 else "Vượt 15 ms", delta_color="normal" if q_last["latency_p99_ms"] <= 15.0 else "inverse")
        qc2.metric("Packet Loss hiện tại", f"{q_last['packet_loss_pct']:.2f}%", delta="Đạt SLA" if q_last["packet_loss_pct"] < 1.0 else "Vượt 1%", delta_color="normal" if q_last["packet_loss_pct"] < 1.0 else "inverse")
        qc3.metric("Jitter (RFC 3550)", f"{q_last['jitter_ms']:.2f} ms")
        qc4.metric("Tuân thủ P99 ≤ 15 ms", f"{sla_ok:.1f}%")

        fig_qoe = px.line(
            df_qoe,
            x="Timestamp",
            y=["latency_avg_ms", "latency_p99_ms"],
            title="Diễn biến Độ trễ Trung bình & Phân vị P99 (ms)",
            labels={"value": "Độ trễ (ms)", "variable": "Chỉ số"},
        )
        fig_qoe.add_hline(y=15.0, line_dash="dash", line_color="orange", annotation_text="SLA P99 = 15 ms")
        st.plotly_chart(fig_qoe, width="stretch")

with tab_ai:
    st.subheader("Hộp đen Lịch sử Quyết định RRM của PPO Agent")
    if df_ai.empty:
        st.info("Chưa có bản ghi nào trong `data/processed/ai_actions_log.csv`.")
    else:
        display_cols = [
            c for c in ("Timestamp", "AP_IP", "BSSID", "STA_Count", "RSSI", "p_c", "Airtime_Util", "Channel", "Bandwidth", "TxPower_dBm", "MCS_Ceiling", "Beacon", "Expected_Reward", "Status")
            if c in df_ai.columns
        ]
        st.dataframe(df_ai[display_cols].iloc[::-1], width="stretch", hide_index=True)

with tab_hw:
    st.subheader("Báo cáo Kiểm chứng Tương thích Phần cứng (`verify_hardware_compat.py`)")
    if not df_hw.empty:
        st.dataframe(df_hw, width="stretch", hide_index=True)
    elif hw_json:
        st.json(hw_json)
    else:
        st.info("Chưa có báo cáo kiểm chứng phần cứng. Chạy `./env/bin/python scripts/verify_hardware_compat.py --ip 192.168.2.1 --active`.")

    st.subheader("Nhật ký Cứu hộ Kép (`failsafe_events.log`)")
    if failsafe_tail:
        st.code(failsafe_tail, language="text")
    else:
        st.info("Chưa ghi nhận sự cố Soft Rescue / Hard Reboot nào.")

if auto_refresh:
    time.sleep(5)
    st.rerun()
