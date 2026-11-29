"""Tạo đơn, mã đơn tăng dần, nội dung chuyển khoản, trạng thái, thanh toán, hủy đơn."""
import re, sqlite3
from services.uploads import drop_file
from collections import OrderedDict
from services.search import norm

STATUS = OrderedDict([("cho_xac_nhan", "Chờ xác nhận"), ("da_xac_nhan", "Đã xác nhận"), ("cho_lay_hang", "Chờ lấy hàng"), ("da_lay_hang", "Đã lấy hàng"),
    ("dang_van_chuyen", "Đang vận chuyển"), ("dang_giao", "Đang giao"), ("giao_thanh_cong", "Giao thành công"), ("giao_that_bai", "Giao thất bại"),
    ("da_hoan", "Đã hoàn hàng"), ("da_huy", "Đã hủy")])
SHIPPING = ("cho_lay_hang", "da_lay_hang", "dang_van_chuyen", "dang_giao")

def norm_phone(p):
    return re.sub(r"\D", "", p or "")

def norm_code(q):
    q = (q or "").strip().upper()
    return q.zfill(6) if q.isdigit() and len(q) <= 6 else q

def transfer_content(name, phone, code):
    """TENKH_SDT_MADON — vd NGUYENVANA_0901234567_000125 (không dấu, tối đa 30 ký tự tên để vừa giới hạn QR)."""
    n = re.sub(r"[^A-Z]", "", norm(name).upper())[:30] or "KHACH"
    return f"{n}_{phone}_{code}"

def log(db, code, text):
    db.execute("INSERT INTO order_events(order_code,at,text) VALUES(?,datetime('now','localtime'),?)", (code, text))

def create_order(db, lines, info, idem):
    """lines = [dict(p, qty, color, size, vid, image, stock)]. Bấm nhiều lần (cùng idem) chỉ ra 1 đơn."""
    ex = db.execute("SELECT code FROM orders WHERE idem_key=?", (idem,)).fetchone()
    if ex:
        return ex["code"]
    for l in lines:
        if l["p"]["kind"] == "IN STOCK" and l["stock"] < l["qty"]:
            label = l["p"]["name"] + (f" ({l['color']} {l['size']})".replace("  ", " ") if l["color"] or l["size"] else "")
            raise ValueError(f"'{label}' chỉ còn {l['stock']} cái")
    total = sum(l["p"]["price"] * l["qty"] for l in lines)
    for _ in range(6):  # mã đơn = số thứ tự tăng dần, UNIQUE nên không bao giờ trùng
        last = db.execute("SELECT value FROM settings WHERE key='last_seq'").fetchone()  # nhớ số cuối đã dùng => xóa đơn rồi cũng KHÔNG bị dùng lại mã cũ
        seq = max(db.execute("SELECT COALESCE(MAX(seq),0) FROM orders").fetchone()[0], int(last["value"]) if last else 0) + 1
        code = f"{seq:06d}"
        try:
            db.execute("INSERT INTO orders(code,seq,name,phone,address,new_address,note,total,idem_key,transfer_content) VALUES(?,?,?,?,?,?,?,?,?,?)",
                       (code, seq, info["name"], info["phone"], info["address"], info["new_address"], info["note"], total, idem, transfer_content(info["name"], info["phone"], code)))
            db.execute("INSERT INTO settings(key,value) VALUES('last_seq',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (str(seq),))
            break
        except sqlite3.IntegrityError:
            db.rollback()
            ex = db.execute("SELECT code FROM orders WHERE idem_key=?", (idem,)).fetchone()
            if ex:
                return ex["code"]
    else:
        raise ValueError("Hệ thống đang bận, thử lại nha")
    for l in lines:  # chụp lại giá/vốn/cân/màu/size/ảnh tại thời điểm đặt
        p = l["p"]
        db.execute("INSERT INTO order_items(order_code,product_id,name,qty,price,cost,ship_fee,kind,variant_id,color,size,image) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                   (code, p["id"], p["name"], l["qty"], p["price"], p["cost"], p["ship_fee"], p["kind"], l["vid"], l["color"], l["size"], l["image"]))
        if p["kind"] == "IN STOCK":
            if l["vid"]:
                db.execute("UPDATE product_variants SET stock=stock-? WHERE id=?", (l["qty"], l["vid"]))
            else:
                db.execute("UPDATE products SET stock=stock-? WHERE id=?", (l["qty"], p["id"]))
    log(db, code, "Khách đặt hàng")
    db.commit()
    return code

def mark_paid(db, code, amount, note):
    db.execute("UPDATE orders SET pay_status='paid', paid_at=datetime('now','localtime'), paid_amount=? WHERE code=?", (amount, code))
    log(db, code, note)
    db.commit()

def set_status(db, code, status, who="Admin"):
    done = 1 if status == "giao_thanh_cong" else None
    db.execute("UPDATE orders SET status=?, done=COALESCE(?, done) WHERE code=?", (status, done, code))
    log(db, code, f"{who} cập nhật: {STATUS[status]}")
    db.commit()

def cancel(db, code):
    o = db.execute("SELECT status FROM orders WHERE code=?", (code,)).fetchone()
    if not o or o["status"] == "da_huy":
        return
    for i in db.execute("SELECT * FROM order_items WHERE order_code=? AND kind='IN STOCK'", (code,)):
        if i["variant_id"]:
            db.execute("UPDATE product_variants SET stock=stock+? WHERE id=?", (i["qty"], i["variant_id"]))
        else:
            db.execute("UPDATE products SET stock=stock+? WHERE id=?", (i["qty"], i["product_id"]))
    set_status(db, code, "da_huy")

def deletable(o):
    """Đơn nào được xóa: đã hủy / đã hoàn tất / hoàn hàng / giao thất bại / đơn chờ xác nhận mà CHƯA thanh toán. Đơn đã trả tiền và đang xử lý thì không."""
    if o["status"] in ("da_huy", "da_hoan", "giao_that_bai", "giao_thanh_cong"):
        return True, ""
    if o["status"] == "cho_xac_nhan" and o["pay_status"] != "paid":
        return True, ""
    return False, "Đơn đang xử lý hoặc đã thanh toán, hãy hoàn tất hoặc hủy đơn trước khi xóa"

def delete_order(db, code):
    """Xóa hẳn đơn + chi tiết + lịch sử + ảnh bill. Đơn chờ xác nhận chưa trả tiền thì hoàn lại tồn kho. Đánh giá của khách vẫn giữ."""
    o = db.execute("SELECT * FROM orders WHERE code=?", (code,)).fetchone()
    if not o or not deletable(o)[0]:
        return False
    if o["status"] == "cho_xac_nhan":
        cancel(db, code)  # hoàn tồn kho các mặt hàng IN STOCK
    db.execute("DELETE FROM order_items WHERE order_code=?", (code,)); db.execute("DELETE FROM order_events WHERE order_code=?", (code,)); db.execute("DELETE FROM orders WHERE code=?", (code,))
    db.commit(); drop_file(o["bill"])
    return True
