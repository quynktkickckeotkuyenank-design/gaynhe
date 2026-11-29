# FILE_GUIDE — muốn sửa gì thì mở file nào
(Trong admin có trang **Bản đồ quản lý** `/admin/map` — bấm để mở từng phần.)

| Muốn sửa | File |
|---|---|
| Giao diện (màu, font, bo tròn) | `static/css/style.css` |
| Khung trang khách (header, footer, nút Zalo) | `templates/customer/base.html` |
| Trang chủ / danh mục / sản phẩm / giỏ / xác nhận / QR / tra cứu | `templates/customer/*.html` |
| Giao diện admin | `templates/admin/*.html` |
| **Công thức giá & tiền cân** (x120%, 4k, 33k/kg, làm tròn) | `services/pricing.py` (hệ số 1.2 chỉnh ở Admin > Cài đặt) |
| Tỉ giá, tiền/kg, phí mặc định, rule mua hàng, social (thêm TikTok), ngân hàng | Admin > Cài đặt (lưu trong database) |
| Thêm danh mục | Admin > Danh mục (hoặc gõ "phân loại mới" khi thêm sản phẩm) |
| Tạo đơn, trạng thái, hủy đơn, chống đơn trùng | `services/orders.py` |
| Báo cáo KPI/doanh thu/lợi nhuận/cân | `services/reports.py` + `templates/admin/dash.html` |
| Đường đi của khách (giỏ, đặt hàng, tra cứu) | `routes/customer.py` |
| Chức năng admin (đơn, sản phẩm, ảnh, review) | `routes/admin.py` |
| Thêm phương thức thanh toán | thêm file trong `integrations/`, gọi ở `routes/webhook.py` |
| Đổi đơn vị vận chuyển | `integrations/spx.py` (hoặc thêm file mới cạnh nó) |
| VietQR | `integrations/vietqr.py` |
| SePay | `integrations/sepay.py` + `routes/webhook.py` |
| Bảng dữ liệu | `db.py` (xem DATABASE.md) |
| Web cũ (HTML thuần) | `legacy_static/` (chỉ để tham khảo, web không dùng) |

## Bổ sung (tìm kiếm, màu/size, review, nội dung chuyển khoản)
| Muốn sửa | File |
|---|---|
| Font chữ | `templates/customer/base.html` + `templates/admin/base.html` (dòng `<link>` Google Fonts) và cuối `static/css/style.css` (`--fh`, `--fb`) |
| Popup "Lưu ý mua hàng" (rule) | `templates/customer/base.html` (khung) + `static/js/shop.js` (cách hiện/tắt); nội dung rule: Admin > Cài đặt |
| Dòng "Nếu có thắc mắc cần tư vấn…" dưới sản phẩm | `templates/customer/_hint.html` |
| Thanh tìm kiếm / cách tìm | giao diện: `base.html`; thuật toán (bỏ dấu, từ khóa): `services/search.py`; trang kết quả: `templates/customer/search.html` |
| Màu, size, tồn kho theo biến thể | admin: `routes/admin.py` (colors, variants) + `templates/admin/product.html`; khách: `services/variants.py` + `static/js/shop.js` (khối "Chọn màu / size") |
| Review của khách, điều kiện được đánh giá | `routes/customer.py` (hàm review); quản lý: `routes/admin.py` (reviews) + `templates/admin/reviews.html` |
| Mã đơn tăng dần + nội dung chuyển khoản TENKH_SDT_MADON | `services/orders.py` (create_order, transfer_content) |
| Trang thanh toán, nút sao chép, gửi bill | `templates/customer/pay.html` + `routes/customer.py` (pay, pay_bill) |
| Lưu ảnh (review, bill, màu) | `services/uploads.py` |
| Bảng size (quần áo, nón, giày, tùy chỉnh), mẫu bảng size | dữ liệu/kiểm tra: `services/sizechart.py` (cả các mẫu khởi tạo `PRESETS`); trình sửa của admin: `static/js/sizechart.js` + khối "Bảng size" trong `templates/admin/product.html`; route: `routes/admin.py` (sizechart_save); popup khách: `templates/customer/product.html` + `static/js/shop.js` |
| Hoạt ảnh tích xanh + sao khi thanh toán / bấm "Mình đã chuyển khoản" | khung: `templates/customer/_success.html`; chuyển động: cuối `static/css/style.css` (mục "Hoạt ảnh tích xanh"); logic trạng thái: `templates/customer/pay.html` + `routes/customer.py` (pay_claim) |
| Xóa đơn hàng (một đơn / nhiều đơn), quy tắc đơn nào được xóa | `services/orders.py` (deletable, delete_order) + `routes/admin.py` (order_delete, orders_bulk) + nút trong `templates/admin/orders.html`, `order.html` |
| Giá riêng theo size (giá gốc / giá riêng / +cộng thêm) | tính giá: `services/variants.py` (size_price, price_range); admin nhập: `routes/admin.py` (size_prices) + khối "Giá theo từng size" trong `templates/admin/product.html`; giá nhảy khi khách đổi size: `static/js/shop.js` (khối "Chọn màu / size"); giỏ/đơn dùng giá này ở `routes/customer.py` (cart_lines) và `services/orders.py` |
