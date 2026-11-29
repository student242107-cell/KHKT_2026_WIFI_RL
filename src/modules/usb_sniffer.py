import os
import subprocess
import threading
import csv
from datetime import datetime
from scapy.all import sniff
from scapy.layers.dot11 import Dot11, RadioTap, Dot11Beacon, Dot11Elt

# Cấu hình file xuất dữ liệu cho data_visualization.ipynb
HISTORY_CSV_PATH = "data/processed/telemetry_history_v2.csv"
HISTORY_COLUMNS = ["Timestamp", "AP_MAC", "SSID", "Channel","avg_rssi", "total_packets", "retry_packets", "p_c", "sta_count"]

class USBSniffer:
    def __init__(self, iface="wlan0mon"):
        self.iface = iface
        self.channels = [1, 6, 11, 36, 40, 44, 48] # Các kênh 2.4GHz và 5GHz phổ biến
        self.ap_stats = {}
        self.lock = threading.Lock()
        self.current_channel = 1
        self.ssid_map = {} # Dictionary lưu ánh xạ BSSID --> {"ssid", "channel"} thu được từ các gói Beacon
        self.stop_event = threading.Event() # Cờ báo hiệu tất cả luồng nền dừng lại an toàn 
        
        # Tạo thư mục và file CSV nếu chưa tồn tại
        os.makedirs(os.path.dirname(HISTORY_CSV_PATH), exist_ok=True)
        if not os.path.exists(HISTORY_CSV_PATH):
            with open(HISTORY_CSV_PATH, mode="w", newline="") as file:
                csv.writer(file).writerow(HISTORY_COLUMNS)

    def _channel_hopper(self):
        """Tầng PHY: Nhảy kênh liên tục để quét toàn bộ không gian vô tuyến"""
        print(f"[📡] Bắt đầu nhảy kênh trên {self.iface}...")
        while not self.stop_event.is_set():
            for ch in self.channels:
                if self.stop_event.is_set(): 
                    break
                try:
                    subprocess.run(
                        ["iw", "dev", self.iface, "set", "channel", str(ch)],
                        stdout = subprocess.DEVNULL,
                        stderr = subprocess.DEVNULL,
                        timeout = 2,
                        check = False
                    )
                except subprocess.TimeoutExpired:
                    print(f"Timeout khi chuyển sang kênh {ch}")
                    continue
                self.current_channel = ch
                self.stop_event.wait(0.5) # Dừng lại 0.5s ở mỗi kênh để bắt gói tin

    def _process_packet(self, _packet):
        """Tầng PHY & MAC: Bóc tách gói tin và trích xuất thông số"""
        # Bỏ qua các gói tin không mang chuẩn 802.11 (Dot11)
        if not _packet.haslayer(Dot11):
            return
        
        if _packet.haslayer(Dot11Beacon):
            stats = _packet[Dot11Beacon].network_stats()
            bssid = _packet.addr2.upper() if _packet.addr2 else None 
            ssid = stats.get("ssid")
            channel = stats.get("channel")
            if bssid is not None:
                with self.lock:
                    self.ssid_map[bssid] = {"ssid": ssid, "channel": channel}
            return
        
        # Chỉ phân tích Data Frames (type == 2) để đo đụng độ thực tế
        if _packet.type == 2:
            # Tầng MAC: Lấy BSSID (Định danh AP) từ Address 1, 2 hoặc 3 tùy vào hướng cờ To-DS/From-DS
            # Tách 2 bit thấp nhất của FCfield
            to_ds = bool(_packet.FCfield & 0x01)
            from_ds = bool(_packet.FCfield & 0x02)

            # Xác định chiều truyền dữ liệu trong Infrastructure BSS
            if to_ds and not from_ds:          # Uplink (to_ds = 1, from_ds = 0): Client -> AP
                bssid, sta = _packet.addr1, _packet.addr2

            elif from_ds and not to_ds:        # Downlink (to_ds = 0, from_ds = 1): AP -> Client
                bssid, sta = _packet.addr2, _packet.addr1

            else:
                return  # Bỏ qua Ad-hoc (00) hoặc WDS/Mesh (11)

            # Chuẩn hóa địa chỉ MAC
            bssid = bssid.upper() if bssid else None
            sta = sta.upper() if sta else None

            # Kiểm tra BSSID hợp lệ
            if bssid is None or bssid == "FF:FF:FF:FF:FF:FF":
                return

            with self.lock:
                # Khởi tạo thống kê AP nếu chưa tồn tại
                if bssid not in self.ap_stats:
                    self.ap_stats[bssid] = {
                        "total": 0,
                        "retries": 0,
                        "rssi_list": [],
                        "channel": self.current_channel,
                        "stas": set()
                    }

                stats = self.ap_stats[bssid]

                # Đếm tổng số Data Frame
                stats["total"] += 1

                # Kiểm tra Retry bit (bit thứ 4 của FCfield)
                fcfield = int(_packet.FCfield)
                if fcfield & 0x08:
                    stats["retries"] += 1

                # Thu thập RSSI từ RadioTap
                if _packet.haslayer(RadioTap):
                    rssi = getattr(
                        _packet[RadioTap],
                        "dBm_AntSignal",
                        None
                    )

                    if rssi is not None:
                        stats["rssi_list"].append(float(rssi))

                # Thêm Client vào tập hợp STA duy nhất
                if sta is not None and sta != "FF:FF:FF:FF:FF:FF":
                    stats["stas"].add(sta)
    
    def _flush_to_csv(self):
        """Tính KPI + Bổ sung thông tin AP và ghi dữ liệu vào CSV."""
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with self.lock:
            if not self.ap_stats:
                return

            with open(HISTORY_CSV_PATH, mode="a", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)

                for bssid, stats in self.ap_stats.items():
                    total = stats["total"]

                    if total == 0:
                        continue

                    retries = stats["retries"]

                    # Tính xác suất đụng độ (Probability of Collision - p_c dựa trên retry_rate)
                    retry_rate = retries / total
                    p_c = retry_rate
                    
                    # Tính RSSI trung bình trong chu kỳ
                    rssi_list = stats["rssi_list"]
                    avg_rssi = (
                        sum(rssi_list) / len(rssi_list)
                        if rssi_list else None
                    )

                    # Tra cứu thông tin SSID và Channel từ Beacon
                    ap_info = self.ssid_map.get(bssid, {})

                    ssid = ap_info.get("ssid") or "<Hidden>"
                    ch = ap_info.get("channel") or stats["channel"]

                    # Đếm số lượng Client thu thập được trong 10s sniffing 
                    # (không đảm bảo các thiết bị đó vẫn đang kết nối với AP tại thời điểm ghi CSV)
                    sta_count = len(stats["stas"])

                    # Ghi dữ liệu vào CSV
                    writer.writerow([
                        now_str,
                        bssid,
                        ssid,
                        ch,
                        f"{avg_rssi:.2f}",
                        total,
                        retries,
                        f"{p_c:.4f}",
                        sta_count
                    ])

            # Reset bộ đếm cho chu kỳ tiếp theo
            self.ap_stats.clear()
    
    def _etl_loop(self):
        """Luồng lưu trữ: Tính toán p_c và ghi vào CSV mỗi 10 giây."""

        print("[*] Luồng ghi dữ liệu CSV khởi động...")

        while not self.stop_event.is_set():

            # Chờ 10 giây hoặc thoát ngay khi nhận tín hiệu dừng
            if self.stop_event.wait(10):
                break

            self._flush_to_csv()

        print("[*] Luồng ETL đã dừng.")

    def run(self):
        """Khởi chạy hệ thống Sniffing và quản lý Graceful Shutdown (Dừng luồng an toàn)."""

        try:
            # 1. Khởi tạo và lưu luồng nhảy kênh
            self.hopper_thread = threading.Thread(
                target=self._channel_hopper,
                daemon=True
            )

            # 2. Khởi tạo và lưu luồng ETL
            self.etl_thread = threading.Thread(
                target=self._etl_loop,
                daemon=True
            )

            # 3. Khởi động hai luồng
            self.hopper_thread.start()
            self.etl_thread.start()

            print("[+] Đang tiến hành Sniffing... (Nhấn Ctrl+C để dừng)")

            # 4. Chạy Sniffing trên luồng Main
            sniff(
                iface=self.iface,
                prn=self._process_packet,
                store=0,
                filter="type data or (type mgt subtype beacon)",
                stop_filter=lambda _: self.stop_event.is_set()
            )

        except KeyboardInterrupt:
            print("\n[!] Nhận tín hiệu Ctrl+C. Đang dừng hệ thống...")

        finally:
            # 5. Phát tín hiệu dừng toàn bộ hệ thống
            self.stop_event.set()

            # 6. Chờ hai luồng kết thúc an toàn
            if hasattr(self, "hopper_thread") and self.hopper_thread.is_alive():
                print("[!] Hopper Thread chưa kết thúc")
                self.hopper_thread.join(timeout=2)

            if hasattr(self, "etl_thread") and self.etl_thread.is_alive():
                print("[!] ETL Thread chưa kết thúc")
                self.etl_thread.join(timeout=2)

            # 7. Xả dữ liệu cuối cùng vào CSV
            self._flush_to_csv()

            print("[+] Đã hoàn tất quá trình dừng hệ thống.")

if __name__ == "__main__":
    # Đảm bảo bạn đã chạy script enable_monitor_mode.sh để kích hoạt wlan0mon trước
    sniffer = USBSniffer(iface="wlan0mon")
    try:
        sniffer.run()
    except KeyboardInterrupt:
        print("\n[🛑] Đã dừng thu thập dữ liệu vô tuyến.")