# PAYMENT_SETUP
**VietQR (đã dùng):** Admin > Cài đặt: mã ngân hàng (BIDV), số tài khoản, tên chủ tk. QR tự có đúng số tiền + mã đơn.
**SePay (để web tự biết tiền về):** đăng ký sepay.vn, liên kết tài khoản BIDV → Cấu hình **Webhook**: URL `https://<tên-miền>/webhook/sepay`, kiểu xác thực **API Key** → đặt cùng key đó vào biến môi trường `SEPAY_API_KEY` (xem DEPLOYMENT.md) → Reload. Web kiểm tra header `Authorization: Apikey <key>`, chỉ nhận giao dịch tiền VÀO, mỗi giao dịch xử lý 1 lần, tiền ≥ tổng đơn mới đánh dấu đã thanh toán.
**Chưa có SePay:** web không tự hiện "thành công"; bạn bấm xác nhận thủ công trong đơn.
Muốn thêm cổng khác: thêm file `integrations/<ten>.py`, thêm route trong `routes/webhook.py`.
