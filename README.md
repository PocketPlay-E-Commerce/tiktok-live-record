# TikTok Live Recorder

Ghi lại nhiều phiên TikTok live cùng lúc, điều khiển bằng giao diện web chạy ngay trên máy của bạn. Không cần đăng nhập TikTok.

## Yêu cầu

- Windows 10 hoặc 11
- Python 3.10 trở lên ([python.org](https://www.python.org/downloads/)). Khi cài, nhớ tích **Add python.exe to PATH**.

`yt-dlp` và `ffmpeg` sẽ được `record.bat` tự cài nếu máy chưa có.

## Cài đặt và chạy

1. Tải mã nguồn: bấm **Code > Download ZIP** rồi giải nén, hoặc:

   ```
   git clone https://github.com/PocketPlay-E-Commerce/tiktok-live-record.git
   ```

2. Bấm đúp **`record.bat`**.
3. Nếu cửa sổ báo vừa cài `ffmpeg`, hãy đóng lại rồi bấm đúp `record.bat` lần nữa.
4. Trình duyệt tự mở `http://127.0.0.1:8765`.

## Sử dụng

1. Nhập username (`ten_user` hoặc `@ten_user`) hoặc dán link live, rồi bấm **Thêm**.
2. Ứng dụng tự kiểm tra mỗi 60 giây và bắt đầu ghi khi người đó lên live.
3. Bấm **Xóa** để dừng ghi và bỏ theo dõi. Video đã ghi vẫn còn.
4. Bấm **Mở thư mục video** để xem các file.

Danh sách theo dõi được lưu trong `users.txt`, lần sau mở lên sẽ tự theo dõi tiếp.

| Trạng thái | Ý nghĩa |
|---|---|
| Đang kiểm tra... | Đang xem người đó có live không |
| ● Đang ghi - X MB | Đang ghi, kèm dung lượng hiện tại |
| Chưa live | Sẽ kiểm tra lại sau 60 giây |
| Đã ghi xong | Phiên live đã kết thúc và được lưu |
| Lỗi: ... | Xem mục [Xử lý lỗi](#xử-lý-lỗi) |

Video nằm trong `recordings/<username>/`, tên file là ngày giờ bắt đầu ghi. Nếu trình phát mặc định không mở được, hãy dùng [VLC](https://www.videolan.org/).

## Lưu ý

- **Giữ cửa sổ dòng lệnh luôn mở** (có thể thu nhỏ). Đóng cửa sổ này sẽ dừng toàn bộ việc ghi. Đóng tab trình duyệt thì vẫn ghi tiếp.
- **Đừng để máy sleep** trong lúc theo dõi.
- **Dung lượng:** ước chừng 0,5–1,5 GB mỗi giờ cho mỗi phiên. Khi ổ còn dưới 5 GB, trang web sẽ cảnh báo (cần để tab mở). Ứng dụng không tự dừng ghi.
- **Mất đoạn:** nếu rớt mạng hoặc live bị ngắt, có thể mất khoảng 1 phút trước khi ghi lại.
- **Số lượng:** nên theo dõi dưới vài chục người để tránh bị TikTok chặn IP tạm thời.
- Trang web chỉ truy cập được từ chính máy đang chạy.

## Xử lý lỗi

- **Trạng thái "Lỗi: ..."**: TikTok thường xuyên thay đổi, hãy cập nhật `yt-dlp` trước:

  ```
  python -m pip install -U "yt-dlp[default,curl-cffi]"
  ```

  Chi tiết lỗi nằm trong `recordings/<username>/log.txt`.
- **Báo "Port 8765 đang bận"**: ứng dụng có thể đã chạy sẵn. Nếu chương trình khác đang dùng cổng này, đổi `PORT` trong `record.py`.

## Tùy chỉnh

Sửa các giá trị ở đầu file `record.py`, sau đó khởi động lại:

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `POLL` | 60 | Số giây giữa hai lần kiểm tra |
| `LOW_GB` | 5 | Ngưỡng cảnh báo ổ đĩa (GB) |
| `PORT` | 8765 | Cổng của giao diện web |

## Pháp lý

Việc tải tự động có thể trái với điều khoản của TikTok. Không đăng lại video của người khác khi chưa được họ cho phép.
