"""Giao diện KHÁCH: trang chủ, tìm kiếm, sản phẩm (màu/size), giỏ hàng, đặt hàng, thanh toán QR, review, tra cứu đơn."""
import re, time, uuid
from flask import Blueprint, render_template, request, session, redirect, url_for, flash, jsonify, abort
from db import get_db, setting
from integrations import vietqr
from services import orders as S, variants as V, sizechart
from services.search import COVER, search, decorate, avail
from services.uploads import save_image, drop_file

bp = Blueprint("customer", __name__)
_hits, _rev_hits = {}, {}

def upload_url(f):
    return url_for("static", filename="uploads/" + f)

def parse_key(key):
    return (key.split("|", 2) + ["", ""])[:3]

def cart_lines(db):
    lines = []
    for key, q in list(session.get("cart", {}).items()):
        pid, color, size = parse_key(key)
        p = db.execute(f"SELECT p.*, {COVER} FROM products p WHERE id=? AND active=1", (pid,)).fetchone()
        if not p:
            continue
        v = None
        if V.has(db, p["id"]):
            v = V.find(db, p["id"], color, size)
            if not v:
                continue  # biến thể đã bị admin xóa
        img = (V.color_image(db, p["id"], color) if color else None) or p["cover"]
        lines.append(dict(key=key, p=p, qty=q, color=color, size=size, vid=v["id"] if v else None, image=img, stock=v["stock"] if v else p["stock"], unit=V.size_price(db, p, size if v else "")))
    return lines

def total_of(lines):
    return sum(l["unit"] * l["qty"] for l in lines)

def mine(code):
    return code in session.get("my_orders", [])

def remember(code):
    s = session.setdefault("my_orders", [])
    if code not in s:
        s.append(code); del s[:-20]; session.modified = True

@bp.route("/")
def home():
    db = get_db(); cur = request.args.get("c", type=int)
    sql = f"SELECT p.*, {COVER} FROM products p WHERE active=1" + (" AND category_id=?" if cur else "") + " ORDER BY id DESC"
    prods = db.execute(sql, (cur,) if cur else ()).fetchall(); av, hv, pr = decorate(db, prods)
    return render_template("customer/home.html", products=prods, av=av, hv=hv, pr=pr, cur=cur, cats=db.execute("SELECT * FROM categories WHERE hidden=0 ORDER BY name").fetchall())

@bp.route("/tim-kiem")
def find():
    db = get_db(); q = request.args.get("q", "").strip()[:80]; res = search(db, q); av, hv, pr = decorate(db, res)
    return render_template("customer/search.html", q=q, products=res, av=av, hv=hv, pr=pr)

@bp.route("/api/search")
def api_search():
    db = get_db(); res = search(db, request.args.get("q", "")[:80], 6)
    return jsonify([dict(id=p["id"], name=p["name"], price=("Từ " if V.price_range(db, p)[0] != V.price_range(db, p)[1] else "") + f"{V.price_range(db, p)[0]:,}".replace(",", ".") + "đ", status=avail(db, p), img=upload_url(p["cover"]) if p["cover"] else "") for p in res])

@bp.route("/p/<int:pid>")
def product(pid):
    db = get_db()
    p = db.execute("SELECT p.*, c.name AS cat FROM products p LEFT JOIN categories c ON c.id=p.category_id WHERE p.id=? AND p.active=1", (pid,)).fetchone() or abort(404)
    imgs = db.execute("SELECT filename FROM product_images WHERE product_id=? ORDER BY sort,id", (pid,)).fetchall()
    opts = V.options(db, pid, upload_url, p["kind"] == "IN STOCK", p)
    allrev = db.execute("SELECT * FROM reviews WHERE product_id=? AND hidden=0 ORDER BY id DESC", (pid,)).fetchall()
    rated = [r for r in allrev if r["rating"]]
    star, only_img = request.args.get("star", type=int), request.args.get("img")
    shown = [r for r in allrev if (not star or r["rating"] == star) and (not only_img or r["image"])]
    stats = dict(n=len(rated), avg=round(sum(r["rating"] for r in rated) / len(rated), 1) if rated else 0, dist={s: sum(1 for r in rated if r["rating"] == s) for s in (5, 4, 3, 2, 1)})
    return render_template("customer/product.html", p=p, imgs=imgs, opts=opts, revs=shown, stats=stats, star=star, only_img=only_img, av=avail(db, p), chart=sizechart.for_display(sizechart.load(p["size_chart"])), prange=V.price_range(db, p))

