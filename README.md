# HỆ THỐNG TỐI ƯU HÓA TÀI NGUYÊN VÔ TUYẾN COGNITIVE WI-FI ĐẦU CUỐI (KHKT 2026)

### *Quy hoạch Topology Vật lý (FDTD/Ray-Tracing) & Điều phối RRM Liên tầng 8D-State / 7D-Action bằng Học Tăng Cường Sâu PPO trên Phần cứng OpenWrt*

---

## MỤC LỤC

1. [Tổng quan Hệ thống, Triết lý Thượng Tôn Người Dùng & Mô hình Toán học (M ≫ N)](#1-tổng-quan-hệ-thống-triết-lý-thượng-tôn-người-dùng--mô-hình-toán-học-m--n)
2. [Bài toán 1: Quy hoạch Cấu trúc Không gian Vật lý & Khởi tạo Hạ tầng Tự động (Zero-Touch Provisioning)](#2-bài-toán-1-quy-hoạch-cấu-trúc-không-gian-vật-lý--khởi-tạo-hạ-tầng-tự-động-zero-touch-provisioning)
3. [Bài toán 2: Mô hình Hóa Continuous-Markov POMDP, Lõi Vật lý 4 Tầng & Kiến trúc PPO (v3)](#3-bài-toán-2-mô-hình-hóa-continuous-markov-pomdp-lõi-vật-lý-4-tầng--kiến-trúc-ppo-v3)
4. [Các Điểm nhấn Công nghệ Phần cứng Thực tế Tích hợp trong Mã nguồn](#4-các-điểm-nhấn-công-nghệ-phần-cứng-thực-tế-tích-hợp-trong-mã-nguồn)
5. [Hiệu dụng Nâng cấp Mã nguồn v3 & Công cụ Tự Kiểm chứng / Tái lập Thực nghiệm](#5-hiệu-dụng-nâng-cấp-mã-nguồn-v3--công-cụ-tự-kiểm-chứng--tái-lập-thực-nghiệm)
6. [Cấu trúc Thư mục Dự án](#6-cấu-trúc-thư-mục-dự-án)
7. [Hướng dẫn Triển khai Thực tiễn Từng Bước trên Phần cứng (Step-by-Step Guide)](#7-hướng-dẫn-triển-khai-thực-tiễn-từng-bước-trên-phần-cứng-step-by-step-guide)

---

## 1. TỔNG QUAN HỆ THỐNG, TRIẾT LÝ THƯỢNG TÔN NGƯỜI DÙNG & MÔ HÌNH TOÁN HỌC (M ≫ N)

### 1.1. Bối cảnh và Bài toán Thực tiễn

Trong môi trường mật độ thiết bị cao và biến động mạnh theo thời gian như trường học, giảng đường và hội trường, mạng Wi-Fi cấu hình tĩnh truyền thống (**Hệ thống $`N`$**) bộc lộ 4 điểm nghẽn cốt lõi:

1. **Nhiễu đồng kênh (CCI) và sập cụm gộp kênh phụ (Secondary-Channel Jamming):** Ghim cố định kênh `36 / HE80` khiến toàn bộ cụm kênh `80 MHz` sụt thông lượng khi chỉ một kênh con `20 MHz` bị can nhiễu.
2. **Bão va chạm CSMA/CA & thăm dò tốc độ mù quáng (Minstrel Blind Probing):** Trong giờ giải lao hàng trăm thiết bị di chuyển gây phai mờ kênh; bộ thích ứng tốc độ tự do tiếp tục thử nghiệm mức `MCS 10–11` khiến tỷ lệ lỗi khung, truyền lại (`Retry Rate`) và xác suất va chạm ($`p_c`$) tăng vọt.
3. **Phình bộ đệm (Bufferbloat) & Lão hóa kênh (CSI Aging):** Hàng đợi FIFO tích tụ lượng lớn gói tin đẩy độ trễ đuôi phân vị thứ 99 ($`\mathrm{Latency}_{\mathrm{P99}}`$) lên hàng trăm mili-giây; đồng thời khung thăm dò *NDP Sounding* của Beamforming bị lỗi pha khi thiết bị di chuyển nhanh, gây lãng phí Airtime.
4. **Lãng phí Airtime do phát Beacon quảng bá dư thừa:** Các SSID chuyên biệt (như mạng Giáo viên `School_Teacher`) phát khung Beacon định kỳ liên tục 24/7 ngay cả khi phòng học không có giáo viên sử dụng.

Dự án **Cognitive Wi-Fi (KHKT 2026)** chuyển đổi hạ tầng tĩnh ($`N`$) sang **Hệ sinh thái Nhận thức Thích ứng Thời gian thực vận hành bằng Học Tăng Cường Sâu PPO ($`M`$)**, kết hợp quy hoạch vật lý trước triển khai với điều khiển vòng kín **Hardware-In-The-Loop (HIL)** trên Router thương mại OpenWrt.

```text
       HẠ TẦNG TRUYỀN THỐNG (N - Tĩnh)                     HỆ THỐNG COGNITIVE WI-FI (M - Thích ứng)
+-------------------------------------------+      +----------------------------------------------------------+
| - Quy hoạch cảm tính, lắp dư thừa AP      |      | - FDTD/Ray-Tracing Field Memoization & Phân vùng Zone    |
| - Kênh 36 / HE80 / Tx 20dBm / MCS 11 tĩnh | ---> | - PPO Dual-Sensing 8D -> 7D-Action (45,360 cấu hình RRM) |
| - Bufferbloat hàng đợi FIFO (P99 bùng nổ) |      | - MAC Guard: ATF (airtime_flags) + Dynamic AQL + iTXQ    |
| - Phát Beacon Teacher 24/7 tốn Airtime    |      | - Adaptive VAP Pruning + 802.11i RSN Beacon Baiting      |
| - Treo Router phải rút nguồn thủ công     |      | - Dual Fail-Safe Out-of-Band: Soft Rescue & Sonoff 220V |
+-------------------------------------------+      +----------------------------------------------------------+
```

### 1.2. Triết lý Cốt lõi: "Thượng Tôn Chất Lượng Người Dùng" (User Quality Supremacy)

Mọi quyết định điều phối của tác tử AI và các mô-đun tiết kiệm tài nguyên (Green AI) đều phải tuân thủ các **ràng buộc vận hành cứng (Hard Constraints)**:

- **Độ trễ đuôi phân vị thứ 99 ($`\mathrm{Latency}_{\mathrm{P99}}`$):** $`\le 15.0\,\mathrm{ms}`$.
- **Tỷ lệ mất gói đường truyền ($`\mathrm{LossPct}`$):** $`< 1.0\%`$.
- **Bảo vệ phiên kết nối hiện hữu:** Tuyệt đối không tắt giao diện mạng Giáo viên khi còn $`\ge 1`$ thiết bị giáo viên kết nối; khi bật/tắt VAP giáo viên ưu tiên lệnh `hostapd_cli` (khi router có cài `hostapd-utils`) hoặc fallback sang `uci` + `wifi reload` kèm kiểm chứng trạng thái thực từ `iw dev`.

### 1.3. Mô hình Toán học Chứng minh Ưu thế Hệ thống (M ≫ N)

#### A. Chỉ số Hiệu quả Tổng thể ($\text{Index}_{VN}$)
$$\text{Index}_{VN} = \frac{\text{Throughput} \times (1 - \text{PER})}{\text{Latency}_{\text{P99}} \times (\text{CapEx} \times \text{OpEx}_{\text{Setup}})}$$

#### B. Hàm Tiện ích Tuyến tính Tổng hợp $U(X)$
$$U(X) = \alpha \cdot \text{Goodput} - \beta \cdot \text{Latency}_{\text{P99}} - \gamma \cdot \text{CapEx} - \delta \cdot \text{OpEx}, \quad (\beta \gg \alpha > 0)$$

Khi mật độ thiết bị và nhiễu tăng cao, $\text{Latency}_{\text{P99}}$ của hệ thống tĩnh $N$ bùng nổ do Bufferbloat làm $U(N)$ rơi xuống miền âm, trong khi hệ thống $M$ giữ vững $\text{Latency}_{\text{P99}} \le 15\,\text{ms}$ và đạt $U(M) \gg U(N)$.

---

## 2. BÀI TOÁN 1: QUY HOẠCH CẤU TRÚC KHÔNG GIAN & TỰ ĐỘNG KHỞI TẠO HẠ TẦNG (ZERO-TOUCH PROVISIONING)

### 2.1. Mô phỏng Trường Sóng Vật lý FDTD & Cơ chế Fast Performance Profiling ([`notebooks/01_topology_raytracing.ipynb`](notebooks/01_topology_raytracing.ipynb))

Hệ thống số hóa mặt bằng thực tế ($40\,\text{m} \times 20\,\text{m}$) từ bản quét LiDAR Polycam qua tiền xử lý OpenCV, sau đó ánh xạ trực tiếp sang ma trận hằng số điện môi $\varepsilon_r$ và độ dẫn điện $\sigma$ theo khuyến nghị quốc tế **ITU-R P.2040-3** (Bê tông: $\varepsilon_r = 5.31, \sigma = 0.03\,\text{S/m}$; Cửa gỗ/vách kính: $\varepsilon_r = 1.99, \sigma = 0.005\,\text{S/m}$; Không khí: $\varepsilon_r = 1.0$) trên bộ giải phương trình Maxwell miền thời gian **FDTD (MEEP)** ở độ phân giải $6\,\text{pixels/m}$ (lưới $240 \times 120 = 28,800\,\text{pixels}$, lớp biên hấp thụ $\text{PML} = 1.0\,\text{m}$, lan truyền $120$ đơn vị thời gian $\approx 1,440$ bước).

Để khắc phục điểm nghẽn tính toán khi duyệt tổ hợp hàng trăm cấu hình AP, dự án xây dựng bộ đo lường hiệu năng **Fast Performance Profiling (`FastFDTDProfiler`)** kết hợp kỹ thuật **Lưu trữ Trường Suy hao Chuẩn hóa (`GLOBAL_FIELD_CACHE` / Field Memoization)**:
- **Phân tách pha tính toán:** Tách bạch hoàn toàn pha giải phương trình vi phân FDTD ($\approx 14.5\,\text{s/tọa độ}$, độ phức tạp $O(N \cdot T_{\text{FDTD}})$) khỏi pha đánh giá đại số trên đồ thị & chất điểm người dùng ($< 1\,\text{ms/cấu hình}$).
- **Tái sử dụng trường sóng $O(1)$:** Dựa trên tính tuyến tính của phương trình Maxwell trong môi trường vật liệu tĩnh, bản đồ suy hao đường truyền chuẩn hóa $\text{PL}_{\text{norm}}(x,y)$ (lấy mốc năng lượng tại phân vị $99.5\%$ và suy hao tham chiếu $-22.0\,\text{dB}$) chỉ cần giải **một lần duy nhất** cho mỗi tọa độ ứng viên $(x,y)$ và lưu vào `GLOBAL_FIELD_CACHE`. Mọi thay đổi về công suất phát, kênh tần số, băng thông hoặc phân tầng phần cứng tại cùng tọa độ đều truy xuất từ cache trong $O(1)$, đạt hệ số tăng tốc (`Speedup`) lên hàng chục đến hàng trăm lần.
- **Báo cáo định lượng tự động:** `FastFDTDProfiler.report()` thống kê chi tiết `fdtd_calls`, `cache_hits`, `graph_build_time_s`, `graph_eval_calls`, số lần `incremental_updates` và tách riêng thời gian `Render Heatmap 2D` (chỉ chạy một lần ở bước trực quan hóa).

---

### 2.2. Kiến trúc Khai báo AP 3 Lớp (Pháp lý – Phần cứng – Vận hành RL) & Công thức RSSI theo EIRP

Thay cho cách khai báo AP dạng tuple phẳng rời rạc dễ sinh cấu hình bất hợp lệ (như gán kênh tâm 80 MHz `CH42`/`CH155` cho băng thông `20 MHz` hoặc vượt trần bức xạ), mã nguồn chuẩn hóa cấu trúc AP thành **3 lớp tách biệt**, vừa tuân thủ quy định tần số vừa đồng bộ 1-1 với không gian hành động 7 chiều của Bài toán 2:

1. **Lớp 1 — Ràng buộc Pháp lý Vô tuyến (`SubBandRule` & `VN_REGULATORY_RULES`):**
   - Mô hình hóa quy hoạch phổ tần miễn cấp phép tại Việt Nam / ETSI (tham chiếu **QCVN 54:2020/BTTTT**, **QCVN 65:2021/BTTTT**, **Thông tư 08/2021/TT-BTTTT**, tài liệu thiết kế RF Cisco & Aruba) cho các băng con `2.4G_ISM`, `5G_UNII1` (`36, 40, 44, 48`), `5G_UNII2A` (`52..64`, bắt buộc DFS/TPC) và `5G_UNII3` (`149, 153, 157, 161`).
   - Tự động kiểm duyệt kênh sơ cấp hợp lệ theo băng thông (`find_subband_for_channel`, `get_valid_non_dfs_channels`), ưu tiên kênh **5 GHz Non-DFS** để tránh rớt mạng do radar và cưỡng chế giới hạn trần công suất bức xạ đẳng hướng tương đương ($\text{EIRP}_{\max} = 23.0\,\text{dBm}$ cho băng 5 GHz trong nhà).
2. **Lớp 2 — Hồ sơ Phân tầng Phần cứng (`HardwareTierProfile` & `HARDWARE_TIERS_DB`):**
   - Định nghĩa đặc tính vật lý cố định của 3 phân tầng thiết bị: **`Tier-1`** (Enterprise Legacy Wi-Fi 5 `802.11ac` 4×4, `MCS <= 9`, độ lợi ăng-ten $5.0\,\text{dBi}$, không hỗ trợ BSS Coloring/OFDMA/TWT, $\text{CapEx} = 3.0$, $12\text{–}22\,\text{W}$), **`Tier-2`** (COTS Wi-Fi 6 `802.11ax` 2×2 như Xiaomi AX3000T, `MCS <= 11`, $4.0\,\text{dBi}$, hỗ trợ đầy đủ BSS Coloring/OFDMA/Beamforming/TWT, $\text{CapEx} = 1.0$, $5.5\text{–}12\,\text{W}$) và **`Tier-3`** (Wi-Fi 6 phổ thông khu hành lang, `MCS <= 9`, $3.0\,\text{dBi}$, không Beamforming, $\text{CapEx} = 0.5$, $3.5\text{–}8\,\text{W}$).
   - Bổ sung giới hạn tải kết nối đồng thời (`max_clients`) và công suất điện tiêu thụ (`idle_power_w`, `max_power_w`) làm cơ sở định lượng trực tiếp chi phí vận hành năng lượng (`OpEx`).
3. **Lớp 3 — Đặc tả Điểm truy cập Vận hành (`APSpec`):**
   - Kết hợp thuộc tính không gian lắp đặt 3D `(x, y, z_m, mount_type, zone_type, tier_id)` với các tham số điều khiển thời gian thực của Bài toán 2 (`channel`, `bw_mhz`, `tx_dBm`, `mcs_cap`, `beacon_interval_ms`, `obss_pd_dBm`, `bss_color`, `beamforming_enabled`, `cable_loss_dB`).
   - Cơ chế hậu kiểm `validate_and_enforce_regulatory()` tự động kẹp công suất phát dẫn điện $P_{\text{Tx}}$ không vượt quá giới hạn phần cứng và trần pháp lý $\text{EIRP}_{\max}$, đồng thời vô hiệu hóa tính năng không được phần cứng hỗ trợ.

#### Mô hình Quỹ Đường truyền RSSI theo EIRP & Chồng lấn Phổ Kênh gộp
Công suất bức xạ đẳng hướng tương đương ($\text{EIRP}$) và công suất phát hiệu dụng quy đổi ($P_{\text{eff}}$) so với trường FDTD chuẩn hóa được xác định theo:

$$\text{EIRP}_k = P_{\text{Tx}, k} + G_{\text{ant}, k} - L_{\text{cable}, k} \le \text{EIRP}_{\max}(\text{SubBand})$$

$$P_{\text{eff}, k} = \text{EIRP}_k - \Delta\text{PL}_{\text{band}}(f_{c,k}) - L_{\text{mount}, k} + G_{\text{TxBF}, k}$$

$$\text{RSSI}_k(x, y) = P_{\text{eff}, k} + \text{PL}_{\text{norm}, k}(x, y)$$

Trong đó:
- $\Delta\text{PL}_{\text{band}}(f_c) = 20\log_{10}(f_c / 2.4)$ là phần suy hao đường truyền tăng thêm khi vận hành ở băng tần $5\,\text{GHz}$ ($\approx 6.4\,\text{dB}$ so với mốc $2.4\,\text{GHz}$).
- $L_{\text{mount}} = 2.0\,\text{dB}$ đối với kiểu gắn tường (`wall`) và $0.0\,\text{dB}$ đối với gắn trần (`ceiling`).
- $G_{\text{TxBF}} = +2.5\,\text{dB}$ khi kích hoạt Beamforming trên thiết bị có hỗ trợ.
- **Tính chồng lấn phổ kênh gộp (`channel_overlap_ratio`):** Thay vì chỉ kiểm tra trùng kênh đơn giản ($c_i = c_j$), hệ thống tính tỷ lệ giao phổ $\rho_{ij} \in [0, 1]$ giữa hai dải tần $[f_{\text{low}}, f_{\text{high}}]$ cho mọi tổ hợp độ rộng `20/40/80 MHz`, kết hợp hệ số giảm nhiễu $\gamma_{\text{color}} \in \{0.30, 0.45, 0.85, 1.0\}$ tùy theo trạng thái BSS Coloring khác màu và Beamforming; thông lượng hữu dụng được chặn trần bởi bảng hiệu suất phổ MCS (`_MCS_MAX_SPECTRAL_EFF`), độ lợi MIMO hiệu dụng và hệ số quá tải `max_clients`.

---

### 2.3. Đồ thị Xung đột Vô tuyến `RFTopologyGraph` $G=(V,E)$ & Thuật toán Quy hoạch Tham lam 2 Pha

Để loại bỏ việc duyệt lặp ma trận $P = 28,800\,\text{pixels}$ trong vòng lặp tối ưu, hệ thống biểu diễn hạ tầng mạng dưới dạng **Đồ thị Xung đột Vô tuyến vô hướng $G = (V, E)$** (`RFTopologyGraph`) lưu bằng **Danh sách kề (Adjacency List)** kết hợp **Đồ thị hai phía Người dùng – AP**:
- **Đỉnh đồ thị (`APNode`):** Gói gọn đối tượng `APSpec`, chỉ số lưới `grid_idx`, tham chiếu `pl_field` và vector suy hao rút gọn kích thước $U$ (`user_pl_vec`) tại đúng $U = 40$ chất điểm người dùng.
- **Cạnh xung đột ($E$):** Cạnh vô hướng $(v_i, v_j)$ mang trọng số khớp nối nhiễu RF $w_{ij}$ (mW) chỉ được tạo khi sóng giao thoa chéo giữa 2 AP hoặc tại vùng phủ chung của người dùng vượt ngưỡng $\text{OBSS\_PD}$. Nhờ tường bê tông cản sóng, $G$ là đồ thị thưa ($\bar{d} \ll |V|$), cho phép truy xuất toàn bộ AP láng giềng qua `get_neighbors(nid)` trong $O(\deg(v))$ và hỗ trợ **Cập nhật Gia tăng Cục bộ (`incremental_update_node`)** khi đổi kênh/công suất.

Thuật toán `auto_optimize_ap_placement()` tìm nghiệm tối ưu qua **2 pha Tham lam liên hoàn (Graph-Greedy)**:
1. **Pha 1 — Chọn vị trí & Phân tầng phần cứng (Lazy Greedy Max-Heap + Pruning):** Sử dụng hàng đợi ưu tiên **Max-Heap (CELF)** chọn tuần tự tối đa $K_{\max}$ điểm đặt từ danh sách vị trí ứng viên `DEFAULT_CANDIDATE_COORDS` và hồ sơ `CANDIDATE_TIER_PROFILES` (`Tier-2` / `Tier-3`) nhằm tối đa hóa độ lợi biên $\Delta U(v \mid S)$ của hàm mục tiêu hướng người dùng (`UQS`), kết hợp **Tỉa nhánh lân cận** (loại các ứng viên cách AP đã chọn $< d_{\min}$) và **Dừng sớm** khi $\Delta U \le 0$ hoặc $\text{UQS}$ đạt ngưỡng mục tiêu.
2. **Pha 2 — Tô màu Đồ thị DSATUR nhận thức Băng thông & Tinh chỉnh Công suất trên Cạnh:**
   - Hàm `_dsatur_greedy_channel_coloring()` sắp xếp đỉnh theo bộ ưu tiên `(bậc bão hòa dải tần, độ rộng băng thông bw_mhz, bậc đồ thị)` để gán kênh sơ cấp Non-DFS hợp lệ sao cho tổng trọng số nhiễu chồng lấn $\sum w_{ij}\rho_{ij}$ nhỏ nhất, đồng thời cấp phát mã **BSS Color** (`1..63`) không trùng lặp cho các AP Wi-Fi 6 liền kề.
   - Hàm `_edge_based_power_tuning()` duyệt trên các cạnh còn chồng lấn phổ và gọi `incremental_update_node()` để hạ dần `tx_dBm` trong ngưỡng pháp lý nhằm tối ưu $U(X)$ và tiết kiệm điện năng `OpEx`.

#### So sánh Độ phức tạp Thuật toán ($\text{Big-}O$ & $\text{Big-}\Omega$)
*(Với $P = 28,800$ pixels, $N$ vị trí ứng viên, $K$ AP được chọn, $|E|$ cạnh nhiễu, $U$ chất điểm người dùng, $C$ kênh hợp lệ, $T$ phân tầng phần cứng; chi phí tiền xử lý FDTD $O(N \cdot T_{\text{FDTD}})$ chỉ chạy 1 lần duy nhất):*

| Khâu xử lý trong Bài toán 1 | Cách tiếp cận cũ (Lưới Pixel / Vét cạn) | Cách tiếp cận mới (`RFTopologyGraph` + Greedy) | Bản chất cải thiện |
| :--- | :--- | :--- | :--- |
| **Truy xuất AP hàng xóm** | $O(K)$ / $\Omega(K)$ | $O(\deg(v))$ / $\Omega(1)$ | Khai thác tính thưa của đồ thị RF trong nhà |
| **Đánh giá 1 cấu hình Topology** | $O(K^2 P)$ / $\Omega(KP)$ | $O(\|E\| + KU)$ / $\Omega(K + U)$ | Khử hoàn toàn hệ số $P = 28,800$ pixels khỏi vòng lặp |
| **Tối ưu lắp đặt & Phân kênh** | $O\!\left(\binom{N}{K}(CT)^K K^2 P\right)$<br>$\Omega\!\left(\binom{N}{K}(CT)^K K P\right)$ | $O(KNUT + K^2 + KC)$<br>$\Omega(NUT + K + \|E\|)$ | Giảm từ **Hàm mũ (NP-Hard)** xuống **Đa thức bậc thấp** |
---

## 3. BÀI TOÁN 2: MÔ HÌNH HÓA TOÁN HỌC POMDP, CÔNG THỨC VẬT LÝ 4 TẦNG & CÁC TỐI ƯU KỸ THUẬT TRONG HUẤN LUYỆN

Toàn bộ lõi mô phỏng [`src/envs/digital_twin_env.py`](file:///home/chigguaymeovang300475/KHKT_2026_WIFI_RL/src/envs/digital_twin_env.py), môi trường phần cứng [`src/envs/real_router_env.py`](file:///home/chigguaymeovang300475/KHKT_2026_WIFI_RL/src/envs/real_router_env.py), bộ điều phối thực tế [`src/rl_agent/deploy_hil_agent.py`](file:///home/chigguaymeovang300475/KHKT_2026_WIFI_RL/src/rl_agent/deploy_hil_agent.py) và pipeline huấn luyện [`notebooks/training_digital_twin.ipynb`](file:///home/chigguaymeovang300475/KHKT_2026_WIFI_RL/notebooks/training_digital_twin.ipynb) được đồng bộ hóa **1-1** về không gian trạng thái, không gian hành động, kiến trúc mạng trích xuất đặc trưng và hàm phần thưởng.

### 3.1. Không gian Trạng thái Cảm biến Kép 8 Chiều ($\mathcal{S}_t \in \mathbb{R}^8$) & Cửa sổ Thời gian `VecFrameStack(4)` ($\mathbb{R}^{32}$)

Tại mỗi bước thời gian $t$, vector quan sát cơ sở 8 chiều kết hợp **6 chỉ số tầng MAC/Ngữ cảnh** và **2 chỉ số tầng Vật lý (PHY Sensing)**:

$$\mathcal{S}_t = \Big[\,\text{avg\_rssi},\ \text{noise\_floor},\ \text{sta\_count},\ \text{retry\_rate},\ p_c,\ \text{airtime\_util},\ \text{ofdma\_ratio},\ \text{is\_break\_time}\,\Big]^\top$$

| Chiều | Ký hiệu trong Code | Miền giá trị `[OBS_LOW, OBS_HIGH]` | Tầng cảm biến | Công thức & Ý nghĩa Vật lý |
|:---:|---|:---:|:---:|---|
| `obs[0]` | `avg_rssi` | `[-90.0, -30.0]` dBm | MAC / PHY | Cường độ tín hiệu thu trung bình của các trạm đang kết nối (`iw station dump`). |
| `obs[1]` | `noise_floor` | `[-105.0, -50.0]` dBm | **PHY Sensing** | **Subchannel-Aware Noise Floor**: Mức nhiễu nền cực đại trên toàn cụm kênh con 20 MHz đang gộp (`occupied_subs` của `HE20/40/80`): $\text{Noise}_{\text{obs}}(t) = \max_{c \in \text{OccupiedSubs}} N_{\text{true}}(c, t)$. |
| `obs[2]` | `sta_count` | `[0.0, 300.0]` | MAC | Số lượng thiết bị Client đang kết nối thực tế tới AP. |
| `obs[3]` | `retry_rate` | `[0.0, 1.0]` | MAC | Tỷ lệ khung MPDU phải phát lại: $\frac{\Delta \text{tx\_retries}}{\Delta \text{tx\_packets} + \Delta \text{tx\_retries}}$. |
| `obs[4]` | `p_c` | `[0.0, 1.0]` | MAC | Xác suất va chạm gói tin CSMA/CA tổng hợp từ tỷ lệ lỗi phát và mật độ nghẽn Airtime. |
| `obs[5]` | `airtime_util` | `[0.0, 1.0]` | MAC | Tỷ lệ chiếm dụng kênh vô tuyến: $\max\!\left(\frac{\Delta t_{\text{busy}}}{\Delta t_{\text{active}}},\, \text{clip}\!\left(\frac{\text{PPS}}{7500}, 0, 0.98\right)\right)$. |
| `obs[6]` | `ofdma_ratio` | `[0.0, 1.0]` | **PHY Sensing** | Hiệu suất ghép khung đa truy cập phân chia tần số trực giao IEEE 802.11ax (`HE-MU / RU`). |
| `obs[7]` | `is_break_time` | `{0.0, 1.0}` | Context | Cờ ngữ cảnh lịch học (bằng `1.0` trong khung giờ giải lao/chuyển tiết cao điểm roaming, `0.0` trong giờ học). |

Để giải quyết tính quan sát một phần (POMDP) và nắm bắt tốc độ biến thiên của môi trường, 4 khung trạng thái liên tiếp được xếp chồng qua `VecFrameStack(n_stack=4)` tạo thành vector đầu vào **32 chiều**:
$$X_t = \big[\,\mathcal{S}_{t-3}^\top,\ \mathcal{S}_{t-2}^\top,\ \mathcal{S}_{t-1}^\top,\ \mathcal{S}_t^\top\,\big]^\top \in \mathbb{R}^{32}$$

---

### 3.2. Không gian Hành động Đa chiều 7 Vũ khí RRM ($\mathcal{A}_t \in \text{MultiDiscrete}([9, 3, 7, 12, 2, 5, 2])$)

Tác tử PPO điều khiển đồng thời **7 chiều hành động rời rạc** với tổng cộng **$9 \times 3 \times 7 \times 12 \times 2 \times 5 \times 2 = 45,360$ cấu hình RRM**:

$$\mathcal{A}_t = \big[\,a_{\text{ch}},\ a_{\text{bw}},\ a_{\text{tx}},\ a_{\text{mcs}},\ a_{\text{bcn}},\ a_{\text{obss}},\ a_{\text{bf}}\,\big]$$

| Chiều | Vũ khí RRM | Số nấc | Tập giá trị Vật lý ánh xạ | Cơ chế Thực thi trên Phần cứng OpenWrt (`mt76` / `nl80211`) |
|:---:|---|:---:|---|---|
| `act[0]` | **Channel** | `9` | `5GHz Non-DFS`: `[36, 40, 44, 48, 149, 153, 157, 161, 165]`<br>*(2.4GHz map sang `[1, 6, 11]`)* | `uci set wireless.radio1.channel='<CH>'` (Gộp nhóm `RELOAD_DIMS`). |
| `act[1]` | **Bandwidth** | `3` | `["HE20", "HE40", "HE80"]` (`20 / 40 / 80 MHz`) | `uci set wireless.radio1.htmode='<BW>'` (Tự động hạ về `HE20` nếu `CH == 165`). |
| `act[2]` | **Tx Power** | `7` | `[14, 15, 16, 17, 18, 19, 20]` dBm ($P_{\text{tx}} = 14 + a_{\text{tx}}$) | **Áp nóng (Zero-Downtime):** `iw dev phy1-ap0 set txpower fixed <mBm>`. |
| `act[3]` | **MCS Ceiling** | `12` | `HE-MCS 0 .. 11` | **Áp nóng (Zero-Downtime):** `iw dev phy1-ap0 set bitrates he-mcs-5 1:0-<MCS> 2:0-<MCS>` (nếu `MCS=11` gỡ giới hạn). |
| `act[4]` | **Beacon Interval** | `2` | `[80, 300]` ms | `uci set wireless.radio1.beacon_int='<80|300>'`. |
| `act[5]` | **OBSS-PD Reuse** | `5` | Offset `[0, 5, 10, 15, 20]` dB $\leftrightarrow$ Ngưỡng `[-82, -77, -72, -67, -62]` dBm | `uci set wireless.radio1.he_spr_sr_control='4'` & `he_spr_non_srg_obss_pd_max_offset='<off>'`. |
| `act[6]` | **SU-Beamforming** | `2` | `[0 (OFF), 1 (ON)]` | `uci set wireless.radio1.he_su_beamformer='<0|1>'`. |

---

### 3.3. Kiến trúc Mạng Trích xuất Đặc trưng `NormalizedWifiFeaturesExtractor` (Gaussian RBF + Temporal-Delta)

Một phát hiện kỹ thuật quan trọng trong quá trình tối ưu hóa huấn luyện là: nếu đưa thẳng toàn bộ vector `32D` của `VecFrameStack(4)` qua một lớp `Linear(32, 64) + LayerNorm` phẳng, các khung quá khứ $\mathcal{S}_{t-3..\,t-1}$ sẽ làm nhòe (frame smearing) trạng thái hiện tại $\mathcal{S}_t$, đồng thời hiện tượng thiên lệch phổ (spectral bias) của mạng MLP khiến chính sách khó phân giải chính xác 12 nấc bậc thang `HE-MCS` và 7 nấc `Tx Power`.

Hệ thống khắc phục triệt để bằng kiến trúc **`NormalizedWifiFeaturesExtractor`** ([`src/envs/digital_twin_env.py`](file:///home/chigguaymeovang300475/KHKT_2026_WIFI_RL/src/envs/digital_twin_env.py#L122-L168)):
1. **Chuẩn hóa Min-Max về $[-1.0, 1.0]$:**
   $$\tilde{\mathcal{S}}_t = \text{clip}\!\left(2.0 \cdot \frac{\mathcal{S}_t - \text{OBS\_LOW}}{\text{OBS\_HIGH} - \text{OBS\_LOW} + 10^{-6}} - 1.0,\ -1.0,\ 1.0\right) \in \mathbb{R}^8$$
2. **Mở rộng Cơ sở Xuyên tâm Gaussian RBF (8 tâm đều $\mu_k \in \text{linspace}(-1, 1, 8)$ theo Sutton & Barto Ch. 9.5):**
   $$\phi_{i,k}\big(\tilde{\mathcal{S}}_{t,i}\big) = \exp\!\Big(-10.0\,\big(\tilde{\mathcal{S}}_{t,i} - \mu_k\big)^2\Big) \in \mathbb{R}^{8 \times 8} \implies z_t = \Big[\,\tilde{\mathcal{S}}_t \;\Big\|\; \text{vec}\big(\Phi(\tilde{\mathcal{S}}_t)\big)\,\Big] \in \mathbb{R}^{72}$$
3. **Tổng hợp Nhánh Hiện tại (Residual Skip + 3-Layer SiLU MLP) và Nhánh Vi phân Thời gian ($\Delta \tilde{\mathcal{S}}_t = \tilde{\mathcal{S}}_t - \tilde{\mathcal{S}}_{t-1}$):**
   $$h_t = W_{\text{skip}}\,z_t + \text{MLP}_{\text{cur}}(z_t) + 0.15 \cdot \text{MLP}_{\Delta}\big(\tilde{\mathcal{S}}_t - \tilde{\mathcal{S}}_{t-1}\big) \in \mathbb{R}^{64}$$
   Vector đặc trưng $h_t \in \mathbb{R}^{64}$ sau đó đi vào 2 mạng Actor-Critic độc lập `pi = [256, 256]` và `vf = [256, 256]`.

---

### 3.4. Hệ thống Công thức Vật lý Viễn thông 4 Tầng (`_original_evaluate_network_physics`)

Lõi vật lý nhân quả 4 tầng được sử dụng thống nhất để tính toán trạng thái kế tiếp và phần thưởng trong cả mô phỏng lẫn Fine-Tuning thực tế:

#### Tầng 1: Phổ tần 9 Kênh Non-DFS Đối xứng & Gộp kênh (Channel Bonding)
- Hàm `resolve_valid_5g_channel_and_bw(ch_idx, bw_idx)` xác định tập kênh con 20 MHz bị chiếm dụng $\mathcal{C}_{\text{occ}}$ (1 kênh cho `HE20`, 2 kênh cho `HE40`, 4 kênh cho `HE80`; riêng Kênh 165 chỉ cho phép `HE20`).
- Công suất nhiễu gộp trên toàn bộ các kênh con trong $\mathcal{C}_{\text{occ}}$ được cộng trên thang tuyến tính mW kèm hệ số mở rộng băng thông ($\Delta_{\text{bw}} = 0\,\text{dB}$ cho `HE20`, $+3.0\,\text{dB}$ cho `HE40`, $+6.0\,\text{dB}$ cho `HE80`):
  $$N_{\text{bonded, dBm}} = 10 \log_{10}\!\left(\frac{1}{|\mathcal{C}_{\text{occ}}|}\sum_{c \in \mathcal{C}_{\text{occ}}} 10^{N(c)/10}\right) + \Delta_{\text{bw}}, \qquad N_{\text{max, occ}} = \max_{c \in \mathcal{C}_{\text{occ}}} N(c)$$

#### Tầng 2: Quỹ Đường truyền (Link Budget), Lão hóa Kênh CSI Aging (Beamforming) & Tái sử dụng Không gian OBSS-PD
- **Chế độ Lão hóa Kênh (CSI Aging Regime):** Xảy ra khi mật độ thiết bị và độ di động vượt ngưỡng làm ma trận phản hồi CSI lỗi thời trước khi khung dữ liệu phát đi:
  $$\text{IsCSIAging} = (\text{STA} > 95) \;\lor\; (\text{IsBreak} = 1 \land \text{STA} > 58) \;\lor\; (\text{STA} > 70 \land \text{Retry}_{\text{obs}} > 0.30)$$
  Độ lợi hữu ích của SU-Beamforming ($G_{\text{BF}}$):
  $$G_{\text{BF}} = \begin{cases} -2.5\,\text{dB} & \text{nếu } \text{IsCSIAging} = \text{True} \land a_{\text{bf}} = 1 \text{ (Phạt lỗi pha CSI \& tốn NDP Sounding)} \\ +1.4\,\text{dB} & \text{nếu } \text{IsCSIAging} = \text{True} \land a_{\text{bf}} = 0 \text{ (Thưởng cắt bỏ Sounding Overhead)} \\ +2.8\,\text{dB} & \text{nếu } \text{IsCSIAging} = \text{False} \land a_{\text{bf}} = 1 \text{ (Độ lợi tập trung búp sóng SU-BF)} \\ -1.2\,\text{dB} & \text{nếu } \text{IsCSIAging} = \text{False} \land a_{\text{bf}} = 0 \end{cases}$$
- **Tỷ số Tín hiệu trên Nhiễu và Can nhiễu Hiệu dụng ($\text{SINR}_{\text{eff}}$):**
  $$\text{SINR}_{\text{eff}} = \text{RSSI}_{\text{comp}} + G_{\text{BF}} - N_{\text{eff, dBm}} - M_{\text{fading}} - L_{\text{OBSS\_leak}} - 0.35\,P_{\text{CCA\_deferral}}$$

#### Tầng 3: Điều chế Thích ứng Minstrel-HT (`mcs_ceiling`) & Va chạm CSMA/CA Bianchi
- Mức điều chế an toàn tối đa ($\text{MCS}_{\text{safe}} \in \{0..11\}$) được tra từ bảng ngưỡng $\text{SINR}_{\text{req}}$ chuẩn IEEE 802.11ax với biên dự trữ $6.5\,\text{dB}$.
- Khi kênh có rủi ro phai mờ động, bộ điều khiển Minstrel-HT tự nhiên có xu hướng thử nghiệm vọt lố $\text{MCS}_{\text{natural}} = \min(11,\, \text{MCS}_{\text{safe}} + \Delta_{\text{overshoot}})$. Vũ khí `mcs_ceiling` ($a_{\text{mcs}}$) khóa chặn trên:
  $$\text{MCS}_{\text{op}} = \min\!\big(a_{\text{mcs}},\ \text{MCS}_{\text{natural}}\big)$$
- Tỷ lệ lỗi gói tầng vật lý ($\text{PER}_{\text{phy}}$) được neo vào biên SINR $\Delta_{\text{SINR}} = \text{SINR}_{\text{eff}} - \text{SINR}_{\text{req}}(\max(\text{MCS}_{\text{op}}, \text{MCS}_{\text{safe}}))$ kèm phạt thăm dò quá trần và phạt kéo giãn airtime khi đặt trần quá thấp:
  $$\text{PER}_{\text{phy}} = \text{clip}\!\left(\frac{1}{1 + \exp(0.95(\Delta_{\text{SINR}} - 2.1))} + 0.032\,\Delta_{\text{overreach}}^2 + 0.022\max(0, a_{\text{mcs}} - \text{MCS}_{\text{safe}}) + 0.014\max(0, \text{MCS}_{\text{safe}} - a_{\text{mcs}}),\ 0.002,\ 0.96\right)$$

#### Tầng 4: Thông lượng Hữu ích Goodput (Chuẩn IETF RFC 2647), Hàng đợi M/G/1 AQM & Độ trễ Đuôi Gamma Wilson-Hilferty P99
- **Nguyên lý Bảo toàn Lưu lượng (Flow Conservation Bound) & Goodput chuẩn IETF RFC 2647:**
  $$\text{Goodput}_{\text{raw}} = \min\!\big(\text{OfferedLoad}_{\text{Mbps}},\ \text{ServiceCapacity}_{\text{Mbps}}\big)$$
  $$\text{Goodput}_{\text{Mbps}} = \text{Goodput}_{\text{raw}} \times \max\!\left(0.15,\ (1 - \text{LossRatio})\left(1 - 0.16\,\min\!\left(1.0,\ \frac{\max(0.0,\, \text{Latency}_{\text{P99}} - 15.0)}{85.0}\right)\right)\right)$$
- **Độ trễ Phân vị thứ 99 ($\text{Latency}_{\text{P99}}$) theo Phân phối Gamma Dịch chuyển $X = d_{\min} + \text{Gamma}(k, \theta)$ (Phép biến đổi Wilson-Hilferty):**
  Với độ trễ sàn phần cứng $d_{\min} = 1.50\,\text{ms}$, kỳ vọng độ trễ $\mu_L$ (từ mô hình hàng đợi M/G/1 có kiểm soát AQM `FQ-CoDel + AQL` so với FIFO Bufferbloat) và độ lệch chuẩn $\sigma_{\text{jitter}}$:
  $$k = \max\!\left(0.25,\ \left(\frac{\mu_L - d_{\min}}{\sigma_{\text{jitter}}}\right)^2\right), \qquad \theta = \frac{\mu_L - d_{\min}}{k}$$
  $$\text{Latency}_{\text{P99}} = d_{\min} + k\theta \cdot \max\!\left(0.22,\ 1 - \frac{1}{9k} + \frac{2.32635}{3\sqrt{k}}\right)^3$$

---

### 3.5. Hàm Phần thưởng Đa Mục tiêu & Phạt Quá độ Chuyển mạch Phần cứng (`evaluate_network_physics_with_downtime`)

Phần thưởng tức thời $R_t$ kết hợp 8 thành phần vật lý nhân quả và chi phí chuyển mạch phần cứng:

$$R_t = R_{\text{tput}} + R_{\text{AMC}} + R_{\text{link}} - P_{\text{collision}} - P_{\text{latency}} - P_{\text{loss}} + B_{\text{SLA}} + P_{\text{downtime/flapping}}$$

Trong đó:
- **Điểm thông lượng & Hiệu suất phổ ($R_{\text{tput}}$):**
  $$R_{\text{tput}} = 2.15 \cdot \frac{\text{Goodput}}{\max(\text{OfferedLoad}, 1.0)} + 0.72 \cdot \frac{\text{Goodput}}{100.0} + \min\!\left(0.95,\ 0.55 \cdot \frac{\text{ServiceCapacity}}{\max(\text{OfferedLoad}, 20.0)}\right)$$
- **Thưởng ổn định điều chế AMC ($R_{\text{AMC}}$):**
  $$R_{\text{AMC}} = 0.92\,\exp\!\big(-0.80\,(a_{\text{mcs}} - \text{MCS}_{\text{safe}})^2\big)$$
- **Thưởng đồng bộ Liên tầng 6 Vũ khí Phụ trợ ($R_{\text{link}}$):** Phạt sai lệch công suất phát, rò rỉ OBSS-PD, sai lệch băng thông tối ưu $|a_{\text{bw, actual}} - a_{\text{bw, opt}}|$, và thưởng $+0.42$ cho lựa chọn đúng chu kỳ Beacon theo `is_break_time` cũng như bật/tắt đúng Beamforming theo chế độ `CSI Aging`.
- **Phạt Va chạm, Độ trễ P99 & Mất gói ($P_{\text{collision}}, P_{\text{latency}}, P_{\text{loss}}$) + Thưởng đạt chuẩn SLA ($B_{\text{SLA}}$):**
  $$P_{\text{collision}} = 3.9\,p_c^2 + 1.8\,\text{PER}_{\text{phy}}, \qquad P_{\text{latency}} = 0.038\,\min(\text{Latency}_{\text{P99}}, 60) + 1.20\,\tanh\!\left(\frac{\max(0, \text{Latency}_{\text{P99}} - 15.0)}{16.0}\right)$$
  $$P_{\text{loss}} = 3.2\,\text{LossRatio} + 0.60\,\mathbb{I}(\text{LossPct} \ge 1.0\%), \qquad B_{\text{SLA}} = \begin{cases} +0.60 & \text{nếu } \text{Latency}_{\text{P99}} \le 15.0\,\text{ms} \land \text{LossPct} < 1.0\% \\ -0.40 & \text{ngược lại} \end{cases}$$
- **Phạt Chuyển mạch Phần cứng (`wifi reload` Downtime & Action Flapping):**
  Khi thay đổi kênh ($a_{\text{ch}} \ne a_{\text{ch, prev}}$) hoặc băng thông ($a_{\text{bw}} \ne a_{\text{bw, prev}}$), lệnh `wifi reload` trên phần cứng gây ngắt quãng truyền dẫn ngắn. Nếu độ lợi vật lý thuần túy $\Delta R_{\text{phys}} \le 0.35$ (đổi kênh/băng thông vô ích khi kênh đang sạch), hệ thống áp phạt $P_{\text{flapping}} = -0.85$ (đổi kênh) và $-0.55$ (đổi băng thông), đồng thời mô phỏng chính xác mức sụt giảm Goodput tạm thời và độ trễ quá độ.

<<<<<<< HEAD
### 3.6. Các Tối ưu Kỹ thuật Đột phá trong Huấn luyện PPO (`notebooks/training_digital_twin.ipynb`)
1. **Loại bỏ Biến Ẩn Rò rỉ trong Mục tiêu Vũ khí:** Toàn bộ các ngưỡng mục tiêu của `Bandwidth`, `Tx Power`, `MCS Ceiling`, `OBSS-PD` được định nghĩa hoàn toàn dựa trên vector quan sát được $\mathcal{S}_t$, giúp hàm chính sách $\pi_\theta(a|s)$ đạt tính nhất quán Bayes 100%.
2. **Cố định Kịch bản Đánh giá Common Random Numbers (CRN) trong `EvalCallback`:** Khi `EvalCallback` bắt đầu mỗi kỳ chấm điểm mới ngay sau auto-reset (`current_step == 0`), bộ sinh số ngẫu nhiên `self.rng` của môi trường đánh giá tự động quay về `self.base_seed`. Nhờ đó, cả 10 kỳ đánh giá dọc theo `360,000` bước đều thi đấu trên **cùng bộ 10 episodes chuẩn**, ngăn chặn triệt để hiện tượng một checkpoint non ở đầu quá trình train vô tình gặp chuỗi episode dễ rồi chiếm giữ `best_model.zip`.
3. **Bộ Siêu tham số PPO Hội tụ Nhanh:** Huấn luyện **`360,000` bước/seed** trên 5 Seeds độc lập (`[11, 22, 33, 44, 55]`), `n_steps = 1024` (`4` luồng = `4,096` bước/rollout), `batch_size = 256`, `n_epochs = 8`, hệ số chiết khấu tầm ngắn-trung `gamma = 0.55`, `gae_lambda = 0.80`, `ent_coef = 0.001` và lịch giảm tốc độ học `piecewise_lr_schedule(4.0e-4 -> 1.5e-5)`.
=======
Ở hệ thống tĩnh ($N$), để chống nghẽn, người quản trị thường lắp dày đặc các AP đắt tiền một cách dư thừa, làm $\text{CapEx}$ và $\text{OpEx}_{\text{Setup}}$ tăng phi mã, nhưng lại làm trầm trọng thêm nhiễu đồng kênh, đẩy $\text{Latency}$ lên cao và hạ thấp $\text{Reliability}$. Ngược lại, Hệ thống $M$ phân hạng AP tối ưu theo mật độ thực, dẹp bỏ Bufferbloat bằng AQL/FQ-CoDel và điều phối phổ bằng AI, dẫn đến:

$$
\text{Index}_{VN}(M) \gg \text{Index}_{VN}(N)
$$

```text
   Tiện ích U(X)
        ^
        |          Hệ thống M (Cognitive AI + AQL/iTXQ + Dynamic Pruning)
   +U_M |..........===============================> Giữ vững Latency_P99 <= 15 ms
        |         /
        |        /
      0 +-------/------------------------------------> Mật độ thiết bị / Tải mạng
        |      /
        |     /     Hệ thống N (Hạ tầng tĩnh truyền thống)
   -U_N |..../......-----------------------------\  Độ trễ đuôi bùng nổ (Bufferbloat)
        |   /                                     \ (Latency_P99 >> 15 ms)
        v  /                                       v Sụp đổ tiện ích phi lồi
```

Khi mật độ thiết bị tăng đột biến, hàng đợi FIFO của hệ thống tĩnh $`N`$ bị phình khiến $`\mathrm{Latency}_{\mathrm{P99}} \gg 15\,\mathrm{ms}`$, kéo $`U(N)`$ rơi sâu xuống miền âm; trong khi hệ thống $`M`$ phối hợp AQL/iTXQ và điều phối đa chiều PPO giữ vững $`\mathrm{Latency}_{\mathrm{P99}} \le 15\,\mathrm{ms}`$, đạt $`U(M) \gg U(N)`$.

---

## 2. BÀI TOÁN 1: QUY HOẠCH CẤU TRÚC KHÔNG GIAN VẬT LÝ & KHỞI TẠO HẠ TẦNG TỰ ĐỘNG (ZERO-TOUCH PROVISIONING)

### 2.1. Mô phỏng Trường Sóng FDTD / Ray-Tracing & Fast Performance Profiling

Trong [notebooks/01_topology_raytracing.ipynb](notebooks/01_topology_raytracing.ipynb) và [notebooks/meep_wifi_sim.ipynb](notebooks/meep_wifi_sim.ipynb):

1. **Xử lý mặt bằng & ánh xạ vật liệu (`OpenCV` $`\to`$ `MEEP`):** Đọc ảnh mặt bằng/quét LiDAR, phân loại tường bê tông, vách kính, cửa gỗ để gán hằng số điện môi ($`\varepsilon_r`$) và độ dẫn điện ($`\sigma`$) vào lưới mô phỏng trường điện từ FDTD kết hợp truy vết tia 3D (Ray-Tracing).
2. **Fast Performance Profiling (Field Memoization):** Tiền tính toán và lưu đệm bản đồ cường độ điện trường $`\lvert E_z \rvert^2`$ theo từng vị trí AP ứng viên, giúp vòng tối ưu tổ hợp AP đánh giá tức thì vùng phủ sóng (Coverage Ratio) và điểm nghẽn đồng kênh trên đồ thị xung đột vô tuyến $`G = (V, E)`$, loại bỏ việc lắp dư thừa AP nhằm tiết kiệm chi phí phần cứng (`CapEx`).
3. **Phân vùng Chức năng (`zone_type`) trong [configs/network_config.yaml](configs/network_config.yaml):**
   - **`classroom` (Phòng học):** Bật mạng Học sinh 5 GHz (`default_radio1`) và 2.4 GHz (`default_radio0`), bật mạng mở định danh `School_Onboarding` (`onboarding_2g`), mặc định **tắt VAP Giáo viên (`teacher_5g`, `disabled='1'`)** để không lãng phí Beacon Airtime khi chưa có giáo viên.
   - **`privileged_office` (Văn phòng Giáo viên):** Luôn bật `School_Teacher` (`Always-On`), tắt mạng Học sinh, và tự động kẹp công suất phát 5 GHz xuống `12 dBm` để hạn chế rò sóng (RF bleeding) sang hành lang và lớp học kế bên.

### 2.2. Tự động Quét Topo Đa luồng, Captive Portal Cô lập & Chuyển vùng IEEE 802.11r

- **Quét Topo (`scripts/auto_discover_aps.py`):** Phóng `50` luồng song song dò cổng SSH trên dải mạng LAN, phân tích output `iw dev` ưu tiên giao diện chính (`phy1-ap0`, `phy0-ap0`) để không bị nhầm BSSID của VAP phụ (`School_Onboarding`), đồng thời tự động gán `he_bss_color` độc lập theo IP quản trị từng AP.
- **Mạng Onboarding Cô lập (`scripts/setup_network.py`):** Thiết lập cầu nối riêng `br-onboard` (`onboard_net`, IP `192.168.199.1/24`, DHCP tầm ngắn `5m`), chạy tiến trình `dnsmasq` riêng ở cổng `5353` (`--address=/#/192.168.199.1`), dùng Firewall zone `onboard` + DNAT chuyển hướng cổng `53 -> 5353` và `80 -> EDGE_SERVER_IP:80` **cô lập hoàn toàn** khỏi lưu lượng mạng Học sinh trên `br-lan`.
- **Cổng Captive Portal & Handover (`src/onboarding/app.py`):** Hỗ trợ probe tự động của **Android** (`/generate_204`), **iOS/macOS** (`/hotspot-detect.html`), **Windows** (`/connecttest.txt`, `/ncsi.txt`) và **Firefox** (`/canonical.html`); xác thực tài khoản qua [configs/teacher_db.json](configs/teacher_db.json), tra cứu MAC thật từ bảng DHCP/ARP + `iw station dump`, lưu vào `data/processed/mac_vip_list.json`, bật VAP `School_Teacher` và ngắt kết nối khỏi mạng mở qua `ubus call hostapd.<dev> del_client` (fallback `iw dev station del`).
- **Chuyển vùng nhanh IEEE 802.11r:** Đồng bộ `mobility_domain='abcd'` và `ft_psk_generate_local='1'` trên toàn bộ AP giúp duy trì kết nối liên phòng học mượt mà.

---

## 3. BÀI TOÁN 2: MÔ HÌNH HÓA CONTINUOUS-MARKOV POMDP, LÕI VẬT LÝ 4 TẦNG & KIẾN TRÚC PPO (v3)

Toàn bộ [src/envs/digital_twin_env.py](src/envs/digital_twin_env.py), [src/envs/real_router_env.py](src/envs/real_router_env.py), [src/rl_agent/deploy_hil_agent.py](src/rl_agent/deploy_hil_agent.py) và [notebooks/training_digital_twin.ipynb](notebooks/training_digital_twin.ipynb) được đồng bộ **1-1** về không gian trạng thái, không gian hành động, bộ trích xuất đặc trưng và chuẩn vật lý v3.

### 3.1. Không gian Trạng thái Cảm biến Kép 8 Chiều (8D State) & Cửa sổ `VecFrameStack(4)` (32D)

Tại mỗi bước thời gian $`t`$ ($`\Delta t = 10\,\mathrm{s}`$ trong Digital Twin và chu kỳ `10 s` khi triển khai HIL), vector quan sát $`\mathcal{S}_t \in \mathbb{R}^8`$ gồm **6 chỉ số tầng MAC/Ngữ cảnh** và **2 chỉ số tầng Vật lý (PHY Sensing)**:

$$
\mathcal{S}_t = \Big[\,\text{avg-rssi},\ \text{noise-floor},\ \text{sta-count},\ \text{retry-rate},\ p_c,\ \text{airtime-util},\ \text{ofdma-ratio},\ \text{is-break-time}\,\Big]^\top \in \mathbb{R}^8
$$

| Chiều | Tên trong Code | Miền giá trị | Nguồn đo OpenWrt (`--mode openwrt`) | Nguồn đo USB Sniffer (`--mode usb_sniffer`) | Bản chất Khoa học (`measurement_provenance`) |
|:---:|---|:---:|---|---|---|
| `obs[0]` | `avg_rssi` | `[-90.0, -30.0]` dBm | `iw dev <if> station dump` (`^\s*signal:`) | Radiotap `dBm_AntSignal` | Đo trực tiếp tầng PHY `nl80211`/Radiotap |
| `obs[1]` | `noise_floor` | `[-105.0, -50.0]` dBm | `iw dev <if> survey dump [in use]` | Radiotap `dBm_AntNoise` | Đo trực tiếp tầng PHY; trong Twin v3 mô hình hóa qua `measure_mt76_survey_noise` |
| `obs[2]` | `sta_count` | `[0.0, 300.0]` | Đếm thực số trạm `Station` trên AP | Đếm MAC duy nhất đang truyền | Đo trực tiếp tầng MAC |
| `obs[3]` | `retry_rate` | `[0.0, 1.0]` | $`\Delta\mathrm{retries} / (\Delta\mathrm{tx} + \Delta\mathrm{retries})`$ | Cờ `Retry` bit `0x08` trong `FCfield` | Đo trực tiếp bộ đếm khung MAC |
| `obs[4]` | `p_c` | `[0.0, 1.0]` | Kết hợp `tx_failed` và độ bận CCA | Kết hợp retry nội bộ + rớt `tshark` | Đại lượng ước lượng thực nghiệm tầng MAC |
| `obs[5]` | `airtime_util` | `[0.0, 1.0]` | Tỷ số `busy / active` của `survey dump` & PPS | Mật độ khung chiếm dụng kênh | Đo/ước lượng độ bận kênh CCA |
| `obs[6]` | `ofdma_ratio` | `[0.0, 1.0]` | Ước lượng từ tỷ lệ `HE-MCS/RU` & suy giảm MAC | Giải mã trực tiếp Preamble `HE_MU` bit `24` & `RL-SIG` bit `27` | Ước lượng trên AP; đo trực tiếp Preamble `4 µs` ở chế độ USB Sniffer |
| `obs[7]` | `is_break_time` | `{0.0, 1.0}` | Lịch học (`minute` trong `[45, 59]`) | Lịch học (`minute` trong `[45, 59]`) | Cờ ngữ cảnh phát hiện bão di chuyển giờ giải lao |

Để khắc phục tính quan sát một phần (POMDP) và nắm bắt động học ngắn hạn, `VecFrameStack(n_stack=4)` xếp chồng 4 khung gần nhất thành tensor **32 chiều**:

$$
X_t = \Big[\,\mathcal{S}_{t-3}^\top,\ \mathcal{S}_{t-2}^\top,\ \mathcal{S}_{t-1}^\top,\ \mathcal{S}_t^\top\,\Big]^\top \in \mathbb{R}^{32}
$$

### 3.2. Không gian Hành động 7 Vũ khí RRM (`MultiDiscrete` 7D)

Tác tử PPO điều khiển đồng thời 7 chiều hành động rời rạc trong không gian $`\mathcal{A}_t \in \mathrm{MultiDiscrete}([9, 3, 7, 12, 2, 5, 2])`$ gồm $`9 \times 3 \times 7 \times 12 \times 2 \times 5 \times 2 = 45{,}360`$ cấu hình, tách bạch giữa nhóm tái nạp giao diện (`RELOAD_DIMS`) và nhóm áp nóng trực tiếp qua `nl80211` (`HOT_DIMS`, 0 downtime):

| Chiều | Vũ khí RRM | Số nấc | Miền giá trị Vật lý | Nhóm Thực thi | Lệnh Thực thi trên OpenWrt (`mt76` / `nl80211`) |
|:---:|---|:---:|---|---|---|
| `act[0]` | **Channel** | `9` | 5GHz Non-DFS: `[36, 40, 44, 48, 149, 153, 157, 161, 165]` *(2.4GHz: `[1, 6, 11]`)* | `RELOAD_DIMS` | `uci set wireless.radio1.channel='<CH>'` |
| `act[1]` | **Bandwidth** | `3` | `["HE20", "HE40", "HE80"]` *(CH 165 tự khóa `HE20`)* | `RELOAD_DIMS` | `uci set wireless.radio1.htmode='<BW>'` |
| `act[2]` | **Tx Power** | `7` | `[14, 15, 16, 17, 18, 19, 20]` dBm ($`P_{\mathrm{tx}} = 14 + a_{\mathrm{tx}}`$) | **`HOT_DIMS`** | `iw phy phy1 set txpower fixed <mBm>` & `iw dev phy1-ap0 set txpower fixed <mBm>` |
| `act[3]` | **MCS Ceiling** | `12` | `HE-MCS 0 .. 11` | **`HOT_DIMS`** | `iw dev phy1-ap0 set bitrates he-mcs-5 1:0-<MCS> 2:0-<MCS>` *(11 = gỡ trần)* |
| `act[4]` | **Beacon Interval** | `2` | `[80, 300]` ms | `RELOAD_DIMS` | `uci set wireless.radio1.beacon_int='<80|300>'` |
| `act[5]` | **OBSS-PD Reuse** | `5` | Offset `[0, 5, 10, 15, 20]` dB $`\leftrightarrow`$ `[-82 .. -62]` dBm | `RELOAD_DIMS` | `he_spr_sr_control='4'` + `he_spr_non_srg_obss_pd_max_offset='<off>'` |
| `act[6]` | **Beamforming** | `2` | `[0 (OFF), 1 (ON)]` | `RELOAD_DIMS` | Set đồng bộ `he_su_beamformer`, `he_mu_beamformer`, `su_beamformer`, `mu_beamformer` |

### 3.3. Động học Môi trường Semi-Markov Regime Switching & Quá trình Ornstein–Uhlenbeck

Bản sao số v3 loại bỏ hoàn toàn kịch bản tĩnh lặp chu kỳ hay thiên vị kênh `CH36`:

- **Chuyển pha Semi-Markov 5 chế độ (thời lượng ngẫu nhiên 15–55 bước):** (0) Bình yên nền nhiệt sạch; (1) Nhiễu cục bộ băng hẹp cô lập chặt trong từng băng vật lý `UNII-1` (`CH36–48`) hoặc `UNII-3` (`CH149–165`) — **tuyệt đối không nhảy biên 505 MHz giữa CH48 và CH149**; (2) Sập cụm băng rộng đối xứng cả 3 khối (`UNII-1 80MHz`, `UNII-3 CH149–161` và khối trên `CH157–161–165`); (3) Bão Roaming (`is_break_time=1`, mật độ lên tới `195 STA`); (4) Nghẽn MAC do tỷ lệ thiết bị Legacy cao.
- **Tiến hóa liên tục Ornstein–Uhlenbeck đồng nhất quy luật trên 9 kênh** theo bước rời rạc $`\Delta t = 10.0\,\mathrm{s}`$:
  - Phổ nhiễu 9 kênh: $`\theta_{\mathrm{RF}} = 0.105\,\mathrm{s}^{-1} \implies e^{-\theta_{\mathrm{RF}}\Delta t} \approx 0.3499`$, $`\sigma_{\mathrm{stat,RF}} = 1.25\,\mathrm{dB}`$.
  - Cường độ thu RSSI: $`\theta_{\mathrm{RSSI}} = 0.0223\,\mathrm{s}^{-1} \implies e^{-\theta_{\mathrm{RSSI}}\Delta t} \approx 0.8001`$, $`\sigma_{\mathrm{stat,RSSI}} = 1.35\,\mathrm{dB}`$.
  - Mật độ thiết bị STA: $`\theta_{\mathrm{STA}} = 0.0198\,\mathrm{s}^{-1} \implies e^{-\theta_{\mathrm{STA}}\Delta t} \approx 0.8204`$, $`\sigma_{\mathrm{stat,STA}} = 3.10\,\mathrm{STA}`$.

### 3.4. Kiến trúc Mạng Trích xuất Đặc trưng `NormalizedWifiFeaturesExtractor` (Gaussian RBF + Động học 4 Khung)

Để triệt tiêu đồng thời hiện tượng **làm nhòe khung quá khứ (frame smearing)** và **thiên lệch phổ (spectral bias)** khi MLP phẳng phân giải 12 nấc `HE-MCS` hay 7 nấc `Tx Power`, [src/envs/digital_twin_env.py](src/envs/digital_twin_env.py) thiết kế bộ trích xuất đặc trưng hai nhánh:

1. **Chuẩn hóa Min-Max khung hiện tại $`\mathcal{S}_t`$ về $`[-1.0, 1.0]`$:**

$$
\tilde{\mathcal{S}}_t = \mathrm{clip}\left(2.0 \cdot \frac{\mathcal{S}_t - S_{\mathrm{low}}}{S_{\mathrm{high}} - S_{\mathrm{low}} + 10^{-6}} - 1.0,\ -1.0,\ 1.0\right) \in \mathbb{R}^8
$$

2. **Mở rộng Cơ sở Xuyên tâm Gaussian RBF** (8 tâm đều $`\mu_k \in \mathrm{linspace}(-1, 1, 8)`$ theo Sutton & Barto Ch. 9.5) tạo vector 72 chiều cho nhánh hiện tại (`cur_skip` + 3-layer `SiLU` MLP):

```math
\phi_{i,k}\big(\tilde{\mathcal{S}}_{t,i}\big) = \exp\Big(-10.0\,\big(\tilde{\mathcal{S}}_{t,i} - \mu_k\big)^2\Big) \in \mathbb{R}^{8 \times 8}, \qquad z_t = \Big[\,\tilde{\mathcal{S}}_t \;\Big\|\; \mathrm{vec}\big(\Phi(\tilde{\mathcal{S}}_t)\big)\,\Big] \in \mathbb{R}^{72}
```

3. **Nhánh Động học Đa khung 32D (`temporal_net`) khai thác trọn vẹn cả 4 khung $`(\tilde{\mathcal{S}}_{t-3}, \tilde{\mathcal{S}}_{t-2}, \tilde{\mathcal{S}}_{t-1}, \tilde{\mathcal{S}}_t)`$:** tính đồng thời vận tốc tức thời ($`v_t = \tilde{\mathcal{S}}_t - \tilde{\mathcal{S}}_{t-1}`$), gia tốc biến thiên ($`a_t = \tilde{\mathcal{S}}_t - 2\tilde{\mathcal{S}}_{t-1} + \tilde{\mathcal{S}}_{t-2}`$), độ trôi toàn cửa sổ ($`d_t = \tilde{\mathcal{S}}_t - \tilde{\mathcal{S}}_{t-3}`$) và trung bình nền 4 bước ($`\bar{\mathcal{S}}_t`$):

```math
h_t = W_{\mathrm{skip}}\,z_t + \mathrm{MLP}_{\mathrm{cur}}(z_t) + 0.25 \cdot \mathrm{MLP}_{\mathrm{temp}}\big(\big[v_t \,\|\, a_t \,\|\, d_t \,\|\, \bar{\mathcal{S}}_t\big]\big) \in \mathbb{R}^{64}
```

Vector đặc trưng $`h_t \in \mathbb{R}^{64}`$ sau đó đi vào hai mạng Actor-Critic tách rời `pi = [256, 256]` và `vf = [256, 256]` (hàm kích hoạt `SiLU`).

### 3.5. Lõi Vật lý Nhân quả 4 Tầng (`_original_evaluate_network_physics`)

#### Tầng 1: Phổ tần 9 Kênh Non-DFS, Gộp kênh mW Tuyến tính & Bất đối xứng CCA

Khi gộp băng thông thành `HE20 / HE40 / HE80` trên tập kênh con bị chiếm dụng $`\mathcal{C}_{\mathrm{occ}}`$, tổng công suất nhiễu được cộng trên thang tuyến tính mili-watt (`_dbm_sum`), đảm bảo chuẩn $`+3\,\mathrm{dB}`$ / $`+6\,\mathrm{dB}`$ theo vật lý nhiệt, kết hợp đánh giá bất đối xứng nhiễu kênh chính (`Primary CCA Stall`) và kênh phụ (`Secondary PIFS Block`):

$$
N_{\mathrm{eff, dBm}} = 10 \log_{10}\left(\sum_{c \in \mathcal{C}_{\mathrm{occ}}} 10^{N(c)/10}\right), \qquad N_{\mathrm{max, occ}} = \max_{c \in \mathcal{C}_{\mathrm{occ}}} N(c)
$$

#### Tầng 2: Quỹ Đường truyền, Bão hòa LNA, Lão hóa CSI Clarke–Jakes (`J_0`) & OBSS-PD

- **Bù suy hao Friis & LNA Overdrive cự ly gần:** Trừ suy hao tần số (`0.00..1.02 dB` theo $`20\log_{10}(f/5180)`$) và phạt méo phi tuyến khuếch đại nhiễu thấp khi ngưỡng thu cự ly gần vượt $`-43.5\,\mathrm{dBm}`$ (được hiệu chuẩn từ dữ liệu testbed OpenWrt thực tế).
- **Lão hóa kênh CSI liên tục Clarke–Jakes (`_compute_jakes_bf_physics`):** Tính tần số Doppler $`f_d = v / \lambda`$, độ trễ phản hồi $`\tau_{\mathrm{CSI}}`$ và hàm Bessel loại 1 bậc 0 $`J_0(x_{\mathrm{dop}})`$ (`_bessel_j0`, Abramowitz & Stegun sai số $`< 10^{-6}`$):

$$
\rho_{\mathrm{CSI}} = J_0\big(\min(2\pi f_d \tau_{\mathrm{CSI}},\ 3.8317)\big), \qquad G_{\mathrm{BF, on}} = 3.1\,\rho_{\mathrm{CSI}} - 1.6\max(0,\ 0.40 - \rho_{\mathrm{CSI}})
$$

Khi bật Beamforming ($`a_{\mathrm{bf}} = 1`$), hệ thống thu độ lợi $`G_{\mathrm{BF, on}}`$ nhưng chịu chi phí khung thăm dò *NDP Sounding* ($`\mathrm{OH}_{\mathrm{NDP}} \le 0.092`$). Chế độ lão hóa kênh xảy ra khi $`(G_{\mathrm{BF, on}} - 26.0\,\mathrm{OH}_{\mathrm{NDP}}) < 0`$; lúc này tắt Beamforming ($`a_{\mathrm{bf}} = 0`$) giúp triệt tiêu hoàn toàn chi phí Sounding (`gain = 0 dB, overhead = 0`).
- **Tỷ số Tín hiệu trên Nhiễu và Can nhiễu Hiệu dụng ($`\mathrm{SINR}_{\mathrm{eff}}`$):** Tổng hợp độ lợi Beamforming, biên phai mờ $`M_{\mathrm{fading}}`$ và suy giảm rò nhiễu từ AP Legacy không hỗ trợ BSS Color khi nâng ngưỡng `OBSS-PD`:

$$
\mathrm{SINR}_{\mathrm{eff}} = \mathrm{RSSI}_{\mathrm{edge}} + G_{\mathrm{BF}} - N_{\mathrm{eff, dBm}} - M_{\mathrm{fading}} - \Delta_{\mathrm{LNA}} - L_{\mathrm{leak}}
$$

#### Tầng 3: Điều chế Thích ứng Khép kín (`mcs_ceiling`) & Va chạm CSMA/CA

- Trong Digital Twin, hàm `_evaluate_minstrel_ht_amc` xây dựng **mô hình xấp xỉ khép kín lấy cảm hứng từ Linux Minstrel-HT** gồm bảng thông lượng kỳ vọng EWMA (xác suất thành công kẹp trong `[0.10, 0.90]`), 85% khung chạy chuỗi 4-tầng Multi-Rate Retry `[r0, r1, r_prob, 0]` và 15% khung thăm dò hướng lên `(r0 + 1 .. mcs_ceiling)` *(lưu ý kỹ thuật: trên phần cứng thật MT7981, rate adaptation chạy trong firmware `mt76` và chịu ràng buộc trần trực tiếp bởi lệnh `iw dev ... set bitrates he-mcs-5`)*.
- Xác suất lỗi vật lý $`\mathrm{PER}_{\mathrm{phy}}`$ gắn theo đường cong Sigmoid trên biên SINR:

$$
\mathrm{PER}_{\mathrm{inst}}(m) = \frac{1}{1 + \exp\big(0.95\,(\mathrm{SINR}_{\mathrm{eff}} - \mathrm{SINR}_{\mathrm{req}}(m) - 1.8)\big)}
$$

- Xác suất va chạm $`p_c \in [0.02, 0.96]`$ sử dụng **mô hình xấp xỉ bán giải tích dạng đóng lấy cảm hứng từ chuỗi Markov DCF (Bianchi, 2000)**, tổng hợp áp lực tranh chấp kênh phụ thuộc mật độ STA, băng thông gộp, hiệu quả ghép khung OFDMA, xác suất lỗi vật lý, trì hoãn CCA và va chạm nút ẩn từ OBSS-PD.

#### Tầng 4: Tải Ngoại sinh Bất biến, Đồng cư Legacy Heusse, Hàng đợi M/G/1 + Lindley & Gamma P99

- **Tải yêu cầu ngoại sinh bất biến (`offered_load_mbps`):** Chỉ phụ thuộc các biến ngoại sinh (`avg_rssi`, `sta_count`, tỷ lệ thiết bị Legacy $`\alpha_{\mathrm{leg}}`$ và `demand_scale`), đảm bảo công bằng tuyệt đối khi đánh giá mọi cấu hình hành động.
- **Suy hao đồng cư Legacy (Heusse et al.):** Tính trung bình điều hòa tốc độ giữa nhánh Wi-Fi 6 tốc độ cao và nhánh thiết bị chuẩn cũ tốc độ thấp kèm chi phí bảo vệ RTS/CTS/CTS-to-self.
- **Hàng đợi Pollaczek–Khinchine `M/G/1` & Phương trình Lindley đa bước:** Độ trễ chờ hàng đợi $`W_{\mathrm{PK}}`$ tính qua hệ số biến thiên thời gian phục vụ $`C_s^2`$, kết hợp tồn dư hàng đợi xuyên bước `queue_backlog_mb` ($`b_{\max} = 0.65\,\mathrm{Mb}`$ khi bật AQM so với $`18.0\,\mathrm{Mb}`$ ở hàng đợi FIFO tail-drop dễ nghẽn Bufferbloat):

$$
W_{\mathrm{PK}} = \frac{\rho_{\mathrm{eff}} \, E[S] \, (1 + C_s^2)}{2\max(0.015,\ 1 - \rho_{\mathrm{eff}})}, \qquad b_{t+1} = \mathrm{clip}\Big(b_t + \big(\lambda_t(1 - p_{\mathrm{drop}}) - \mu_t\big)\cdot 0.22,\ 0,\ b_{\max}\Big)
$$

- **Độ trễ Phân vị thứ 99 (Biến đổi Wilson–Hilferty cho phân phối Gamma dịch chuyển $`d_{\min} = 1.50\,\mathrm{ms}`$):**

$$
k = \max\left(0.25,\ \left(\frac{\mu_L - d_{\min}}{\sigma_{\mathrm{jitter}}}\right)^2\right), \qquad \mathrm{Latency}_{\mathrm{P99}} = d_{\min} + (\mu_L - d_{\min})\left[\max\left(0.15,\ 1 - \frac{1}{9k} + \frac{2.32635}{3\sqrt{k}}\right)\right]^3
$$

- **Goodput chuẩn IETF RFC 2647:** Kết hợp giới hạn bảo toàn lưu lượng $`\min(\mathrm{OfferedLoad}, \mathrm{ServiceCapacity})`$ và suy giảm chất lượng TCP theo tỷ lệ mất gói cũng như vượt ngưỡng trễ P99.

### 3.6. Hàm Phần thưởng 100% Pure Outcome KPI (`_compute_kpi_reward`) & Chi phí Downtime Nhất quán

Phiên bản v3 **loại bỏ hoàn toàn** các số hạng *target-action shaping* (như thưởng ép theo `opt_tx`, `opt_bw`, `opt_obss`, `safe_mcs` của bản cũ). Hàm mục tiêu `_compute_kpi_reward` đánh giá **100% dựa trên kết quả vận hành thực tế (KPI)**:

```math
\begin{aligned}
R_t =\;& 2.60\,G_{\mathrm{fulfill}} + 0.65\,\frac{\mathrm{Goodput}}{100} + 0.52\ln\left(1 + \frac{\mathrm{ServiceCapacity}}{\max(\mathrm{OfferedLoad}, 25)}\right) \\
& - P_{\mathrm{coll}} - P_{\mathrm{lat}} - P_{\mathrm{loss}} - P_{\mathrm{tx}} + B_{\mathrm{SLA}} + P_{\mathrm{bond}} - P_{\mathrm{slew}}
\end{aligned}
```

Trong đó các thành phần KPI được định nghĩa đồng bộ theo đúng mã nguồn:

```math
\begin{aligned}
G_{\mathrm{fulfill}} &= \frac{\mathrm{Goodput}}{\max(\mathrm{OfferedLoad},\, 1.0)}, &
P_{\mathrm{coll}} &= 3.40\,p_c^2 + 2.10\,\mathrm{PER}_{\mathrm{phy}} \\
P_{\mathrm{lat}} &= 0.042\min(\mathrm{Latency}_{\mathrm{P99}}, 60) + 1.25\tanh\left(\frac{\max(0, \mathrm{Latency}_{\mathrm{P99}} - 15)}{15}\right), &
P_{\mathrm{loss}} &= 3.20\,\mathrm{LossRatio} + 0.60\,\mathbb{I}(\mathrm{LossPct} \ge 1.0\%) \\
P_{\mathrm{tx}} &= 0.032\,(P_{\mathrm{tx, dBm}} - 14.0), &
B_{\mathrm{SLA}} &= \begin{cases} +0.60, & \mathrm{Latency}_{\mathrm{P99}} \le 15.0\,\mathrm{ms} \land \mathrm{LossPct} < 1.0\% \\ -0.40, & \text{ngược lại} \end{cases}
\end{aligned}
```

- **Phạt ghép kênh sai & giật công suất:** $`P_{\mathrm{bond}} = -0.80`$ khi ép `HE40/HE80` lên `CH165`; $`P_{\mathrm{slew}} = 0.08\max(0, \lvert a_{\mathrm{tx}} - a_{\mathrm{tx,prev}}\rvert - 2)`$ khi thay đổi công suất phát quá $`2\,\mathrm{dB}`$ mỗi bước.
- **Nhất quán Downtime (`evaluate_network_physics_with_downtime`):** Nhóm `HOT_DIMS` (`tx_power`, `mcs_ceiling`) có chi phí ngắt bằng `0`. Khi chuyển mạch thuộc nhóm `RELOAD_DIMS`, hệ thống trừ phần trăm suy hao Goodput, cộng trễ quá độ vào KPI rồi **gọi lại chính `_compute_kpi_reward` trên KPI hậu suy hao**.

### 3.7. Các Tối ưu Huấn luyện & Kiểm định Khoa học (`notebooks/training_digital_twin.ipynb`)

1. **Cố định Kịch bản Common Random Numbers (CRN) trong `EvalCallback`:** Đồng bộ seed ngẫu nhiên tại mỗi lần `auto-reset`, bảo đảm mọi kỳ đánh giá dọc quá trình train thi đấu trên **cùng bộ 10 episodes chuẩn** — loại bỏ may rủi khi tuyển chọn `best_model.zip`.
2. **Nghiệm chuẩn Vector hóa Toàn cục (`compute_optimal_targets`):** Tính toán tensor NumPy chính xác tuyệt đối trên toàn bộ `21,000` cấu hình không bị trội (tương đương 100% vét cạn `45,360` cấu hình), đạt độ lệch tối ưu `0.00`.
3. **Thí nghiệm Tách Biến Giai thừa `2×2` (`PPO vs Guardrail`) & Khảo sát Độ nhạy $`\gamma`$:** Tách rạch ròi đóng góp thuần của thông tin PHY trong mạng nơ-ron PPO với đóng góp của lớp lá chắn `StatefulChannelGuardWrapper`, đồng thời khảo sát tham số chiết khấu $`\gamma \in \{0.00, 0.55, 0.75, 0.90, 0.99\}`$ để chốt mức $`\gamma = 0.55`$ tối ưu cho bài toán điều phối vô tuyến ngắn-trung hạn.
4. **Bộ phát hiện Trượt Phân phối Page-Hinkley / CUSUM + Schmitt-Trigger Deadband:** Tích hợp trong chuỗi kiểm định khép kín nhằm phát hiện trôi nhiễu/tải tích lũy nhỏ nhưng bền bỉ, tránh giữ cố định các hành động nhị/tam phân khi môi trường chuyển chế độ.

---

## 4. CÁC ĐIỂM NHẤN CÔNG NGHỆ PHẦN CỨNG THỰC TẾ TÍCH HỢP TRONG MÃ NGUỒN

1. **Kiến trúc Neuro-Symbolic Shielded RL (`StatefulChannelGuardWrapper` + `HardwareAwareWrapper` + `HILCoordinator`):**
   - `StatefulChannelGuardWrapper` cách ly theo cụm bonding `40/80 MHz` (`ch_idx ^ 1` hoặc toàn khối 4 kênh UNII-1/UNII-3 khi nhiễu nặng), dùng vòng xoay `_ESCAPE_ROTATION` phủ đều 9/9 kênh Non-DFS và giữ ổn định kênh khi sạch (`noise_floor <= -84.0 dBm`), chống nhảy kênh Ping-Pong.
   - `HardwareAwareWrapper` gọt an toàn tập vũ khí theo phần cứng (`WIFI_6`: 7/7; `WIFI_5_AC`: 6/7; `WIFI_4_LEGACY`: 5/7).
   - `HILCoordinator` trong [src/rl_agent/deploy_hil_agent.py](src/rl_agent/deploy_hil_agent.py) điều phối trực giao đa AP, cách ly kênh lỗi `30 phút`, áp bộ lọc trễ **Schmitt-Trigger Deadband** trước khi `wifi reload` (bỏ qua trễ ngay khi gặp tình huống khẩn cấp `p_c > 0.60` hoặc `noise_floor > -70 dBm`).
2. **Thực thi Nguyên tử & Tự Xác minh Đọc lại (`apply_ai_profile_atomic` + `analyze_apply_readback` trên OpenWrt 25.12+ / `mt76`):**
   - Lệnh `wifi reload` **chỉ chạy** khi các tham số UCI thuộc `RELOAD_DIMS` thực sự thay đổi; `Tx Power` và `HE-MCS Ceiling` áp nóng trực tiếp xuống kernel `nl80211`/`cfg80211` (kèm cả `iw phy ... set txpower` lẫn `iw dev ... set txpower`).
   - Tự động kiểm chứng mã thoát SSH (`rc == 0`, không nuốt lỗi) và **đọc lại thực tế** sau áp dụng qua `iw dev info`, `/var/run/hostapd-phy1.conf` và `/sys/kernel/debug/ieee80211/phy1/`:
     - **4 cờ Beamforming HE + VHT (`he_su_beamformer`, `he_mu_beamformer`, `su_beamformer`, `mu_beamformer`):** Bảo đảm khi AI chọn `BF=OFF`, không chỉ HE SU Sounding mà cả HE MU và VHT Beamformer đều được tắt sạch.
     - **Bitmask OBSS-PD trên OpenWrt 25.12 `ucode/hostapd.uc`:** Xử lý chuẩn cơ chế bitmask `he_spr_sr_control` (`sr_ctrl & 4 != 0`, do OpenWrt 25.12 mặc định OR thêm bit 0 thành `5` khi kích hoạt Non-SRG OBSS-PD).
   - **Bộ ba Chống Bufferbloat Tầng MAC (`mac80211 iTXQ FQ-CoDel` + `Dynamic Adaptive AQL` + `airtime_flags`):** Sử dụng hàng đợi `iTXQ` tích hợp sẵn trong nhân `mac80211` (không cần cài gói `tc` trên firmware tối giản), cấu hình đúng định dạng 3 cột `<ac> <low> <high>` (`ac in 1 2 3`) của `aql_txq_limit`, 1 số nguyên cho `aql_threshold`, và parser `parse_airtime_flags` đọc chuẩn bitmask `AIRTIME_TX (1) / AIRTIME_RX (2)` của debugfs `airtime_flags`.
3. **Green AI `beacon_bait_daemon.py` — Bơm Beacon 802.11i RSN & Adaptive VAP Pruning:**
   - Đóng gói khung Beacon giả lập `School_Teacher` gắn **20-byte RSN IE (ID=48) chuẩn WPA2-PSK/AES** bơm mỗi `25 giây` trên các kênh hỗ trợ hợp lệ (`list_usable_channels`, tự loại kênh `disabled` / `no IR`).
   - Đánh thức ngay khi bắt gặp MAC VIP trong `mac_vip_list.json` **hoặc** `Directed Probe Request` hỏi đúng tên `School_Teacher` (vượt rào cản Random MAC trên iOS/Android), kết hợp vòng quét dự phòng qua SSH ngay cả khi không có USB Monitor.
   - Bảo vệ tuyệt đối phiên kết nối giáo viên bằng `get_teacher_active_clients()`, ưu tiên bật/tắt VAP qua `hostapd_cli` (nếu đã cài `hostapd-utils`) trước khi fallback sang `uci` + `wifi reload` kèm vòng lặp xác minh `20 giây`.
4. **Vệ sĩ An toàn Kép Out-of-Band (`failsafe_watchdog.py` + `sonoff_controller.py`):**
   - Giám sát mỗi `5 giây` cả độ trễ ICMP burst và ngưỡng va chạm MAC $`p_c > 0.85`$. Sau `6` chu kỳ bất thường (~`30s`), tự động thực hiện **Tầng 1 (Soft Rescue qua SSH)** đưa cả 2 băng tần về Safe-Fallback (`radio0` CH1/HE20/14dBm, `radio1` CH36/HE20/16dBm, AQL mặc định `5000/12000`, `airtime_flags=3`, gỡ khóa MCS). Nếu mất SSH hoàn toàn (Kernel Panic), kích hoạt **Tầng 2 (Hard Reboot Out-of-Band)** ngắt-bật nguồn `220V` qua ổ cắm thông minh **Sonoff S26 R2 / S26AI** (DIY Mode port `8081` trên Mobile Hotspot độc lập) hoặc cổng **PoE Switch Cisco**.

---

## 5. HIỆU DỤNG NÂNG CẤP MÃ NGUỒN v3 & CÔNG CỤ TỰ KIỂM CHỨNG / TÁI LẬP THỰC NGHIỆM

Mã nguồn hiện tại đại diện cho phiên bản kiến trúc **v3 (Jury-Proof Edition)** được nâng cấp đồng bộ trên toàn bộ lõi Digital Twin, pipeline huấn luyện PPO, cảm biến Dual-Sensing và trình điều khiển OpenWrt 25.12+. So với giai đoạn đầu, phiên bản v3 mang lại 4 lợi ích kỹ thuật trực tiếp cho quá trình tái lập và triển khai thực tế:

- **Tính minh bạch nhân quả tuyệt đối:** Loại bỏ rò rỉ hành động khỏi tải yêu cầu (`offered_load`), bỏ shaping thiên vị hành động khỏi hàm phần thưởng (`_compute_kpi_reward`), và tính lại thưởng sau suy hao downtime.
- **Tối ưu ổn định phần cứng thật:** Chuẩn hóa toàn bộ lệnh `nl80211`/`debugfs`/`hostapd`/`ubus` theo thực đo trên Router `MediaTek MT7981 / mt76` (`OpenWrt 25.12.5`), có readback kiểm chứng sau mỗi chu kỳ tác động.
- **Khả năng tái lập hoàn chỉnh trên máy người dùng:** Mọi tham số đều có thể kiểm chứng độc lập bằng các bộ kiểm thử đơn vị và script hiệu chuẩn đi kèm mà không cần phụ thuộc vào số liệu tĩnh đóng sẵn:

```bash
# 1. Kiểm thử toàn diện các định luật vật lý lõi v3 (Bessel J0, Minstrel-HT, Lindley, Pure KPI, Oracle 21k)
./env/bin/python -m tests.test_physics_v3_jury_proof

# 2. Kiểm thử offline parser & readback OpenWrt/mt76 (RSSI, Survey, AQL 3-cột, airtime_flags, hostapd.conf)
./env/bin/python -m tests.test_hw_parsers

# 3. Kiểm thử công thức xác suất va chạm CSMA/CA (p_c)
./env/bin/python -m tests.test_pc_formula

# 4. Hiệu chuẩn bán thực nghiệm từ dữ liệu telemetry_history.csv thu thập được
./env/bin/python scripts/calibrate_from_telemetry.py
```

*(Để xuất toàn bộ bảng số liệu đối chứng đa Seed, biểu đồ hội tụ, ECDF, khảo sát độ nhạy $`\gamma`$, Replay dữ liệu thật Kaggle và Stress Test 600 bước của phiên bản v3, người dùng chạy trực tiếp `notebooks/training_digital_twin.ipynb` theo hướng dẫn tại [Mục 7.3](#73-tự-huấn-luyện-trọng-số-tối-ưu-riêng-best_modelzip--chuyển-file-an-toàn-sang-saved_models).)*

---

## 6. CẤU TRÚC THƯ MỤC DỰ ÁN

```text
KHKT_2026_WIFI_RL/
├── configs/
│   ├── network_config.yaml                  # Bản đồ Topo mạng, IP, BSSID 2.4G/5G, Role, Zone Type & BSS Color
│   ├── rl_params.yaml                       # Cấu hình tham số RL
│   └── teacher_db.json                      # Tài khoản Giáo viên cho Captive Portal Onboarding
├── data/
│   ├── raw/                                 # Dữ liệu thô từ packet sniffer
│   └── processed/                           # per_ap_state.json, telemetry_history.csv, qoe_metrics.csv,
│                                            # ai_actions_log.csv, hw_compat_report.{json,csv}, mac_vip_list.json
├── notebooks/
│   ├── 01_topology_raytracing.ipynb         # Bài toán 1: Quy hoạch AP bằng FDTD Field Memoization & Ray-Tracing
│   ├── meep_wifi_sim.ipynb                  # Bài toán 1: Mô phỏng trường điện từ MEEP
│   ├── data_visualization.ipynb             # Xuất bản đồ nhiệt va chạm & kiểm toán hành động AI
│   └── training_digital_twin.ipynb          # Bài toán 2: Huấn luyện PPO 5 Seeds × 360k bước & xuất báo cáo
├── saved_models/                            # Chứa best_model.zip & best_model_real_world.zip (người dùng tự train)
├── scripts/
│   ├── setup_env.sh                         # Cài đặt môi trường ảo Python & thư viện trên Edge Server
│   ├── verify_hardware_compat.py            # Kiểm chứng phần cứng OpenWrt/mt76 & Sonoff -> xuất JSON + CSV
│   ├── auto_discover_aps.py                 # Quét đa luồng 50 workers tìm AP OpenWrt, BSSID & he_bss_color
│   ├── setup_network.py                     # Zero-Touch Provisioning (Master, Dumb AP, Onboard Subnet, 802.11r)
│   ├── calibrate_from_telemetry.py          # Hiệu chuẩn đối chiếu Digital Twin v3 với Telemetry thực tế
│   └── enable_monitor_mode.sh               # Chuyển card USB Wi-Fi sang Monitor Mode (wlan0mon)
├── src/
│   ├── envs/
│   │   ├── digital_twin_env.py              # Lõi Continuous-Markov 4 tầng, RBF+Temporal Extractor & Guardrails
│   │   └── real_router_env.py               # Môi trường Gym nối Router thật cho Online Fine-Tuning
│   ├── modules/
│   │   ├── radio_utils.py                   # Bộ parse iw info/dev/channels, aql_txq_limit, airtime_flags, hostapd.conf
│   │   ├── telemetry.py                     # Cảm biến Dual-Mode (OpenWrt SSH Dual-Band & USB Sniffer Radiotap)
│   │   ├── wifi_actuators.py                # Thực thi nguyên tử 7 vũ khí RRM, Readback Verify & VAP Pruning
│   │   ├── beacon_bait_daemon.py            # Bơm Beacon mồi 802.11i RSN 25s & đánh thức/tỉa VAP thông minh
│   │   ├── failsafe_watchdog.py             # Vệ sĩ an toàn kép (Soft Rescue SSH & Hard Reboot Out-of-Band)
│   │   ├── sonoff_controller.py             # Điều khiển ổ cắm Sonoff S26 R2 / S26AI DIY Mode (Port 8081)
│   │   └── qoe_recorder.py                  # Daemon đo ngầm Latency P50/P95/P99, Jitter & Packet Loss
│   ├── onboarding/
│   │   └── app.py                           # Cổng Captive Portal định danh Giáo viên & ngắt kết nối qua ubus/iw
│   ├── rl_agent/
│   │   ├── deploy_hil_agent.py              # Bộ điều phối vòng kín thời gian thực HILCoordinator (PPO + Guard)
│   │   └── train.py                         # Online Sim-to-Real Continual Fine-Tuning trực tiếp trên Router thật
│   └── utils/
│       └── logger.py                        # AILogger ghi hộp đen quyết định 7D của AI ra CSV
├── tests/
│   ├── test_hw_parsers.py                   # Kiểm thử offline parser & actuator dựa trên output Router thật
│   ├── test_physics_v3_jury_proof.py        # Kiểm thử toàn bộ các định luật vật lý & toán học lõi v3
│   ├── test_pc_formula.py                   # Kiểm thử công thức xác suất va chạm tầng MAC
│   └── test_sonoff_api.py                   # Kiểm thử kết nối & chu trình Power Cycle ổ cắm Sonoff S26
├── dashboard.py                             # Trạm chỉ huy thời gian thực (Streamlit Port 8501)
├── visualize_qoe.py                         # Công cụ vẽ & xuất báo cáo PNG đánh giá cam kết QoE SLA
├── .env.example                             # File mẫu cấu hình biến môi trường (copy thành .env trước khi dùng)
├── .gitignore
└── requirements.txt                         # Danh sách thư viện Python cho Laptop Edge Server
```

---

## 7. HƯỚNG DẪN TRIỂN KHAI THỰC TIỄN TỪNG BƯỚC TRÊN PHẦN CỨNG (STEP-BY-STEP GUIDE)

### 7.1. Chuẩn bị Laptop Edge Server & Cấu hình `.env`

1. **Cài đặt công cụ hệ thống và môi trường Python ảo:**
   ```bash
   # Trên Ubuntu / Debian / WSL2
   sudo apt update && sudo apt install -y iw tshark python3-venv python3-pip

   # Cho phép user thường đọc gói qua dumpcap/tshark (chọn <Yes> khi cài wireshark-common)
   sudo usermod -aG wireshark $USER

   # Khởi tạo virtualenv `env` và nạp dependencies
   bash scripts/setup_env.sh
   source env/bin/activate
   ```
   *(Nếu chỉ cần thiết lập nhanh trên máy đã có sẵn virtualenv, chỉ cần kích hoạt `source env/bin/activate` rồi chạy `pip install -r requirements.txt`.)*

2. **Tạo file cấu hình bảo mật `.env` từ file mẫu:**
   ```bash
   cp .env.example .env
   ```
   Mở `.env` và điền đúng mật khẩu SSH router (`ROUTER_PASS`), IP Edge Server (`EDGE_SERVER_IP`), mật khẩu Wi-Fi, và thông số Sonoff S26 / PoE Switch. Để trống `QOE_TARGET_IP=` để `deploy_hil_agent.py` tự động tìm IP của thiết bị STA không dây đang kết nối tới AP khi đo QoE (hoặc điền cố định IP của một máy khách Wi-Fi).

---

### 7.2. Thiết lập Gói Tối thiểu trên Router OpenWrt & Kiểm chứng Tương thích Phần cứng (`verify_hardware_compat.py`)

#### A. Danh sách Gói Phần mềm Tối thiểu trên Router OpenWrt (Tiết kiệm Bộ nhớ Flash)

Để toàn bộ lệnh từ Edge Server thực thi chính xác trên phần cứng thực nghiệm (`MT7981 / AX3000T`, tương thích cả **OpenWrt 25.12+** dùng `apk` lẫn **OpenWrt 23.05** dùng `opkg`):

1. **Kiểm tra dung lượng Flash & các gói lõi phải có sẵn:**
   ```bash
   # Chạy trong phiên SSH của Router (root@OpenWrt:~#)
   df -h /overlay
   # Trên OpenWrt 25.12+ (trình quản lý gói apk):
   apk info | grep -E "^(wpad|hostapd|iw|dnsmasq|firewall|dropbear|kmod-mt76)"
   # Trên OpenWrt 23.05 trở về trước: dùng `opkg list-installed | grep -E ...`
   ```
   - Yêu cầu có sẵn `wpad-basic-mbedtls` (hoặc `wpad-mbedtls`/`wpad-openssl`, **không** dùng `wpad-mini`) để chạy `802.11r` và `ubus call hostapd.<dev> del_client`, cùng `iw`, `dnsmasq`, `firewall4`, `dropbear`, `kmod-mt76-*`.
2. **Gói cài thêm duy nhất khuyến nghị (~20–30 KB):**
   ```bash
   # Trên OpenWrt 25.12+:
   apk update && apk add hostapd-utils

   # (Nếu router chạy OpenWrt <= 23.05): opkg update && opkg install hostapd-utils
   ```
   Cài `hostapd-utils` giúp có sẵn lệnh `hostapd_cli` để nhánh `prune_unused_ssid()` ưu tiên bật/tắt nóng VAP khi socket `/var/run/hostapd/<dev>` đang tồn tại.
3. **Tuyệt đối KHÔNG cần cài thêm trên Router:** Không cài `tc` / `tc-tiny` (nhân `mac80211` đã chạy sẵn hàng đợi công bằng `iTXQ`), không cài `net-tools-arp`, `procps-ng`, `stress-ng`, `python3` hay `tcpdump`.

#### B. Chạy Bộ Kiểm chứng Phần cứng Thực tế (`scripts/verify_hardware_compat.py`)

Trước khi để AI can thiệp sóng chính thức, chạy script kiểm chứng từ **Laptop Edge Server** (khuyến nghị đang có 1 thiết bị Wi-Fi 5 GHz kết nối để kiểm chứng cả `station dump` và tác động `wifi reload`):

```bash
# 1. Chế độ chỉ đọc (Read-Only, an toàn tuyệt đối, không đổi cấu hình router)
./env/bin/python scripts/verify_hardware_compat.py --ip 192.168.2.1

# 2. Chế độ --active: Test ghi thật Tx Power (17 dBm), AQL 3 cột, MCS Ceiling 7,
#    OBSS-PD, Beamforming HE/VHT (BF=OFF/ON) và VAP Pruning rồi TỰ ĐỘNG khôi phục snapshot UCI gốc
./env/bin/python scripts/verify_hardware_compat.py --ip 192.168.2.1 --active

# 3. Kiểm chứng nhiều AP đồng thời và kiểm tra kết nối ổ cắm Sonoff (/zeroconf/info)
./env/bin/python scripts/verify_hardware_compat.py --ip 192.168.2.1,192.168.2.2 --active --sonoff
```

- **Hai file kết quả tự động sinh ra:**
  1. `data/processed/hw_compat_report.json`: Lưu chi tiết đầy đủ `phy1_info`, `hostapd_conf`, bảng `aql_table`, `debugfs_phy1` (`airtime_flags`, `aqm`, `aql_enable`), `tx_stats`, snapshot gốc và kết quả từng phép thử `--active`.
  2. `data/processed/hw_compat_report.csv`: Bảng tổng hợp 15 cột (`AP_IP`, `OpenWrt_Release`, `Channel_5G`, `Width_MHz`, `TxPower_dBm`, `STA_Count_5G`, `Noise_Floor_dBm`, `AQL_BE`, `Has_Hostapd_CLI`, `Hot_TxPower_Pass`, `AQL_Readback_Pass`, `MCS_Ceiling_Pass`, `Full_Profile_Pass`, `VAP_Pruning_Pass`, `Warnings`) — hiển thị trực tiếp trong Tab *Tương thích Phần cứng* của `dashboard.py`.
- **Tiêu chuẩn đạt trước khi triển khai:** Toàn bộ cột `*_Pass` đạt `PASS`, `Has_Hostapd_CLI = True`, `Warnings` rỗng `""`, và `Restored radio1` trả về đúng kênh/công suất ban đầu.

---

### 7.3. Tự Huấn luyện Trọng số Tối ưu Riêng (`best_model.zip`) & Chuyển File An toàn sang `saved_models/`

> [!IMPORTANT]
> Thư mục `saved_models/` chứa các tệp nhị phân dung lượng lớn nên được cấu hình loại trừ khỏi GitHub (`.gitignore`). Sau khi clone mã nguồn, bạn cần tự huấn luyện từ notebook để tạo tệp trọng số `best_model.zip` chuẩn hóa đúng kiến trúc `32D -> 7D` trước khi chạy `deploy_hil_agent.py`.

#### Cách 1: Huấn luyện Offline trên Bản sao số v3 ([notebooks/training_digital_twin.ipynb](notebooks/training_digital_twin.ipynb))

1. Mở [notebooks/training_digital_twin.ipynb](notebooks/training_digital_twin.ipynb) với kernel `./env/bin/python`:
   - **Nếu muốn huấn luyện nhanh 1 Seed chuẩn để triển khai:** Tại **Bước 3**, đặt `FORCE_RETRAIN_STEP3 = True`, trọng số tốt nhất do `EvalCallback` (với kịch bản CRN cố định) lưu tại:
     `notebooks/KHKT_training_digital_twin_8DState_7DAct/saved_models/best_model.zip`
   - **Nếu muốn huấn luyện và đối chứng đầy đủ 5 Seeds (`[11, 22, 33, 44, 55]` × `360,000` bước):** Đặt thêm `FORCE_RETRAIN_ALL_SEEDS = True` ở **Bước 4.5** (và `FORCE_RETRAIN_MAC_ALL_SEEDS = True` ở **Bước 3.1** nếu muốn chạy cả nhánh đối chứng MAC-Only), trọng số từng Seed sẽ được lưu tại:
     `notebooks/KHKT_training_digital_twin_8DState_7DAct/seed_<SEED>/best_model.zip`
2. **Chuyển `best_model.zip` sang `saved_models/best_model.zip` thật chính xác và an toàn (Atomic Copy + SHA-256 + Kiểm chứng `PPO.load`):**

Chạy đoạn lệnh Python sau ngay tại thư mục gốc `KHKT_2026_WIFI_RL/` (có thể đổi `SRC_CANDIDATES` ưu tiên `.../saved_models/best_model.zip` nếu chạy nhanh Bước 3, hoặc `.../seed_11/best_model.zip` nếu chọn Seed tốt nhất từ Bước 4.5):

```bash
./env/bin/python - << 'EOF'
import hashlib, os, shutil, zipfile
from stable_baselines3 import PPO

# Đổi thứ tự ưu tiên nếu bạn chỉ chạy Bước 3 (saved_models/best_model.zip)
# hoặc chọn seed có thành tích cao nhất ở Bước 4.5 (vd: seed_11/best_model.zip)
SRC_CANDIDATES = [
    "notebooks/KHKT_training_digital_twin_8DState_7DAct/seed_11/best_model.zip",
    "notebooks/KHKT_training_digital_twin_8DState_7DAct/saved_models/best_model.zip",
]
src_path = next((p for p in SRC_CANDIDATES if os.path.exists(p)), None)
assert src_path is not None, f"Không tìm thấy file trọng số nguồn trong: {SRC_CANDIDATES}"

# 1. Kiểm tra tính toàn vẹn file ZIP & không gian Tensor 32D -> MultiDiscrete 7D
assert zipfile.is_zipfile(src_path), f"File ZIP hỏng: {src_path}"
model = PPO.load(src_path, device="cpu")
assert model.observation_space.shape == (32,), f"Sai obs_space: {model.observation_space}"
assert list(model.action_space.nvec) == [9, 3, 7, 12, 2, 5, 2], f"Sai action_space: {model.action_space}"

# 2. Ghi tạm rồi thay thế nguyên tử (atomic replace) + đối chiếu SHA-256
os.makedirs("saved_models", exist_ok=True)
dst_path = "saved_models/best_model.zip"
tmp_path = dst_path + ".tmp"
shutil.copy2(src_path, tmp_path)
os.replace(tmp_path, dst_path)

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

h_src, h_dst = sha256(src_path), sha256(dst_path)
assert h_src == h_dst, "LỖI: SHA-256 không khớp sau khi sao chép!"
print(f"[OK] Đã sao chép an toàn: {src_path} -> {dst_path}")
print(f"     Size   : {os.path.getsize(dst_path):,} bytes")
print(f"     SHA-256: {h_dst}")
print(f"     Model  : obs={model.observation_space.shape}, act={list(model.action_space.nvec)}")
EOF
```

#### Cách 2 (Tùy chọn): Tinh chỉnh Trực tuyến trên Phần cứng Thực tế (`src/rl_agent/train.py`)

Sau khi đã có `saved_models/best_model.zip` và đã bật sẵn `telemetry.py --mode openwrt` + `failsafe_watchdog.py` (không chạy đồng thời `deploy_hil_agent.py`), có thể cho AI học tinh chỉnh thêm trên phòng học thực tế qua [src/envs/real_router_env.py](src/envs/real_router_env.py):

```bash
./env/bin/python -m src.rl_agent.train
```

Kết quả tinh chỉnh được lưu tại `saved_models/best_model_real_world.zip` và dùng được ngay bằng cờ `--model saved_models/best_model_real_world.zip`.

---

### 7.4. Bước 0 (Tùy chọn): Khảo sát Hiện trạng Mạng bằng USB Wi-Fi Monitor & Xuất Bản đồ Nhiệt

Cắm card USB Wi-Fi hỗ trợ Monitor Mode (ví dụ chip RTL8812AU/RTL8821AU hoặc mt76 USB) vào Laptop Edge Server:

```bash
# 1. Chuyển card sang Monitor Mode (wlan0mon) và kiểm tra kênh hợp lệ
sudo bash scripts/enable_monitor_mode.sh
iw dev
iw phy phy0 channels   # kiểm tra lại tên phy của card USB từ lệnh `iw dev`

# 2. Quét thụ động 2 pha + bóc tách PHY Preamble Radiotap (RL-SIG & HE-MU)
sudo ./env/bin/python -m src.modules.telemetry \
    --mode usb_sniffer \
    --zone CangTin \
    --iface wlan0mon \
    --scan-time 30 \
    --etl-interval 30
```

Sau khi ghi dữ liệu vào `data/processed/telemetry_history.csv`, chạy Cell đầu tiên của [notebooks/data_visualization.ipynb](notebooks/data_visualization.ipynb) để kết xuất bản đồ nhiệt hiện trạng va chạm `wifi_rl_logs/collision_heatmap.png`.

---

### 7.5. Bước 1: Tự động Quét Topo (`auto_discover_aps.py`) & Nạp Cấu hình Mạng (`setup_network.py`)

```bash
# 1. Quét tự động mọi OpenWrt AP trong mạng LAN -> sinh configs/network_config.yaml
./env/bin/python scripts/auto_discover_aps.py \
    --subnet 192.168.2 \
    --master-ip 192.168.2.1 \
    --start 1 \
    --end 20

# (Tùy chọn: Mở configs/network_config.yaml sửa `zone_type: privileged_office` cho AP đặt tại Văn phòng Giáo viên)

# 2. Nạp tự động cấu hình VAP, 802.11r, he_bss_color & Captive Portal cô lập lên toàn bộ AP
./env/bin/python scripts/setup_network.py
```

---

### 7.6. Bước 2: Vận hành Hệ thống Điều phối Vòng kín từ Trọng số Đã Huấn luyện

Mở **4 Terminal** trên Laptop Edge Server tại thư mục `KHKT_2026_WIFI_RL` (đều đã kích hoạt `source env/bin/activate`):

- **Terminal 1 — Cảm biến Telemetry OpenWrt Dual-Band (chu kỳ 3s):**
  ```bash
  ./env/bin/python -m src.modules.telemetry \
      --mode openwrt \
      --zone KHKT_Testbed \
      --interval 3
  ```

- **Terminal 2 — Vệ sĩ An toàn Kép (`failsafe_watchdog.py`):**
  ```bash
  ./env/bin/python -m src.modules.failsafe_watchdog
  ```

- **Terminal 3 — Tác tử AI Điều phối Vòng kín (`deploy_hil_agent.py`):**
  ```bash
  # Khuyến nghị chạy thử với --dry-run 1-2 phút để kiểm tra trạng thái đọc về trước khi điều khiển thật:
  ./env/bin/python -m src.rl_agent.deploy_hil_agent \
      --band 5G \
      --interval 10 \
      --hardware WIFI_6 \
      --model saved_models/best_model.zip \
      --dry-run

  # Chạy chính thức điều khiển Router thật (đổi --model thành saved_models/best_model_real_world.zip nếu đã fine-tune):
  ./env/bin/python -m src.rl_agent.deploy_hil_agent \
      --band 5G \
      --interval 10 \
      --hardware WIFI_6 \
      --model saved_models/best_model.zip
  ```
  - **Các tham số chính của `deploy_hil_agent.py`:** `--band {5G, 2.4G}`, `--interval <giây>`, `--hardware {WIFI_6, WIFI_5_AC, WIFI_4_LEGACY}`, `--model <đường_dẫn_zip>`, `--dry-run`.
  - Trong khi chạy, `deploy_hil_agent.py` tự động ghi hộp đen hành động vào `data/processed/ai_actions_log.csv` và chạy ngầm daemon `qoe_recorder.py` đo liên tục `P50/P95/P99 Latency`, `Jitter (RFC 3550)`, `Packet Loss (%)` ghi ra `data/processed/qoe_metrics.csv`.

- **Terminal 4 — Trạm Chỉ huy Thời gian thực (`dashboard.py`):**
  ```bash
  ./env/bin/streamlit run dashboard.py
  ```
  Truy cập `http://localhost:8501` để theo dõi trực quan vector 8D hiện hành, đồ thị QoE SLA $`\mathrm{Latency}_{\mathrm{P99}} \le 15\,\mathrm{ms}`$, hộp đen quyết định 7D của PPO, kết quả kiểm chứng phần cứng `hw_compat_report.csv` và nhật ký `failsafe_events.log`.

---

### 7.7. Bước 3 (Tùy chọn): Cổng Định danh Giáo viên (`src/onboarding/app.py`) & Tỉa VAP Tiết kiệm Airtime (`beacon_bait_daemon.py`)

```bash
# Terminal phụ A: Web Server Captive Portal trên cổng 80 (đăng ký MAC Giáo viên lần đầu)
sudo ./env/bin/python src/onboarding/app.py

# Terminal phụ B: Bơm Beacon 802.11i RSN 25s, bắt Probe Request & tự động bật/tắt `teacher_5g`
sudo ./env/bin/python -m src.modules.beacon_bait_daemon
```

*(Lưu ý: Nếu chạy chế độ không cắm USB Wi-Fi Monitor, luồng quét SSH dự phòng mỗi `20 giây` trong `beacon_bait_daemon.py` vẫn hoạt động bình thường để phát hiện MAC VIP và kích hoạt `teacher_5g`.)*

---

### 7.8. Bước 4: Kiểm thử Sonoff S26 R2 / S26AI & Xuất Báo cáo QoE SLA (`visualize_qoe.py`)

1. **Kiểm thử kết nối & Power Cycle ổ cắm Sonoff S26 R2 / S26AI (DIY Mode cổng 8081 trên Mobile Hotspot):**
   ```bash
   ./env/bin/python tests/test_sonoff_api.py --test info
   ./env/bin/python tests/test_sonoff_api.py --test cycle
   ```
2. **Xuất biểu đồ đánh giá định kỳ QoE SLA từ `data/processed/qoe_metrics.csv`:**
   ```bash
   # Hiển thị cửa sổ đồ họa (hoặc tự động lưu PNG nếu chạy trên server/WSL2 không có màn hình GUI)
   ./env/bin/python visualize_qoe.py

   # Tổng hợp 60 phút gần nhất và xuất 3 ảnh PNG báo cáo vào data/processed/
   ./env/bin/python visualize_qoe.py --last 60 --save
   ```
   Tạo ra 3 biểu đồ chuẩn báo cáo tại `data/processed/`: `qoe_combined.png`, `qoe_latency.png` và `qoe_packet_loss.png`, kèm tỷ lệ **Joint SLA Compliance** ($`\mathrm{Latency}_{\mathrm{P99}} \le 15.0\,\mathrm{ms}`$ đồng thời $`\mathrm{LossPct} < 1.0\%`$).
