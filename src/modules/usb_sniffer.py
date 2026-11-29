import os
import subprocess
import threading
import time
import csv
from datetime import datetime
from scapy.all import sniff
from scapy.layers.dot11 import Dot11, RadioTap, Dot11Beacon, Dot11Elt

# Cấu hình file xuất dữ liệu cho data_visualization.ipynb
HISTORY_CSV_PATH = "data/processed/telemetry_history_v2.csv"
CHANNELS = (1, 6, 11, 36, 40, 44, 48, 149, 153, 157, 161, 165)
CHANNEL_SCAN_SECONDS = 30
CHANNEL_DWELL_SECONDS = 0.5
GATEWAY_MAC = "00:15:5d:d8:73:d3".upper()

def select_active_channels(beacon_counts, channels=CHANNELS, max_channels=2):
    channel_order = {channel: index for index, channel in enumerate(channels)}
    active = [
        channel for channel in channels
        if beacon_counts.get(channel, 0) > 0
    ]
    return sorted(
        active,
        key=lambda channel: (-beacon_counts[channel], channel_order[channel]),
    )[:max_channels]

class SmartChannelHopper:
    def __init__(self, iface_mon, all_channels=CHANNELS,
                scan_duration=CHANNEL_SCAN_SECONDS,
                dwell_time=CHANNEL_DWELL_SECONDS):
        self.iface_mon = iface_mon
        self.all_channels = list(all_channels)
        self.scan_duration = scan_duration
        self.dwell_time = dwell_time
        self._beacon_counts = {ch: 0 for ch in self.all_channels}
        self._lock = threading.Lock()
        self._phase = "discovery"
        self._pinned_channels = []
        self._current_channel = None
        self.stop_event = threading.Event()

    @property
    def current_channel(self):
        return self._current_channel

    def record_beacon(self, channel):
        with self._lock:
            if self._phase == "discovery" and channel in self._beacon_counts:
                self._beacon_counts[channel] += 1

    def _set_channel(self, ch):
        self._current_channel = ch
        try:
            subprocess.run(["iw", "dev", self.iface_mon, "set", "channel", str(ch)], 
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=2, check=False)
        except subprocess.TimeoutExpired:
            print(f"Timeout khi chuyển sang kênh {ch}")
        

    def run(self):
        print(f"[📡] Smart Channel Hopper khởi động trên {self.iface_mon}")
        scan_start = time.time()
        while (time.time() - scan_start) < self.scan_duration:
            for ch in self.all_channels:
                if (time.time() - scan_start) >= self.scan_duration:
                    break
                self._set_channel(ch)
                time.sleep(self.dwell_time)

        with self._lock:
            self._pinned_channels = select_active_channels(
                self._beacon_counts, self.all_channels
            )
            self._phase = "pinned"

        if not self._pinned_channels:
            self._pinned_channels = list(self.all_channels)
            print(f"[⚠️] Không phát hiện beacon! Giữ nguyên {len(self.all_channels)} kênh.")
        else:
            print(f"[✅] Phase 2: Channel Pinning — khóa kênh: {self._pinned_channels}")

        while not self.stop_event.is_set():
            for ch in self._pinned_channels:
                self._set_channel(ch)
                self.stop_event.wait(self.dwell_time)
                
