"""Tạo đơn, trạng thái, thanh toán, hủy đơn."""
import random, re, string
from collections import OrderedDict

STATUS = OrderedDict([("cho_xac_nhan", "Chờ xác nhận"), ("da_xac_nhan", "Đã xác nhận"), ("cho_lay_hang", "Chờ lấy hàng"), ("da_lay_hang", "Đã lấy hàng"),
    ("dang_van_chuyen", "Đang vận chuyển"), ("dang_giao", "Đang giao"), ("giao_thanh_cong", "Giao thành công"), ("giao_that_bai", "Giao thất bại"),
    ("da_hoan", "Đã hoàn hàng"), ("da_huy", "Đã hủy")])
SHIPPING = ("cho_lay_hang", "da_lay_hang", "dang_van_chuyen", "dang_giao")

def norm_phone(p):
    return re.sub(r"\D", "", p or "")

def log(db, code, text):
    db.execute("INSERT INTO order_events(order_code,at,text) VALUES(?,datetime('now','localtime'),?)", (code, text))

def new_code(db):
    while True:
        c = "NP" + "".join(random.choices(string.ascii_uppercase + string.digits, k=5))
        if not db.execute("SELECT 1 FROM orders WHERE code=?", (c,)).fetchone():
            return c

def create_order(db, lines, info, idem):
    """lines = [(product_row, qty)]. Bấm nhiều lần (cùng idem) chỉ ra 1 đơn."""
    ex = db.execute("SELECT code FROM orders WHERE idem_key=?", (idem,)).fetchone()
    if ex:
        return ex["code"]
    for p, q in lines:
        if p["kind"] == "IN STOCK" and p["stock"] < q:
            raise ValueError(f"'{p['name']}' chỉ còn {p['stock']} cái")
    code = new_code(db)
    total = sum(p["price"] * q for p, q in lines)
    db.execute("INSERT INTO orders(code,name,phone,address,new_address,note,total,idem_key) VALUES(?,?,?,?,?,?,?,?)",
               (code, info["name"], info["phone"], info["address"], info["new_address"], info["note"], total, idem))
    for p, q in lines:  # chụp lại giá/vốn/cân tại thời điểm đặt
        db.execute("INSERT INTO order_items(order_code,product_id,name,qty,price,cost,ship_fee,kind) VALUES(?,?,?,?,?,?,?,?)",
                   (code, p["id"], p["name"], q, p["price"], p["cost"], p["ship_fee"], p["kind"]))
        if p["kind"] == "IN STOCK":
            db.execute("UPDATE products SET stock=stock-? WHERE id=?", (q, p["id"]))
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
        db.execute("UPDATE products SET stock=stock+? WHERE id=?", (i["qty"], i["product_id"]))
    set_status(db, code, "da_huy")
