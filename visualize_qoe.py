#!/usr/bin/env python3
"""
visualize_qoe.py — Hiển thị & kết xuất biểu đồ cam kết QoE SLA của HIL Agent.

Cách dùng:
    python visualize_qoe.py               # Tự dùng Agg nếu chạy môi trường headless
    python visualize_qoe.py --last 60     # Chỉ hiện 60 phút gần nhất
    python visualize_qoe.py --save        # Lưu 3 biểu đồ PNG ra thư mục output
"""

import argparse
import os
import sys
from datetime import timedelta

import matplotlib
import numpy as np
import pandas as pd

_HEADLESS = not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
if "--save" in sys.argv or _HEADLESS:
    matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt

QOE_CSV_PATH = "data/processed/qoe_metrics.csv"
DEFAULT_OUTPUT_DIR = "data/processed"

# Ngưỡng cam kết SLA đồng bộ 100% với digital_twin_env.py
LATENCY_P99_THRESHOLD_MS = 15.0
PACKET_LOSS_THRESHOLD_PCT = 1.0

COLORS = {
    "latency_p99": "#E53935",
    "latency_avg": "#1E88E5",
    "latency_fill": "#BBDEFB",
    "loss": "#E53935",
    "threshold": "#FF9800",
    "safe_zone": "#E8F5E9",
    "danger_zone": "#FFEBEE",
    "jitter": "#AB47BC",
}


def load_qoe_data(csv_path=QOE_CSV_PATH, last_minutes=None):
    """Đọc dữ liệu QoE từ CSV và lọc theo cửa sổ thời gian (nếu có)."""
    if not os.path.exists(csv_path):
        print(f"❌ Không tìm thấy file dữ liệu: {csv_path}")
        print("   Hãy chạy `deploy_hil_agent.py` trước để ghi dữ liệu QoE.")
        sys.exit(1)

    df = pd.read_csv(csv_path)
    if df.empty:
        print("❌ File dữ liệu QoE rỗng. Hãy đợi vài giây sau khi bật HIL Agent.")
        sys.exit(1)

    df["Timestamp"] = pd.to_datetime(df["Timestamp"])
    if last_minutes:
        cutoff = df["Timestamp"].max() - timedelta(minutes=last_minutes)
        df = df[df["Timestamp"] >= cutoff]

    if df.empty:
        print(f"❌ Không có dữ liệu trong {last_minutes} phút gần nhất.")
        sys.exit(1)
    return df


def _format_time_axis(ax, df):
    duration = max(1.0, (df["Timestamp"].max() - df["Timestamp"].min()).total_seconds())
    if duration < 600:
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))
        ax.xaxis.set_major_locator(mdates.SecondLocator(interval=max(1, int(duration / 10))))
    elif duration < 7200:
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
        ax.xaxis.set_major_locator(mdates.MinuteLocator(interval=max(1, int(duration / 600))))
    else:
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m %H:%M"))
        ax.xaxis.set_major_locator(mdates.HourLocator(interval=max(1, int(duration / 36000))))
    plt.setp(ax.xaxis.get_majorticklabels(), rotation=30, ha="right", fontsize=8)


def _compute_compliance(values, threshold, inclusive: bool = True) -> float:
    compliant = np.sum(values <= threshold) if inclusive else np.sum(values < threshold)
    return float((compliant / len(values)) * 100.0)


