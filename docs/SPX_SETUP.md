# SPX_SETUP
Hiện: chưa có API SPX → web KHÔNG tạo mã/ trạng thái giả. Admin nhập mã vận đơn thủ công và đổi trạng thái tay trong từng đơn; khách thấy "chưa đồng bộ tự động".
Khi được SPX cấp API: đặt `SPX_PARTNER_ID`, `SPX_SECRET` (DEPLOYMENT.md), mở `integrations/spx.py`, viết thân hàm `create_shipment` (đã có sẵn `payload_for` gom đủ dữ liệu: người nhận, SĐT, địa chỉ, sản phẩm, cân, COD, ghi chú) và trả về mã vận đơn. Nút "Xuất đơn SPX" trong admin sẽ chạy hàm này; chỉ cần thêm đoạn lưu mã vào đơn ở `routes/admin.py` (nhánh `spx_export`).
