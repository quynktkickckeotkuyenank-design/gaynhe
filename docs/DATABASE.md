# DATABASE (SQLite: database/noopishop.db, khai báo ở db.py)
settings(key,value) · categories · products(giá tệ, cost, kg, ship_fee, price, tồn, kind, mô tả) · product_images(sort) · reviews · orders(mã, khách, tổng, status, pay_status, cân thực tế, mã SPX, done, idem_key) · order_items(chụp lại giá/vốn/cân lúc đặt) · order_events(lịch sử) · pay_tx(chống xử lý lặp giao dịch) · expenses(chi phí khác).
Thêm cột mới: sửa `SCHEMA` ở db.py (bảng mới dùng IF NOT EXISTS) hoặc `ALTER TABLE` bằng tay sau khi `python backup.py`.

## Bảng/cột thêm ở bản này
product_colors(tên màu, mã HEX, ảnh) · product_variants(màu, size, tồn kho — mỗi dòng 1 tổ hợp) · products.keywords · orders.seq/transfer_content/bill · order_items.variant_id/color/size/image · reviews.rating/order_code/hidden/verified.
Database cũ tự được thêm cột khi khởi động và **tự sao lưu trước** vào `database/backups/truoc-nang-cap-*.db`.
products.size_chart (JSON bảng size riêng từng sản phẩm) · size_templates(name, data) — mẫu để chép sang sản phẩm khác (chép, không liên kết).
product_size_prices(product_id, size, price, delta) — giá riêng theo size của TỪNG sản phẩm: price = giá bán riêng, delta = cộng thêm so với giá gốc, không có dòng = dùng giá gốc. order_items.price luôn là đơn giá lúc đặt (đã theo size).
