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

Trong trường học, giảng đường và hội trường, lưu lượng Wi-Fi thay đổi theo thời gian; đồng thời số thiết bị, trạng thái chuyển vùng, nhiễu phổ và nhu cầu truyền dữ liệu tăng hoặc giảm theo từng khoảng. Hạ tầng cấu hình tĩnh (**Hệ thống $N$**) thiếu cơ chế quan sát liên tục và phản ứng theo trạng thái hiện tại, do đó có thể xuất hiện đồng thời vùng phủ sóng kém, nhiễu kênh, nghẽn hàng đợi và lãng phí tài nguyên vô tuyến.

Dự án xác định năm điểm nghẽn chủ yếu ở hai giai đoạn quy hoạch và vận hành:

1. **Quy hoạch AP thiếu mô hình lan truyền:** Bố trí theo kinh nghiệm không mô tả đầy đủ suy hao do tường, kính, cửa và hình học mặt bằng. Kết quả có thể là vùng sóng yếu hoặc vùng phủ chồng lấn. Quá trình mở rộng bằng cách lắp thêm AP cũng làm tăng chi phí đầu tư (`CapEx`) và khả năng cạnh tranh trên cùng kênh vô tuyến.
2. **Cấu hình kênh cứng nhắc:** Việc giữ cố định kênh chính hoặc băng thông rộng, chẳng hạn `36 / HE80`, có thể làm mất khả năng lựa chọn khi nhiễu xuất hiện trên một kênh phụ. Các cụm 40 MHz hoặc 80 MHz không còn được duy trì hiệu quả mặc dù kênh chính và một phần phổ vẫn có thể hoạt động.
3. **Tải truy cập cao và thay đổi về tốc độ dữ liệu:** Khi mật độ thiết kế bị thay đổi đột ngột, các thiết bị có thể liên tục thăm dò cỡ `MCS` không phù hợp. Tỷ lệ khung truyền lại (`Retry Rate`) tăng, xác suất va chạm $p_c$ được dự báo cao hơn và hiệu suất hữu ích của môi trường CSMA/CA giảm.
4. **Bufferbloat và lỗi thời của thông tin kênh:** Hàng đợi FIFO tích lũy gói tin làm tăng độ trễ đuôi, đặc biệt là phân vị thứ 99 ($\mathrm{Latency}_{\mathrm{P99}}$), trong khi thay đổi RSSI hoặc trạng thái thiết bị làm suy giảm độ tin cậy của Beamforming. Dữ liệu cũ có thể kéo theo chi phí đánh giá và phát sóng không cần thiết.
5. **Tài nguyên Beacon và VAP không theo ngữ cảnh:** Khung Beacon của các SSID chuyên biệt, như `School_Teacher`, có thể tiếp tục phát 24/7 dù không có thiết bị thuộc mạng đó kết nối. Việc tắt hoặc khôi phục giao diện cũng cần ràng buộc an toàn để không làm gián đoạn phiên đang hoạt động.

Dự án **Cognitive Wi-Fi (KHKT 2026)** đặt mục tiêu chuyển hạ tầng $N$ sang hệ thống thích ứng hai pha $M$:

- **Pha quy hoạch:** Sử dụng mô hình mặt bằng, tham số vật liệu và mô phỏng lan truyền để đánh giá bố trí AP trước triển khai;
- **Pha vận hành:** Thu thập trạng thái vô tuyến liên tục, suy luận bởi tác tử PPO trên máy chủ biên và gửi cấu hình đã được kiểm tra đến router qua vòng điều khiển Hardware-In-The-Loop (HIL).

Trong kiến trúc này, router OpenWrt chỉ thực thi và đọc lại trạng thái kỹ thuật; mô hình PPO và bộ xếp chồng khung thời gian chạy trên máy chủ biên. Cách tách mặt điều khiển này tránh chi phí suy luận AI trên bộ nhớ của thiết bị COTS và tạo ra một giao diện điều chỉnh có thể kiểm chứng:

```text
          HẠ TẦNG TĨNH N                           HỆ THỐNG COGNITIVE WI-FI M
+---------------------------------------+    +--------------------------------------------------+
| Quy hoạch theo kinh nghiệm             |    | Mô phỏng lan truyền FDTD/MEEP trước triển khai   |
| Cấu hình kênh/băng thông/bật cố định   | => | Trạng thái 8D + PPO, không gian hành động 7D     |
| Hàng đợi FIFO dễ tích tụ trễ đuôi      |    | Dynamic AQL, ATF và iTXQ/FQ-CoDel trên mac80211  |
| Beacon/VAP phát đồng nhất suốt ngày    |    | Tối ưu Beacon, pruning VAP theo thiết bị kết nối |
| Khôi phục chủ yếu bằng can thiệp thủ công | | Guardrail và cơ chế khôi phục mềm/ngoài băng     |
+---------------------------------------+    +--------------------------------------------------+
```