class USBSniffer:
    def __init__(self, iface="wlan0mon", channels=CHANNELS,
            _scan_duration=CHANNEL_SCAN_SECONDS,
            _dwell_time=CHANNEL_DWELL_SECONDS,
            gateway_mac=GATEWAY_MAC):
        self.iface = iface
        self.channels = [1, 6, 11, 36, 40, 44, 48] # Các kênh 2.4GHz và 5GHz phổ biến
        self.ap_stats = {}
        self.lock = threading.Lock()
        self.current_channel = 1
        self.hopper = SmartChannelHopper(iface_mon=self.iface, all_channels=channels, 
                                        scan_duration=_scan_duration, 
                                        dwell_time=_dwell_time, stop_event=self.stop_event)
        self.ssid_map = {} # Dictionary lưu ánh xạ BSSID --> {"ssid", "channel"} thu được từ các gói Beacon
        self.stop_event = threading.Event() # Cờ báo hiệu tất cả luồng nền dừng lại an toàn 

    def _parse_mac_frame(self, pkt):
        """Trích xuất BSSID, Source và Destination từ Infrastructure Data Frames."""
        """Điều kiện nhân diện BSS Infrastructure
        [To DS, From DS, Ý NGHĨA]
        [0, 0, Không truyền qua BSS]
        [1, 0, UpLink: Client --> AP]
        [0, 1, Downlink: Client <-- AP]
        [1, 1, WDS/ Ad-hoc/ 4-address frame]"""
        # 1. Kiểm tra Dot11 layer
        dot11 = pkt.getlayer(Dot11)

        if dot11 is None or dot11.type != 2:
            return None

        # 2. Tách hai bit To DS và From DS
        fc_field = int(dot11.FCfield)

        to_ds = bool(fc_field & 0x01)
        from_ds = bool(fc_field & 0x02)

        # 3. Chỉ chấp nhận Infrastructure BSS (01 hoặc 10)
        if to_ds == from_ds:
            return None

        # 4. Ánh xạ địa chỉ MAC theo chiều truyền dữ liệu
        if to_ds:  # Uplink: Client -> AP
            bssid = dot11.addr1
            src_addr = dot11.addr2
            dst_addr = dot11.addr3

        else:      # Downlink: AP -> Client
            dst_addr = dot11.addr1
            bssid = dot11.addr2
            src_addr = dot11.addr3

        # 5. Kiểm tra tính hợp lệ của các địa chỉ
        if not bssid or not src_addr or not dst_addr:
            return None

        # BSSID phải là địa chỉ MAC unicast
        try:
            first_octet = int(bssid.split(":")[0], 16)

            if first_octet & 0x01:
                return None

        except (ValueError, IndexError):
            return None

        # 6. Xác định STA và Chuẩn hóa địa chỉ MAC
        sta = src_addr if to_ds else dst_addr
        return (
            bssid.upper(),
            src_addr.upper(),
            dst_addr.upper(),
            sta.upper()
        )
    
    def _classify_phy_preamble(self, pkt):
        """
        PHY Preamble Sensing — Phân loại khung tin Wi-Fi qua tiêu đề tầng Vật lý.

        Ứng dụng nguyên lý từ US Patent 10,637,706 B2 (Packet Format Detection):
        Thay vì giải mã toàn bộ Payload hoặc tính ma trận CSI nặng nề, chỉ đọc
        các cờ hiệu (flags) trong Radiotap header mà card Wi-Fi Monitor Mode cung
        cấp sẵn. Kernel Linux + mac80211 tự động decode cờ RL-SIG/HE-SIG-A/VHT-SIG
        từ 4µs Preamble và trình bày trong Radiotap present bitmask.

        Phân loại PHY Format:
        - 'HE_MU' : Wi-Fi 6 Multi-User OFDMA (Radiotap bit 24 HE_MU bật)
        - 'HE_SU' : Wi-Fi 6 Single-User     (Radiotap bit 23 HE bật, không có HE_MU)
        - 'VHT'   : Wi-Fi 5 (802.11ac)       (Radiotap bit 21 VHT bật)
        - 'HT'    : Wi-Fi 4 (802.11n)        (Radiotap bit 19 MCS bật)
        - 'LEGACY': Wi-Fi cũ (802.11a/b/g)   (Chỉ có Rate field, không HT/VHT/HE)

        Ngoài ra trích xuất: noise_floor (dBm), L-SIG rate (Mbps)

        Returns:
            dict: {
                'phy_format': str,       # 'HE_MU', 'HE_SU', 'VHT', 'HT', 'LEGACY'
                'has_rlsig': bool,       # True nếu Radiotap bit L_SIG (27) bật
                'noise_floor': float,    # dBm_AntNoise hoặc None
                'lsig_rate': int|None,   # L-SIG data rate (x0.5 Mbps) hoặc None
            }
        """
        result = {
            'phy_format': 'LEGACY',
            'has_rlsig': False,
            'noise_floor': None,
            'lsig_rate': None,
        }

        if not pkt.haslayer(RadioTap):
            return result

        rt = pkt.getlayer(RadioTap)
        present = rt.present if hasattr(rt, 'present') and rt.present else 0

        # === Radiotap present bitmask (IEEE 802.11 Radiotap Capture Header) ===
        # Bit 19: MCS         → khung HT (Wi-Fi 4 / 802.11n)
        # Bit 21: VHT         → khung VHT (Wi-Fi 5 / 802.11ac)
        # Bit 23: HE          → khung HE (Wi-Fi 6 / 802.11ax) — detect qua RL-SIG
        # Bit 24: HE_MU       → khung HE Multi-User (OFDMA)
        # Bit 27: L_SIG       → trường L-SIG/RL-SIG có mặt (US Patent 10,637,706 B2)

        BIT_MCS    = 1 << 19   # HT (Wi-Fi 4)
        BIT_VHT    = 1 << 21   # VHT (Wi-Fi 5)
        BIT_HE     = 1 << 23   # HE (Wi-Fi 6) — cờ RL-SIG đã được kernel decode
        BIT_HE_MU  = 1 << 24   # HE MU-OFDMA
        BIT_L_SIG  = 1 << 27   # L-SIG field present (RL-SIG indicator)

        # --- Detect RL-SIG (Repeated L-SIG) ---
        # Theo US Patent 10,637,706 B2: sự xuất hiện cờ RL-SIG (lặp lại L-SIG bằng
        # điều chế BPSK) là dấu hiệu quyết định phân biệt khung Wi-Fi 6 (HE) với
        # khung Legacy/HT/VHT. Kernel mac80211 tự động detect RL-SIG và set bit 27.
        if present & BIT_L_SIG:
            result['has_rlsig'] = True
            # Trích xuất L-SIG Rate nếu có
            if hasattr(rt, 'lsig_rate') and rt.lsig_rate is not None:
                result['lsig_rate'] = int(rt.lsig_rate)

        # --- Phân loại PHY Format theo thứ tự ưu tiên ---
        if present & BIT_HE_MU:
            # HE MU-OFDMA: Router đang phục vụ nhiều client đồng thời trên các
            # Resource Unit (RU 26/52/106/242-tone) song song
            result['phy_format'] = 'HE_MU'
        elif present & BIT_HE:
            # HE Single-User: Khung Wi-Fi 6 nhưng chỉ phục vụ 1 client tại 1 thời điểm
            result['phy_format'] = 'HE_SU'
        elif present & BIT_VHT:
            result['phy_format'] = 'VHT'
        elif present & BIT_MCS:
            result['phy_format'] = 'HT'
        # else: LEGACY (mặc định)

        # --- Trích xuất Noise Floor ---
        if hasattr(rt, 'dBm_AntNoise') and rt.dBm_AntNoise is not None:
            noise = int(rt.dBm_AntNoise)
            # Lọc giá trị bất thường (driver trả 0 hoặc giá trị dương vô nghĩa)
            if -120 <= noise <= -20:
                result['noise_floor'] = float(noise)

        return result
    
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
            current_ch = self.hopper.current_channel
            if current_ch is not None: 
                self.hopper.record_beacon(current_ch)
            if bssid is not None:
                with self.lock:
                    self.ssid_map[bssid] = {"ssid": ssid, "channel": channel}
            return
        
        # Chỉ phân tích Data Frames (type == 2) để đo đụng độ thực tế
        if _packet.type == 2:
            # Tầng MAC: Lấy BSSID (Định danh AP) từ Address 1, 2 hoặc 3 tùy vào hướng cờ To-DS/From-DS
            fc_field = int(_packet.FCfield)
            result = self._parse_mac_frame(_packet)
            if result is None:
                return
            bssid, src_mac, dst_mac, sta = result
            
            # PHY Preamble Sensing
            phy_info = self._classify_phy_preamble(_packet)
            
            with self.lock:
                # Khởi tạo thống kê AP nếu chưa tồn tại
                if bssid not in self.ap_stats:
                    self.ap_stats[bssid] = {
                        "internet_data": 0, "internet_retry": 0,
                        "local_data": 0, "local_retry": 0,
                        "rssi_list": [], "clients": set(),
                        "channel": self.hopper.current_channel,
                        "he_su_frames": 0, "he_mu_frames": 0,
                        "vht_frames": 0, "ht_frames": 0,
                        "legacy_frames": 0, "rlsig_detected": 0,
                        "noise_floor_samples": [],
                    }

                stats = self.ap_stats[bssid]
                is_retry = (fc_field & 0x08) != 0

                # Phân luồng Internet vs Local
                if src_mac == self.gateway_mac or dst_mac == self.gateway_mac:
                    stats["internet_data"] += 1
                    if is_retry:
                        stats["internet_retry"] += 1
                else:
                    stats["local_data"] += 1
                    if is_retry:
                        stats["local_retry"] += 1

                # 4. Lọc nhiễu vật lý RSSI từ RadioTap
                if _packet.haslayer(RadioTap):
                    rssi = getattr(_packet[RadioTap], "dBm_AntSignal", None)
                    if rssi is not None and -95 <= float(rssi) <= -20:
                        stats["rssi_list"].append(float(rssi))

                # 5. Đếm Client (STA) cả chiều Uplink và Downlink
                if sta and sta not in (bssid, self.gateway_mac, "FF:FF:FF:FF:FF:FF"):
                    stats["clients"].add(sta)

                # Cập nhật bộ đếm PHY Preamble
                fmt = phy_info["phy_format"]
                if fmt == "HE_MU":
                    stats["he_mu_frames"] += 1
                elif fmt == "HE_SU":
                    stats["he_su_frames"] += 1
                elif fmt == "VHT":
                    stats["vht_frames"] += 1
                elif fmt == "HT":
                    stats["ht_frames"] += 1
                else:
                    stats["legacy_frames"] += 1

                if phy_info["has_rlsig"]:
                    stats["rlsig_detected"] += 1
                if phy_info["noise_floor"] is not None:
                    stats["noise_floor_samples"].append(phy_info["noise_floor"])

    def _sniff_worker(self):
        """Luồng nền chạy Scapy kèm bộ lọc BPF ở tầng Kernel."""
        sniff(
            iface=self.iface,
            prn=self._process_packet,
            store=0,
            filter="type data or (type mgt subtype beacon)",
            stop_filter=lambda _: self.stop_event.is_set(),
        )

    def start(self):
        """Khởi chạy các luồng thu thập không chặn luồng chính."""
        self.stop_event.clear()
        self.hopper_thread = threading.Thread(
            target=self.hopper.run, daemon=True
        )
        self.sniff_thread = threading.Thread(
            target=self._sniff_worker, daemon=True
        )
        self.hopper_thread.start()
        self.sniff_thread.start()
        print(f"[+] USBSniffer đã khởi chạy trên {self.iface}.")

    def pop_snapshot(self):
        """Trả dữ liệu tích lũy kèm SSID/Channel và reset bộ đếm an toàn."""
        snapshot = {}
        with self.lock:
            for bssid, stats in self.ap_stats.items():
                ap_info = self.ssid_map.get(bssid, {})
                entry = dict(stats)
                entry["ssid"] = ap_info.get("ssid") or "<Hidden>"
                entry["channel"] = ap_info.get("channel") or stats.get("channel")
                snapshot[bssid] = entry
            self.ap_stats.clear()
        return snapshot

    def stop(self):
        """Dừng an toàn luồng nhảy kênh và luồng bắt gói."""
        self.stop_event.set()
        for t in (getattr(self, "hopper_thread", None), getattr(self, "sniff_thread", None)):
            if t is not None and t.is_alive():
                t.join(timeout=2)
        print("[+] USBSniffer đã dừng an toàn.")

if __name__ == "__main__":
    sniffer = USBSniffer(iface="wlan0mon", scan_duration=15)
    sniffer.start()
    try:
        while True:
            time.sleep(10)
            snap = sniffer.pop_snapshot()
            print(f"[TEST] Số AP ghi nhận: {len(snap)}")
            for bssid, st in snap.items():
                total = st["internet_data"] + st["local_data"]
                print(f"  - {bssid} ({st['ssid']}) | CH:{st['channel']} | Pkts:{total} | STAs:{len(st['clients'])}")
    except KeyboardInterrupt:
        print("\n[🛑] Đang dừng test USBSniffer...")
        sniffer.stop()