@bp.route("/p/<int:pid>/review", methods=["POST"])
def review(pid):
    db = get_db(); ip, now = request.remote_addr, time.time()
    _rev_hits[ip] = [t for t in _rev_hits.get(ip, []) if now - t < 600] + [now]
    back = url_for("customer.product", pid=pid) + "#reviews"
    if len(_rev_hits[ip]) > 8:
        flash("Bạn thử quá nhiều lần, đợi vài phút nha"); return redirect(back)
    code, phone = S.norm_code(request.form.get("code")), S.norm_phone(request.form.get("phone"))
    rating, content = request.form.get("rating", type=int), request.form.get("content", "").strip()[:1000]
    if rating not in (1, 2, 3, 4, 5) or not content:
        flash("Chọn số sao và viết nhận xét nha"); return redirect(back)
    o = db.execute("SELECT * FROM orders WHERE code=? AND phone=?", (code, phone)).fetchone()
    bought = o and db.execute("SELECT 1 FROM order_items WHERE order_code=? AND product_id=?", (code, pid)).fetchone()
    if not (o and bought and o["status"] != "da_huy" and (o["status"] == "giao_thanh_cong" or o["done"])):
        flash("Chỉ khách đã mua sản phẩm này và đơn đã hoàn thành mới đánh giá được (kiểm tra lại mã đơn và số điện thoại)"); return redirect(back)
    fs = request.files.get("image"); img = save_image(fs) if fs and fs.filename else None
    if fs and fs.filename and not img:
        flash("Ảnh không hợp lệ (chỉ nhận png, jpg, gif, webp)"); return redirect(back)
    name = (o["name"].split() or ["Khách"])[-1] + " ***"
    try:
        db.execute("INSERT INTO reviews(product_id,name,content,image,rating,order_code,verified) VALUES(?,?,?,?,?,?,1)", (pid, name, content, img, rating, code)); db.commit()
        flash("Cảm ơn bạn đã đánh giá!")
    except Exception:
        drop_file(img); flash("Bạn đã đánh giá sản phẩm này trong đơn này rồi")
    return redirect(back)

@bp.route("/cart")
def cart():
    db = get_db(); lines = cart_lines(db)
    return render_template("customer/cart.html", lines=lines, total=total_of(lines), f=session.get("checkout", {}))

@bp.route("/cart/add", methods=["POST"])
def cart_add():  # chỉ thêm vào giỏ, KHÔNG chuyển trang
    db = get_db(); back = redirect(request.referrer or url_for("customer.home"))
    pid, q = request.form.get("pid", type=int), max(1, min(request.form.get("qty", 1, type=int), 99))
    color, size = request.form.get("color", "").strip()[:40], request.form.get("size", "").strip()[:20]
    p = db.execute("SELECT * FROM products WHERE id=? AND active=1", (pid,)).fetchone() if pid else None
    if not p:
        return back
    if V.has(db, pid):
        v = V.find(db, pid, color, size)
        if not v:
            flash("Vui lòng chọn màu sắc và size trước khi thêm vào giỏ"); return back
        stock = v["stock"]
    else:
        color = size = ""; stock = p["stock"]
    key = f"{pid}|{color}|{size}"; c = session.setdefault("cart", {}); have = c.get(key, 0)
    if p["kind"] == "IN STOCK":
        if stock <= 0:
            flash("Mẫu này đã hết hàng"); return back
        if have + q > stock:
            q = stock - have
            if q <= 0:
                flash(f"Chỉ còn {stock} sản phẩm và bạn đã có đủ trong giỏ"); return back
            flash(f"Chỉ còn {stock} sản phẩm nên mình thêm {q} cái nha")
    c[key] = have + q; session.modified = True
    flash("Đã thêm vào giỏ hàng")
    return back

@bp.route("/cart/update", methods=["POST"])
def cart_update():
    old, c = session.get("cart", {}), {}
    for k, q in zip(request.form.getlist("k"), request.form.getlist("q")):
        if k in old and q.isdigit() and int(q) > 0:
            c[k] = min(int(q), 99)
    session["cart"] = c
    return redirect(url_for("customer.cart"))

@bp.route("/cart/remove", methods=["POST"])
def cart_remove():
    session.get("cart", {}).pop(request.form.get("k", ""), None); session.modified = True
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
    return render_template("customer/confirm.html", lines=lines, total=total_of(lines), f=f)

@bp.route("/checkout/place", methods=["POST"])
def checkout_place():
    db = get_db(); lines = cart_lines(db); f = session.get("checkout"); idem = session.get("idem")
    if not f or not idem:  # bấm lần 2 / tải lại: đưa về đúng đơn vừa tạo, không tạo đơn trùng
        lo = session.get("last_order")
        return redirect(url_for("customer.pay", code=lo) if lo else url_for("customer.cart"))
    if not lines and not db.execute("SELECT 1 FROM orders WHERE idem_key=?", (idem,)).fetchone():
        return redirect(url_for("customer.cart"))
    try:
        code = S.create_order(db, lines, f, idem)
    except ValueError as e:
        flash(str(e)); return redirect(url_for("customer.cart"))
    session["cart"] = {}; session["last_order"] = code; session.pop("idem", None); session.pop("checkout", None); remember(code)
    return redirect(url_for("customer.pay", code=code))