def plot_latency(ax, df):
    ts = df["Timestamp"]
    p99 = df["latency_p99_ms"]
    avg = df["latency_avg_ms"]
    jitter = df["jitter_ms"]

    ax.axhspan(0, LATENCY_P99_THRESHOLD_MS, color=COLORS["safe_zone"], alpha=0.4, zorder=0)
    y_max = max(float(p99.max()) * 1.15, LATENCY_P99_THRESHOLD_MS * 1.5)
    ax.axhspan(LATENCY_P99_THRESHOLD_MS, y_max, color=COLORS["danger_zone"], alpha=0.3, zorder=0)

    ax.axhline(
        y=LATENCY_P99_THRESHOLD_MS,
        color=COLORS["threshold"],
        linestyle="--",
        linewidth=2.0,
        alpha=0.9,
        zorder=5,
        label=f"Cam kết SLA: P99 <= {LATENCY_P99_THRESHOLD_MS:.0f} ms",
    )
    ax.fill_between(ts, avg, p99, color=COLORS["latency_fill"], alpha=0.4, zorder=2)
    ax.plot(ts, avg, color=COLORS["latency_avg"], linewidth=1.5, alpha=0.7, label="Latency Trung bình", zorder=3)
    ax.plot(ts, p99, color=COLORS["latency_p99"], linewidth=2.2, marker=".", markersize=3, label="Latency P99", zorder=4)
    ax.plot(ts, jitter, color=COLORS["jitter"], linewidth=1.2, alpha=0.6, linestyle="-.", label="Jitter (RFC 3550)", zorder=3)

    compliance = _compute_compliance(p99.values, LATENCY_P99_THRESHOLD_MS, inclusive=True)
    ax.set_title(
        f"Độ trễ Mạng — Latency P99 vs. Cam kết SLA\n"
        f"(Tuân thủ P99 <= {LATENCY_P99_THRESHOLD_MS:.0f} ms: {compliance:.1f}%)",
        fontsize=12,
        fontweight="bold",
        pad=12,
    )
    ax.set_ylabel("Latency (ms)", fontsize=10)
    ax.set_xlabel("Thời gian", fontsize=10)
    ax.legend(loc="upper right", fontsize=8, framealpha=0.9)
    ax.set_ylim(bottom=0, top=y_max)
    ax.grid(True, alpha=0.3, linestyle=":")
    _format_time_axis(ax, df)

    stats_text = (
        f"P99 max: {p99.max():.1f} ms\n"
        f"P99 avg: {p99.mean():.1f} ms\n"
        f"Jitter avg: {jitter.mean():.2f} ms\n"
        f"Samples: {len(df)}"
    )
    ax.text(
        0.02,
        0.97,
        stats_text,
        transform=ax.transAxes,
        fontsize=7.5,
        verticalalignment="top",
        fontfamily="monospace",
        bbox=dict(boxstyle="round,pad=0.4", facecolor="white", alpha=0.85, edgecolor="#ccc"),
    )


def plot_packet_loss(ax, df):
    ts = df["Timestamp"]
    loss = df["packet_loss_pct"]

    ax.axhspan(0, PACKET_LOSS_THRESHOLD_PCT, color=COLORS["safe_zone"], alpha=0.4, zorder=0)
    y_max = max(float(loss.max()) * 1.15, PACKET_LOSS_THRESHOLD_PCT * 3, 2.0)
    ax.axhspan(PACKET_LOSS_THRESHOLD_PCT, y_max, color=COLORS["danger_zone"], alpha=0.3, zorder=0)

    ax.axhline(
        y=PACKET_LOSS_THRESHOLD_PCT,
        color=COLORS["threshold"],
        linestyle="--",
        linewidth=2.0,
        alpha=0.9,
        zorder=5,
        label=f"Cam kết SLA: Packet Loss < {PACKET_LOSS_THRESHOLD_PCT:.0f}%",
    )
    ax.fill_between(ts, 0, loss, color="#FFCDD2", alpha=0.35, zorder=2)
    ax.plot(ts, loss, color=COLORS["loss"], linewidth=2.0, marker=".", markersize=4, label="Packet Loss (%)", zorder=4)

    violations = df[loss >= PACKET_LOSS_THRESHOLD_PCT]
    if not violations.empty:
        ax.scatter(
            violations["Timestamp"],
            violations["packet_loss_pct"],
            color="red",
            s=50,
            zorder=6,
            marker="x",
            linewidths=2,
            label=f"Vi phạm SLA ({len(violations)} lần)",
        )

    compliance = _compute_compliance(loss.values, PACKET_LOSS_THRESHOLD_PCT, inclusive=False)
    ax.set_title(
        f"Tỷ lệ Rớt gói — Packet Loss vs. Cam kết SLA\n"
        f"(Tuân thủ Loss < {PACKET_LOSS_THRESHOLD_PCT:.0f}%: {compliance:.1f}%)",
        fontsize=12,
        fontweight="bold",
        pad=12,
    )
    ax.set_ylabel("Packet Loss (%)", fontsize=10)
    ax.set_xlabel("Thời gian", fontsize=10)
    ax.legend(loc="upper right", fontsize=8, framealpha=0.9)
    ax.set_ylim(bottom=-0.05, top=y_max)
    ax.grid(True, alpha=0.3, linestyle=":")
    _format_time_axis(ax, df)

    stats_text = (
        f"Loss max: {loss.max():.2f}%\n"
        f"Loss avg: {loss.mean():.2f}%\n"
        f"Violations: {len(violations)}/{len(df)}\n"
        f"Samples: {len(df)}"
    )
    ax.text(
        0.02,
        0.97,
        stats_text,
        transform=ax.transAxes,
        fontsize=7.5,
        verticalalignment="top",
        fontfamily="monospace",
        bbox=dict(boxstyle="round,pad=0.4", facecolor="white", alpha=0.85, edgecolor="#ccc"),
    )


