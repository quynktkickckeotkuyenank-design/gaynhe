# WORKFLOW
1. Khách chọn hàng → Thêm vào giỏ (không nhảy trang) → mở giỏ → nhập thông tin → trang xác nhận → "Xác nhận & thanh toán".
2. Hệ thống tạo mã đơn (NPxxxxx), lưu database, hiện QR VietQR đúng tiền, nội dung chuyển khoản = mã đơn. Trang hiện **Đang chờ thanh toán**.
3. Tiền về: SePay gọi `/webhook/sepay` (đã đặt API key) → tự đánh dấu đã thanh toán → trang khách hiện dấu tích xanh + "Đơn đang chờ xác nhận". Chưa có SePay: bạn kiểm tra BIDV rồi bấm **Xác nhận đã nhận tiền** trong đơn.
4. Admin: xác nhận → nhập cân thực tế (nếu có) → Xuất đơn SPX (hoặc nhập mã vận đơn thủ công) → cập nhật trạng thái → Giao thành công.
5. Khách vào **Tra cứu đơn hàng**: mã đơn (hoặc mã SPX) + số điện thoại để xem trạng thái và lịch sử.
6. Dashboard: doanh thu/lợi nhuận chỉ tính đơn đã thanh toán và không hủy.
Giá bán dự kiến = giá nhập (tệ x tỉ giá) x 1.2 (làm tròn lên nghìn) + tiền cân. Hệ số chỉnh ở Admin > Cài đặt. Cân > 0: kg x 33.000 làm tròn lên nghìn; cân = 0: phí mặc định 4.000đ.

## Bổ sung
- Mã đơn là số thứ tự tăng dần (000125). Nội dung chuyển khoản tự tạo: TENKH_SDT_MADON (vd NGUYENVANA_0901234567_000125), lưu trong database, khớp với QR. Chỉ để đối chiếu, vẫn phải kiểm tra tiền thật (hoặc SePay) mới chuyển sang đã thanh toán.
- Trang thanh toán chỉ mở được trên trình duyệt đã đặt đơn, hoặc sau khi tra cứu đúng mã đơn + SĐT (vì nội dung CK có tên và SĐT).
- Đánh giá: khách nhập mã đơn + SĐT; chỉ nhận khi đơn đã hoàn thành, đúng sản phẩm đã mua, 1 lần/đơn/sản phẩm.
- Sản phẩm IN STOCK: màu/size hết tồn kho thì không chọn mua được. PRE-ORDER không giới hạn theo tồn kho.
