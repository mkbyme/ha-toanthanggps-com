[![hacs][hacs-badge]][hacs-repo]
[![Project Maintenance][maintenance-badge]][maintenance]

## Theo dõi định vị GPS Toàn Thắng cho Home Assistant

Integration này lấy dữ liệu định vị (mô tô, ô tô) từ cổng quản lý **gps.toanthangjsc.vn** để hiển thị trực tiếp trên UI [Home Assistant](https://www.home-assistant.io) và dùng làm trigger cho automation, không cần mở web/app riêng để xem xe đang ở đâu, đã dừng bao lâu.

### Các tính năng

1. Thiết lập **hai bước** — đăng nhập tài khoản GPS, sau đó chọn thiết bị cần đồng bộ (mặc định chọn hết, không tự đồng bộ toàn bộ danh sách).
2. Theo dõi **nhiều thiết bị cùng lúc** trong một tài khoản.
3. Tạo entity **vị trí (`device_tracker`)** theo tọa độ thực tế — dùng được ngay làm trigger zone/automation, kèm địa chỉ đã bóc tách sẵn (không cần tự geocode).
4. Sensor **quãng đường đi được trong ngày** và **trạng thái xe** (đang chạy / đã dừng, kèm thời gian dừng).
5. Sensor **thời gian cập nhật cuối** để biết dữ liệu đang mới hay bị đứng (mất kết nối thiết bị, phiên hết hạn...).
6. **Chu kỳ cập nhật tùy chỉnh** từ 1 phút đến 4 giờ, mặc định **5 phút** — nhanh hơn nhiều so với các integration hóa đơn điện/nước vì đây là dữ liệu vị trí trực tiếp.
7. Có thể đổi chu kỳ cập nhật và danh sách thiết bị đồng bộ sau khi cài đặt mà không cần xóa integration.
8. Chỉ đăng nhập **một lần duy nhất** lúc thiết lập — các lần cập nhật sau chỉ lấy danh sách thiết bị + geocode vị trí, không tốn thêm lượt đăng nhập.
9. Số lần **dừng xe / tắt mở máy / vượt tốc độ** lấy từ báo cáo tổng hợp trong ngày (00:00 → 23:59) của hệ thống Toàn Thắng — số liệu chính xác, không còn luôn báo về 0 như API chi tiết cũ.
10. Bỏ qua việc gọi lại API tra địa chỉ (geocode) nếu vị trí xe chưa thay đổi so với lần cập nhật trước, giảm số lượng request không cần thiết.

### Sensors được tạo

Entity ID có dạng `sensor.{id_thiet_bi}_{key}` (viết thường).

| Sensor | Ý nghĩa | Đơn vị |
|---|---|---|
| `run_mile` | Quãng đường xe đã đi trong ngày (reset mỗi ngày) | km |
| `vehicle_status` | Trạng thái văn bản của xe (VD: "Dừng 07h21' 58\"") ★ | — |
| `latest_update` | Thời điểm Home Assistant lấy dữ liệu thành công gần nhất | — |
| `speed` | Tốc độ tức thời | km/h |
| `engine_status` | Trạng thái động cơ, lấy nguyên văn bản từ API (VD: "Tắt máy") ★ | — |
| `relay_status` | Trạng thái relay ngắt/mở động cơ từ xa ("Bật" / "Tắt") ★ | — |
| `power_supply` | Điện áp nguồn cấp cho thiết bị, giữ 2 chữ số thập phân (VD: 11.55) | V |
| `device_time` | Thời điểm thiết bị GPS gửi dữ liệu lần cuối (khác với `latest_update`, là thời điểm HA lấy dữ liệu) | — |
| `engine_off_count` | Số lần bật/tắt máy trong ngày (báo cáo tổng hợp) | — |
| `continuous_run_time` | Thời gian chạy liên tục | — |
| `stop_count` | Số lần dừng xe trong ngày (báo cáo tổng hợp) | — |
| `speed_violation_count` | Số lần vượt tốc độ trong ngày (báo cáo tổng hợp) | — |
| `status_color` | Màu trạng thái do hệ thống Toàn Thắng gán cho xe | — |

> ★ Sensor có **attributes mở rộng** — xem chi tiết bên dưới.

### Attributes mở rộng

**`vehicle_status`**: `status_code` (0 = dừng, 1 = đang di chuyển — sensor cũng tự đổi icon `mdi:car`/`mdi:car-off` theo giá trị này), `time_stop` (thời gian đã dừng tại vị trí hiện tại).

**`engine_status`**: `engine_on` (0 = tắt, 1 = đang mở — sensor cũng tự đổi icon `mdi:engine`/`mdi:engine-off` theo giá trị này).

**`relay_status`**: `relay_code` (0 = tắt, 1 = bật — sensor cũng tự đổi icon `mdi:electric-switch`/`mdi:electric-switch-closed` theo giá trị này). Relay này dùng để bật/tắt động cơ từ xa (chống trộm).

### Entity vị trí (device_tracker)

Mỗi thiết bị được chọn có thêm một entity `device_tracker.{id_thiet_bi}_location`, lấy tọa độ trực tiếp từ GPS (`source_type: gps`) — dùng được để tạo zone, trigger automation khi xe ra/vào khu vực. Attribute `address` chứa địa chỉ đã được geocode sẵn từ tọa độ đó.

## Yêu cầu trước khi cài đặt

### Tài khoản trên gps.toanthangjsc.vn

Đăng nhập thử tại [gps.toanthangjsc.vn](https://gps.toanthangjsc.vn) để chắc chắn tài khoản còn hoạt động và biết được danh sách thiết bị (biển số) cần theo dõi. Cần có:
- **Tên đăng nhập** (số điện thoại đăng ký).
- **Mật khẩu** tài khoản đã đăng ký.

## Cài đặt

### Cách 1: Thêm nhanh qua HACS (khuyến nghị)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=mkbyme&repository=ha-toanthanggps-com&category=integration)

Sau khi tải xong, **khởi động lại Home Assistant**, rồi tiến hành [Thiết lập](#thiết-lập) phía dưới.

---

Hoặc thêm thủ công:
> HACS > Integrations > ⋮ > Custom repositories > `https://github.com/mkbyme/ha-toanthanggps-com` > Category: Integration

### Cách 2: Cài đặt thủ công qua Samba / SFTP

1. Tải phiên bản mới nhất từ [GitHub Releases](https://github.com/mkbyme/ha-toanthanggps-com/releases).
2. Sao chép thư mục `custom_components/toanthang_gps` vào thư mục `custom_components` của Home Assistant.

    ```
    └── configuration.yaml
    └── custom_components
        └── toanthang_gps
            └── __init__.py
            └── sensor.py
            └── device_tracker.py
            └── toanthang_gps.py
            └── config_flow.py
            └── const.py
            └── types.py
            └── manifest.json
            └── ...
    ```

3. Khởi động lại Home Assistant.

## Thiết lập

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=toanthang_gps)

Hoặc tìm thủ công: **Settings > Devices & Services > Add Integration** → tìm `Toàn Thắng GPS`.

**Bước 1 — Đăng nhập:**
- **Tên đăng nhập**: số điện thoại đăng ký trên gps.toanthangjsc.vn
- **Mật khẩu**: mật khẩu tài khoản GPS
- **Chu kỳ cập nhật dữ liệu**: số phút giữa các lần lấy dữ liệu (1–240, mặc định 5)

**Bước 2 — Chọn thiết bị:** danh sách xe (biển số + mã thiết bị) lấy về từ tài khoản, mặc định chọn hết, có thể bỏ bớt xe không cần theo dõi.

Sau khi xác nhận, mỗi thiết bị được chọn sẽ xuất hiện như một Device riêng trong phần Devices, gồm entity vị trí và các sensor ở trên.

### Thay đổi chu kỳ cập nhật / danh sách thiết bị sau khi cài đặt

Vào **Settings → Devices & Services → Toàn Thắng GPS → Configure** để chỉnh lại chu kỳ cập nhật hoặc thêm/bớt thiết bị đồng bộ mà không cần xóa và cài lại integration.

[hacs]: https://github.com/custom-components/hacs
[hacs-badge]: https://img.shields.io/badge/HACS-custom-0468BF.svg?style=for-the-badge
[hacs-repo]: https://github.com/mkbyme/ha-toanthanggps-com
[maintenance-badge]: https://img.shields.io/badge/maintainer-%40mkbyme-F2994B?style=for-the-badge
[maintenance]: https://github.com/mkbyme
