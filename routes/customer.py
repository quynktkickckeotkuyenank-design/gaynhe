"""Giao diện KHÁCH: trang chủ, sản phẩm, giỏ hàng, đặt hàng, thanh toán QR, tra cứu đơn."""
import re, time, uuid
from flask import Blueprint, render_template, request, session, redirect, url_for, flash, jsonify, abort
from db import get_db, setting
from integrations import vietqr
from services import orders as S

bp = Blueprint("customer", __name__)
COVER = "(SELECT filename FROM product_images WHERE product_id=p.id ORDER BY sort,id LIMIT 1) AS cover"

def cart_lines(db):
    lines = []
    for pid, q in session.get("cart", {}).items():
        p = db.execute(f"SELECT p.*, {COVER} FROM products p WHERE id=? AND active=1", (pid,)).fetchone()
        if p:
            lines.append((p, q))
    return lines

@bp.route("/")
def home():
    db = get_db(); cur = request.args.get("c", type=int)
    sql = f"SELECT p.*, {COVER} FROM products p WHERE active=1" + (" AND category_id=?" if cur else "") + " ORDER BY id DESC"
    cats = db.execute("SELECT * FROM categories WHERE hidden=0 ORDER BY name").fetchall()
    head = ["Hàng PRE-ORDER về trong 10–17 ngày nha.", "Mua số lượng lớn vui lòng inbox riêng để nhận giá ưu đãi."]
    rules = head + [r for r in setting("rules").splitlines() if r.strip()]
    return render_template("customer/home.html", products=db.execute(sql, (cur,) if cur else ()).fetchall(), cats=cats, cur=cur, rules=rules)

@bp.route("/p/<int:pid>")
def product(pid):
    db = get_db()
    p = db.execute("SELECT p.*, c.name AS cat FROM products p LEFT JOIN categories c ON c.id=p.category_id WHERE p.id=? AND p.active=1", (pid,)).fetchone() or abort(404)
    imgs = db.execute("SELECT filename FROM product_images WHERE product_id=? ORDER BY sort,id", (pid,)).fetchall()
    revs = db.execute("SELECT * FROM reviews WHERE product_id=? ORDER BY id DESC", (pid,)).fetchall()
    return render_template("customer/product.html", p=p, imgs=imgs, revs=revs)

@bp.route("/cart")
def cart():
    db = get_db(); lines = cart_lines(db)
    return render_template("customer/cart.html", lines=lines, total=sum(p["price"] * q for p, q in lines), f=session.get("checkout", {}))

@bp.route("/cart/add", methods=["POST"])
def cart_add():  # chỉ thêm vào giỏ, KHÔNG chuyển trang
    pid, q = request.form.get("pid", type=int), max(1, min(request.form.get("qty", 1, type=int), 99))
    if pid and get_db().execute("SELECT 1 FROM products WHERE id=? AND active=1", (pid,)).fetchone():
        c = session.setdefault("cart", {}); c[str(pid)] = c.get(str(pid), 0) + q; session.modified = True
        flash("Đã thêm vào giỏ hàng")
    return redirect(request.referrer or url_for("customer.home"))

@bp.route("/cart/update", methods=["POST"])
def cart_update():
    c = {}
    for k, v in request.form.items():
        if k.startswith("q_") and v.isdigit() and int(v) > 0:
            c[k[2:]] = min(int(v), 99)
    session["cart"] = c
    return redirect(url_for("customer.cart"))

@bp.route("/cart/remove/<pid>", methods=["POST"])
def cart_remove(pid):
    session.get("cart", {}).pop(pid, None); session.modified = True
    return redirect(url_for("customer.cart"))

@bp.route("/checkout/confirm", methods=["POST"])
def checkout_confirm():
    db = get_db(); lines = cart_lines(db)
    f = {k: request.form.get(k, "").strip()[:300] for k in ("name", "phone", "address", "new_address", "note")}
    f["phone"] = S.norm_phone(f["phone"])
    session["checkout"] = f; session.pop("last_order", None)
    if not lines:
        flash("Giỏ hàng đang trống"); return redirect(url_for("customer.cart"))
    if not f["name"] or not re.fullmatch(r"0\d{9}", f["phone"]) or not f["address"]:
        flash("Nhập đủ họ tên, số điện thoại (10 số) và địa chỉ nha"); return redirect(url_for("customer.cart"))
    session["idem"] = session.get("idem") or uuid.uuid4().hex
    return render_template("customer/confirm.html", lines=lines, total=sum(p["price"] * q for p, q in lines), f=f)

@bp.route("/checkout/place", methods=["POST"])
def checkout_place():
    db = get_db(); lines = cart_lines(db); f = session.get("checkout"); idem = session.get("idem")
    if not f or not idem:  # bấm lần 2: đưa về đúng đơn vừa tạo, không tạo đơn trùng
        lo = session.get("last_order")
        return redirect(url_for("customer.pay", code=lo) if lo else url_for("customer.cart"))
    if not lines and not db.execute("SELECT 1 FROM orders WHERE idem_key=?", (idem,)).fetchone():
        return redirect(url_for("customer.cart"))
    try:
        code = S.create_order(db, lines, f, idem)
    except ValueError as e:
        flash(str(e)); return redirect(url_for("customer.cart"))
    session["cart"] = {}; session["last_order"] = code; session.pop("idem", None); session.pop("checkout", None)
    return redirect(url_for("customer.pay", code=code))

@bp.route("/pay/<code>")
def pay(code):
    o = get_db().execute("SELECT code,total,pay_status,status,paid_amount FROM orders WHERE code=?", (code,)).fetchone() or abort(404)
    qr = vietqr.qr_url(setting("bank_bin"), setting("bank_account"), setting("bank_owner"), o["total"], o["code"])
    return render_template("customer/pay.html", o=o, qr=qr, bank=dict(name=setting("bank_name_short"), acc=setting("bank_account"), owner=setting("bank_owner")))

@bp.route("/pay/<code>/status")
def pay_status(code):
    o = get_db().execute("SELECT pay_status FROM orders WHERE code=?", (code,)).fetchone()
    return jsonify(paid=bool(o and o["pay_status"] == "paid"))

_hits = {}
@bp.route("/tra-cuu", methods=["GET", "POST"])
def track():
    res, msg = None, ""
    if request.method == "POST":
        ip, now = request.remote_addr, time.time()
        _hits[ip] = [t for t in _hits.get(ip, []) if now - t < 600] + [now]
        q, phone = request.form.get("q", "").strip().upper(), S.norm_phone(request.form.get("phone"))
        db = get_db()
        o = None if len(_hits[ip]) > 10 else db.execute("SELECT * FROM orders WHERE (code=? OR UPPER(spx_code)=?) AND phone=?", (q, q, phone)).fetchone()
        if len(_hits[ip]) > 10:
            msg = "Bạn thử quá nhiều lần, đợi vài phút nha"
        elif not o:
            msg = "Không tìm thấy đơn, kiểm tra lại mã đơn và số điện thoại nha"  # cố ý không nói sai mã hay sai SĐT
        else:
            res = dict(o=o, lines=db.execute("SELECT * FROM order_items WHERE order_code=?", (o["code"],)).fetchall(),
                       events=db.execute("SELECT * FROM order_events WHERE order_code=? ORDER BY id DESC", (o["code"],)).fetchall(), status=S.STATUS[o["status"]])
    return render_template("customer/track.html", res=res, msg=msg)