def main():
    parser = argparse.ArgumentParser(
        description="Biểu đồ cam kết QoE SLA của HIL Agent (Latency P99 <= 15 ms, Packet Loss < 1%)"
    )
    parser.add_argument("--last", type=int, default=None, help="Chỉ hiển thị N phút gần nhất (mặc định: toàn bộ)")
    parser.add_argument("--save", action="store_true", help="Lưu biểu đồ ra file PNG thay vì hiển thị cửa sổ")
    parser.add_argument("--csv", type=str, default=QOE_CSV_PATH, help=f"Đường dẫn file CSV (mặc định: {QOE_CSV_PATH})")
    parser.add_argument("--out-dir", type=str, default=DEFAULT_OUTPUT_DIR, help=f"Thư mục lưu ảnh PNG (mặc định: {DEFAULT_OUTPUT_DIR})")
    args = parser.parse_args()

    df = load_qoe_data(csv_path=args.csv, last_minutes=args.last)

    time_range = f"{df['Timestamp'].min().strftime('%H:%M:%S')} -> {df['Timestamp'].max().strftime('%H:%M:%S')}"
    duration_mins = (df["Timestamp"].max() - df["Timestamp"].min()).total_seconds() / 60.0
    joint_sla = float(((df["latency_p99_ms"] <= LATENCY_P99_THRESHOLD_MS) & (df["packet_loss_pct"] < PACKET_LOSS_THRESHOLD_PCT)).mean() * 100.0)
    p50_mean = float(df["latency_p50_ms"].mean()) if "latency_p50_ms" in df.columns else float(df["latency_avg_ms"].mean())
    p95_mean = float(df["latency_p95_ms"].mean()) if "latency_p95_ms" in df.columns else float(df["latency_p99_ms"].mean())

    print(f"QoE Summary — {len(df)} mẫu | {time_range} ({duration_mins:.1f} phút)")
    print(
        f"  P50 avg={p50_mean:.2f} ms | P95 avg={p95_mean:.2f} ms | "
        f"P99 avg={df['latency_p99_ms'].mean():.2f} ms (max={df['latency_p99_ms'].max():.2f} ms) | "
        f"Jitter avg={df['jitter_ms'].mean():.2f} ms | "
        f"Loss avg={df['packet_loss_pct'].mean():.2f}% (max={df['packet_loss_pct'].max():.2f}%) | "
        f"Joint SLA={joint_sla:.1f}%"
    )

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 9), dpi=100)
    fig.suptitle(
        f"KHKT 2026 — Cam kết QoE SLA khi HIL Agent vận hành (Joint SLA: {joint_sla:.1f}%)\n"
        f"{df['Timestamp'].min().strftime('%d/%m/%Y %H:%M')} -> "
        f"{df['Timestamp'].max().strftime('%d/%m/%Y %H:%M')} ({duration_mins:.0f} phút, {len(df)} mẫu)",
        fontsize=13,
        fontweight="bold",
        y=0.99,
    )

    plot_latency(ax1, df)
    plot_packet_loss(ax2, df)
    plt.tight_layout(rect=[0, 0, 1, 0.94])

    save_mode = args.save or _HEADLESS
    if _HEADLESS and not args.save:
        print("[!] Không phát hiện màn hình GUI (headless) -> tự động chuyển sang lưu PNG.")

    if save_mode:
        os.makedirs(args.out_dir, exist_ok=True)
        out_latency = os.path.join(args.out_dir, "qoe_latency.png")
        out_loss = os.path.join(args.out_dir, "qoe_packet_loss.png")
        combined_path = os.path.join(args.out_dir, "qoe_combined.png")

        fig.savefig(combined_path, dpi=150, bbox_inches="tight", facecolor="white")
        print(f"   [+] Đã lưu biểu đồ tổng hợp: {combined_path}")

        fig_lat, ax_lat = plt.subplots(1, 1, figsize=(14, 5), dpi=100)
        plot_latency(ax_lat, df)
        fig_lat.tight_layout()
        fig_lat.savefig(out_latency, dpi=150, bbox_inches="tight", facecolor="white")
        plt.close(fig_lat)
        print(f"   [+] Đã lưu biểu đồ latency: {out_latency}")

        fig_loss, ax_loss = plt.subplots(1, 1, figsize=(14, 5), dpi=100)
        plot_packet_loss(ax_loss, df)
        fig_loss.tight_layout()
        fig_loss.savefig(out_loss, dpi=150, bbox_inches="tight", facecolor="white")
        plt.close(fig_loss)
        print(f"   [+] Đã lưu biểu đồ packet loss: {out_loss}")
        plt.close(fig)
    else:
        plt.show()


if __name__ == "__main__":
    main()