### 1.2. Triết lý Cốt lõi: "Thượng Tôn Chất Lượng Người Dùng" (User Quality Supremacy)

Mọi quyết định điều phối của tác tử AI và các mô-đun tiết kiệm tài nguyên (Green AI) đều phải tuân thủ các **ràng buộc vận hành cứng (Hard Constraints)**:

- **Độ trễ đuôi phân vị thứ 99 ($`\mathrm{Latency}_{\mathrm{P99}}`$):** $`\le 15.0\,\mathrm{ms}`$.
- **Tỷ lệ mất gói đường truyền ($`\mathrm{LossPct}`$):** $`< 1.0\%`$.
- **Không gây quá tải phần cứng Router (Zero Router AI-Overhead):** Duy trì mức tiêu thụ RAM cho mô hình AI trên Router bằng 0 MB; thay thế ma trận CSI nặng nề bằng Cảm biến Kép 8 chiều (MAC + PHY Preamble).
- **Bảo vệ phiên kết nối hiện hữu:** Không thu hồi VAP `teacher_5g` khi vẫn còn thiết bị Giáo viên kết nối, kể cả trường hợp chỉ còn một thiết bị. Khi cần bật/tắt VAP, hệ thống ưu tiên `hostapd_cli` nếu đã cài `hostapd-utils`; nếu không khả dụng, dùng `uci` kết hợp `wifi reload`. Sau lệnh điều khiển, trạng thái thực của giao diện được xác nhận qua `iw dev` trước khi ghi nhận giao dịch thành công.

### 1.3. Mô hình Toán học Chứng minh Ưu thế Hệ thống (M ≫ N)
Ưu thế của hệ thống đề xuất ($M$) so với hạ tầng tĩnh ($N$) được định lượng đồng bộ qua hai cấp độ — từ quy hoạch không gian đến vận hành động thời gian thực:
#### A. Hàm Tiện ích Quy hoạch Hệ thống `U(X)` (Bài toán 1 & Tích hợp Vận hành)
Với mỗi cấu hình hạ tầng $X$ (vị trí, phân tầng phần cứng AP, kênh và công suất phát), điểm tiện ích tổng thể $U(X)$ được xác định bởi:
$$U(X) = (w_1 \times \mathrm{Spatial\_Throughput}) + (w_2 \times \mathrm{CoverageRatio}) - (w_3 \times \mathrm{CapEx}) + (w_4 \times \mathrm{UQS})$$
Trong đó:
- $\mathrm{Spatial\_Throughput}$: Thông lượng không gian tổng hợp trên toàn mặt bằng mô phỏng.
- $\mathrm{CoverageRatio}$: Tỷ lệ diện tích phủ sóng đạt ngưỡng chất lượng.$\mathrm{CapEx}$
- $\mathrm{CapEx}$: Chi phí đầu tư phần cứng quy đổi theo phân tầng AP (Tier-1, Tier-2, Tier-3).$\mathrm{UQS}$
- $\mathrm{UQS}$ (User Quality Score): Điểm chất lượng người dùng, đo mức độ đáp ứng lưu lượng thực tế của từng chất điểm đang hoạt động (chi tiết tại Mục 2).
- $w_1, w_2, w_3, w_4 > 0$ là các trọng số tùy chỉnh theo mức độ ưu tiên của nhà trường (trong kịch bản thực nghiệm chuẩn của dự án: $w_1 = 0.5,\ w_2 = 1.2,\ w_3 = 10.0,\ w_4 = 3.0$).

#### B. Hiệu năng Vận hành Thời gian thực & Động lực Sụp đổ Phi lồi dưới Tải cực đại (Bài toán 2)
Trong vận hành động, chất lượng hệ thống được tối ưu trực tiếp thông qua hàm phần thưởng KPI thuần túy $R_t$ dựa trên Goodput, $\mathrm{Latency}_{\mathrm{P99}}$, tỷ lệ mất gói và cam kết QoE SLA (chi tiết tại Mục 3.6).



