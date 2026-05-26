# Smart Home IoT

Dự án mô phỏng hệ thống nhà thông minh dùng ESP32, cảm biến môi trường và dashboard web. Phiên bản này được nâng cấp theo hướng đồ án: có thu thập dữ liệu, điều khiển thiết bị, luật tự động, cảnh báo an toàn, lịch sử đo và giao diện demo.

## Tính năng chính

- ESP32 đọc DHT11, MQ2 và cảm biến lửa.
- Gửi telemetry về Flask API theo chu kỳ.
- Backend lưu trạng thái mới nhất, lịch sử gần đây, luật cảnh báo và danh sách cảnh báo.
- Frontend hiển thị dashboard thời gian thực, biểu đồ, lịch sử, cảnh báo và điều khiển đèn/quạt/còi.
- ESP32 lấy lệnh điều khiển từ backend qua API.
- Chế độ tự động bật quạt khi nhiệt độ cao hoặc phát hiện gas.
- Có endpoint tạo dữ liệu demo khi chưa cắm phần cứng.

## Kiến trúc

```text
ESP32 + Sensors
  | HTTP POST /api/telemetry
  | HTTP GET  /api/devices/<deviceId>/commands
  v
Flask Backend
  | /api/dashboard
  | /api/rules
  | /api/alerts
  v
Web Dashboard
```

## Phần cứng đề xuất

| Thiết bị | Chân ESP32 |
| --- | --- |
| DHT11 data | GPIO 16 |
| MQ2 AO | GPIO 34 |
| MQ2 DO | GPIO 5 |
| Flame DO | GPIO 35 |
| Buzzer | GPIO 18 |
| Relay đèn | GPIO 19 |
| Relay quạt | GPIO 23 |

Nếu module relay hoặc buzzer kích mức LOW, đổi `BUZZER_ACTIVE_LOW` hoặc `RELAY_ACTIVE_LOW` trong [include/config.h](include/config.h).

## Chạy backend

```bash
cd smart-home-be
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python server.py
```

Backend mặc định chạy tại:

```text
http://localhost:3000
```

## Chạy frontend

Mở [smart-home-fe/index.html](smart-home-fe/index.html) bằng trình duyệt. Nếu backend chạy trên máy khác, nhập lại địa chỉ API ở góc phải dashboard, ví dụ:

```text
http://192.168.0.104:3000
```

## Nạp firmware ESP32

1. Sửa WiFi và IP backend trong [include/config.h](include/config.h).
2. Kiểm tra `upload_port` trong [platformio.ini](platformio.ini).
3. Cắm ESP32 và nạp bằng PlatformIO.

```bash
pio run -t upload
pio device monitor
```

## API quan trọng

| Method | Endpoint | Mục đích |
| --- | --- | --- |
| GET | `/health` | Kiểm tra backend |
| POST | `/api/telemetry` | ESP32 gửi dữ liệu cảm biến |
| GET | `/api/telemetry/latest` | Lấy dữ liệu mới nhất |
| GET | `/api/telemetry/history` | Lấy lịch sử đo |
| GET | `/api/dashboard` | Lấy toàn bộ dữ liệu cho dashboard |
| GET/PUT | `/api/devices/<deviceId>/commands` | Đọc/cập nhật lệnh điều khiển |
| GET/PUT | `/api/rules` | Đọc/cập nhật ngưỡng cảnh báo |
| GET | `/api/alerts` | Lấy cảnh báo |
| POST | `/api/demo/sample` | Tạo dữ liệu demo |

Ví dụ tạo dữ liệu demo:

```bash
curl -X POST http://localhost:3000/api/demo/sample ^
  -H "Content-Type: application/json" ^
  -d "{\"scenario\":\"gas\"}"
```

## Kịch bản demo đồ án

1. Mở backend và dashboard.
2. Bấm `Mẫu thường` để xác nhận trạng thái an toàn.
3. Bấm `Mẫu nóng`, `Mẫu gas` hoặc `Mẫu lửa` để trình bày cơ chế cảnh báo.
4. Bật/tắt đèn, quạt và chế độ tự động trên dashboard.
5. Nạp ESP32 thật, quan sát telemetry và lệnh điều khiển chạy qua HTTP.

## Hướng phát triển tiếp theo

- Lưu lịch sử vào SQLite hoặc MongoDB thay vì RAM.
- Đăng nhập người dùng và phân quyền quản trị.
- Gửi thông báo qua email, Telegram hoặc Firebase Cloud Messaging.
- Thêm MQTT để giảm độ trễ và phù hợp triển khai nhiều thiết bị.
- Thêm cảm biến PIR, servo cửa, màn hình LCD/OLED và app mobile.
