# DATABASE (SQLite: database/noopishop.db, khai báo ở db.py)
settings(key,value) · categories · products(giá tệ, cost, kg, ship_fee, price, tồn, kind, mô tả) · product_images(sort) · reviews · orders(mã, khách, tổng, status, pay_status, cân thực tế, mã SPX, done, idem_key) · order_items(chụp lại giá/vốn/cân lúc đặt) · order_events(lịch sử) · pay_tx(chống xử lý lặp giao dịch) · expenses(chi phí khác).
Thêm cột mới: sửa `SCHEMA` ở db.py (bảng mới dùng IF NOT EXISTS) hoặc `ALTER TABLE` bằng tay sau khi `python backup.py`.