```text
Hiệu năng QoE / Điểm thưởng R_t
        ^
        |          Hệ thống M (Cognitive PPO + AQL/iTXQ + Dynamic Pruning)
   +R_M |..........===============================> Giữ vững Latency_P99 <= 15 ms, Loss < 1%
        |         /
        |        /
      0 +-------/------------------------------------> Mật độ thiết bị / Nhiễu phổ
        |      /
        |     /     Hệ thống N (Hạ tầng tĩnh truyền thống: CH36 | HE80 | FIFO)
   -R_N |..../......-----------------------------\  Độ trễ đuôi bùng nổ (Bufferbloat)
        |   /                                     \ (Latency_P99 >> 15 ms, Loss >> 1%)
        v  /                                       v Sụp đổ hiệu năng phi lồi
```

Khi mật độ thiết bị hoặc nhiễu phổ tăng đột biến, hàng đợi FIFO và cấu hình tĩnh của hệ thống $N$ rơi vào hiện tượng phình bộ đệm khiến $\mathrm{Latency}_{\mathrm{P99}} \gg 15\,\mathrm{ms}$ và tỷ lệ mất gói tăng vọt, kéo hiệu năng sụp đổ phi lồi; ngược lại, hệ thống $M$ phối hợp cơ chế chống nghẽn tầng MAC (AQL/iTXQ/ATF) cùng điều phối 7 chiều PPO giữ vững ngưỡng cam kết QoE SLA, chứng minh $U(M) \gg U(N)$ ở cả pha quy hoạch lẫn vận hành thực tế.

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
├── 8821au-20210708/                         # Mã nguồn driver kernel RTL8821AU cho USB Wi-Fi Adapter trên WSL2
├── configs/
│   ├── network_config.yaml                  # Bản đồ Topo mạng, IP, BSSID 2.4G/5G, Role, Zone Type & BSS Color
│   ├── rl_params.yaml                       # Cấu hình siêu tham số huấn luyện RL (PPO)
│   └── teacher_db.json                      # Cơ sở dữ liệu tài khoản Captive Portal Onboarding
├── data/
│   ├── raw/                                 
│   └── processed/                           
│                                            
├── notebooks/
│   ├── data_train_digital_twin/             # Tập dữ liệu chuỗi thời gian (Kaggle/RF trace) phục vụ huấn luyện NDT
│   ├── KHKT_training_digital_twin_8DState_7DAct/ # Kết quả 5 Seeds (seed_11..55, summary_reports/, wifi_rl_logs/)
│   ├── 01_topology_raytracing.ipynb         # Bài toán 1: Quy hoạch AP bằng FDTD Field Memoization, RF Graph & UQS
│   ├── meep_wifi_sim.ipynb                  # Bài toán 1: Mô phỏng lan truyền trường điện từ FDTD (MEEP)
│   ├── data_visualization.ipynb             # Xuất bản đồ nhiệt va chạm (collision_heatmap.png) & kiểm toán AI
│   └── training_digital_twin.ipynb          # Bài toán 2: Huấn luyện PPO 5 Seeds × 360k bước & xuất báo cáo 300 DPI
├── saved_models/
│   ├── best_model.zip                       # Trọng số PPO hội tụ từ Digital Twin (người dùng tự train/đồng bộ)
│   └── best_model_real_world.zip            # Trọng số PPO sau Online Fine-Tuning trên phần cứng Router thật
├── scripts/
│   ├── setup_env.sh                         # Cài đặt môi trường ảo Python & thư viện trên Laptop Edge Server
│   ├── enable_monitor_mode.sh               # Chuyển card USB Wi-Fi sang Monitor Mode (wlan0mon)
│   ├── tshark_monitor.sh                    # Tiến trình chạy ngầm Tshark thu thập luồng đo Jitter & Packet Loss
│   ├── verify_hardware_compat.py            # Kiểm chứng phần cứng OpenWrt/mt76 & Sonoff -> xuất JSON + CSV
│   ├── auto_discover_aps.py                 # Quét đa luồng 50 workers tìm AP OpenWrt, BSSID & he_bss_color
│   ├── setup_network.py                     # Zero-Touch Provisioning (Master, Dumb AP, Onboard Subnet, 802.11r)
│   └── calibrate_from_telemetry.py          # Hiệu chuẩn đối chiếu Digital Twin v3 với Telemetry thực tế
├── src/
│   ├── envs/
│   │   ├── digital_twin_env.py              # Lõi Continuous-Markov 4 tầng, RBF+Temporal Extractor & Guardrails
│   │   └── real_router_env.py               # Môi trường Gym kết nối Router thật cho Online Fine-Tuning (HIL)
│   ├── modules/
│   │   ├── radio_utils.py                   # Bộ parse iw info/dev/channels, aql_txq_limit, airtime_flags, hostapd.conf
│   │   ├── usb_sniffer.py                   # Module Scapy bắt gói tin 802.11/Radiotap & SmartChannelHopper qua USB Wi-Fi
│   │   ├── telemetry.py                     # Trung tâm cảm biến Dual-Mode (OpenWrt SSH Dual-Band & USB Sniffer)
│   │   ├── wifi_actuators.py                # Thực thi nguyên tử 7 vũ khí RRM, Readback Verify & VAP Pruning
│   │   ├── beacon_bait_daemon.py            # Bơm Beacon mồi 802.11i RSN mỗi 25s & đánh thức/tỉa VAP thông minh
│   │   ├── failsafe_watchdog.py             # Vệ sĩ an toàn kép (Soft Rescue SSH & Hard Reboot Out-of-Band)
│   │   ├── sonoff_controller.py             # Điều khiển ổ cắm thông minh Sonoff S26 R2 / S26AI DIY Mode (Port 8081)
│   │   └── qoe_recorder.py                  # Daemon đo ngầm Latency P50/P95/P99, Jitter (RFC 3550) & Packet Loss
│   ├── onboarding/
│   │   └── app.py                           # Cổng Captive Portal (Flask) định danh Giáo viên & handover qua ubus/iw
│   ├── rl_agent/
│   │   ├── deploy_hil_agent.py              # Bộ điều phối vòng kín thời gian thực HILCoordinator (PPO + Guard)
│   │   └── train.py                         # Online Sim-to-Real Continual Fine-Tuning trực tiếp trên Router thật
│   └── utils/
│       └── logger.py                        # AILogger ghi hộp đen quyết định 7D của AI ra ai_actions_log.csv
├── tests/
│   ├── openwrt_vm/                          # Môi trường máy ảo OpenWrt kiểm thử tải & cứu hộ Fail-Safe
│   │   ├── install_dependencies.sh          # Cài đặt gói phụ thuộc cho môi trường giả lập OpenWrt VM
│   │   ├── setup_openwrt_vm.sh              # Tự động khởi tạo & cấu hình máy ảo OpenWrt
│   │   ├── run_stress_test.sh               # Chạy kịch bản gây nghẽn mạng kiểm thử sức chịu đựng trên VM
│   │   └── test_failsafe_stress.py          # Kiểm thử kích hoạt Soft Rescue & Hard Reboot dưới tải cực hạn
│   ├── test_hw_parsers.py                   # Kiểm thử offline parser & actuator dựa trên output Router thật
│   ├── test_physics_v3_jury_proof.py        # Kiểm thử toàn bộ các định luật vật lý & toán học lõi v3
│   ├── test_pc_formula.py                   # Kiểm thử công thức xác suất va chạm tầng MAC (p_c)
│   ├── test_sonoff_api.py                   # Kiểm thử kết nối mDNS & chu trình Power Cycle ổ cắm Sonoff S26
│   ├── test_ssh.py                          # Kiểm thử kết nối SSH Paramiko an toàn chống Zombie Sessions
│   ├── test_sniff.py                        # Kiểm thử bắt gói tin 802.11 trên card USB Wi-Fi Monitor Mode
│   ├── test_controller.py                   # Kiểm thử gửi lệnh điều khiển UCI/iw tới Router OpenWrt
│   └── test_efficiency.py                   # Kiểm thử định lượng chỉ số hiệu quả tổng hợp M >> N
├── wifi_rl_logs/                            # Nhật ký huấn luyện (*.monitor.csv, evaluations.npz) & ảnh biểu đồ
│                                            # (collision_heatmap.png, ai_actions_audit.png, learning_curve_plot.png...)
├── dashboard.py                             # Trạm chỉ huy thời gian thực (Streamlit Port 8501)
├── visualize_qoe.py                         # Công cụ vẽ & xuất báo cáo PNG đánh giá cam kết QoE SLA
├── .env                                     # Biến môi trường & mật khẩu phần cứng thật (nằm trong .gitignore)
├── .env.example                             # File mẫu cấu hình biến môi trường công khai trên GitHub
├── .gitignore                               # Loại trừ .env, .venv/, env/, __pycache__/, data/ & saved_models/
├── LICENSE                                  # Giấy phép mã nguồn mở của dự án
├── README.md                                # Tài liệu kỹ thuật, kết quả thực nghiệm & hướng dẫn triển khai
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