@bp.route("/pay/<code>")
def pay(code):
    if not mine(code):  # trang này có tên + SĐT trong nội dung CK, chỉ chủ đơn (cùng trình duyệt hoặc đã tra cứu đúng SĐT) mới xem được
        flash("Hãy tra cứu đơn bằng mã đơn và số điện thoại để xem/thanh toán"); return redirect(url_for("customer.track"))
    o = get_db().execute("SELECT * FROM orders WHERE code=?", (code,)).fetchone() or abort(404)
    content = o["transfer_content"] or o["code"]
    qr = vietqr.qr_url(setting("bank_bin"), setting("bank_account"), setting("bank_owner"), o["total"], content)
    return render_template("customer/pay.html", o=o, qr=qr, content=content, bank=dict(name=setting("bank_name_short"), acc=setting("bank_account"), owner=setting("bank_owner")))

@bp.route("/pay/<code>/status")
def pay_status(code):
    o = get_db().execute("SELECT pay_status FROM orders WHERE code=?", (code,)).fetchone() if mine(code) else None
    return jsonify(paid=bool(o and o["pay_status"] == "paid"))

@bp.route("/pay/<code>/claim", methods=["POST"])
def pay_claim(code):  # khách báo "mình đã chuyển khoản": chỉ GHI NHẬN để admin kiểm tra, KHÔNG đổi trạng thái thành đã thanh toán
    db = get_db(); o = db.execute("SELECT pay_status, claimed_at FROM orders WHERE code=?", (code,)).fetchone()
    if not o or not mine(code):
        abort(404)
    if o["pay_status"] != "paid" and not o["claimed_at"]:
        db.execute("UPDATE orders SET claimed_at=datetime('now','localtime') WHERE code=?", (code,)); S.log(db, code, "Khách báo đã chuyển khoản (chưa xác minh, admin kiểm tra giao dịch)"); db.commit()
    return redirect(url_for("customer.pay", code=code))

@bp.route("/pay/<code>/bill", methods=["POST"])
def pay_bill(code):  # bill gắn đúng mã đơn; chỉ để admin đối chiếu, KHÔNG tự xác nhận đã thanh toán
    db = get_db(); o = db.execute("SELECT bill FROM orders WHERE code=?", (code,)).fetchone()
    if not o or not mine(code):
        abort(404)
    fs = request.files.get("bill"); img = save_image(fs) if fs and fs.filename else None
    if not img:
        flash("Ảnh bill không hợp lệ (png, jpg, gif, webp)")
    else:
        drop_file(o["bill"]); db.execute("UPDATE orders SET bill=? WHERE code=?", (img, code)); S.log(db, code, "Khách tải lên ảnh bill"); db.commit()
        flash("Đã gửi bill. Shop sẽ kiểm tra giao dịch và xác nhận nha")
    return redirect(url_for("customer.pay", code=code))

@bp.route("/tra-cuu", methods=["GET", "POST"])
def track():
    res, msg = None, ""
    if request.method == "POST":
        ip, now = request.remote_addr, time.time()
        _hits[ip] = [t for t in _hits.get(ip, []) if now - t < 600] + [now]
        q, phone = S.norm_code(request.form.get("q")), S.norm_phone(request.form.get("phone"))
        db = get_db()
        o = None if len(_hits[ip]) > 10 else db.execute("SELECT * FROM orders WHERE (code=? OR UPPER(spx_code)=?) AND phone=?", (q, q, phone)).fetchone()
        if len(_hits[ip]) > 10:
            msg = "Bạn thử quá nhiều lần, đợi vài phút nha"
        elif not o:
            msg = "Không tìm thấy đơn, kiểm tra lại mã đơn và số điện thoại nha"  # cố ý không nói sai mã hay sai SĐT
        else:
            remember(o["code"])
            res = dict(o=o, lines=db.execute("SELECT * FROM order_items WHERE order_code=?", (o["code"],)).fetchall(),
                       events=db.execute("SELECT * FROM order_events WHERE order_code=? ORDER BY id DESC", (o["code"],)).fetchall(), status=S.STATUS[o["status"]],
                       can_review=o["status"] == "giao_thanh_cong" or bool(o["done"]))
    return render_template("customer/track.html", res=res, msg=msg)
