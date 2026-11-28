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
