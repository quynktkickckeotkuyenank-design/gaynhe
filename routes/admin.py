"""Giao diện ADMIN (đăng nhập bằng biến môi trường ADMIN_PASSWORD)."""
import hmac, os, time, uuid
from functools import wraps
from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from werkzeug.utils import secure_filename
import config
from db import get_db, setting, set_setting
from integrations import sepay, spx
from services import orders as S, pricing, reports

bp = Blueprint("admin", __name__, url_prefix="/admin")
_fails = {}

def admin_required(f):
    @wraps(f)
    def w(*a, **k):
        return f(*a, **k) if session.get("admin") else redirect(url_for("admin.login"))
    return w

def save_image(fs):
    ext = os.path.splitext(secure_filename(fs.filename or ""))[1].lower()
    if ext not in config.ALLOWED_EXT:
        return None
    name = uuid.uuid4().hex + ext
    os.makedirs(config.UPLOAD_DIR, exist_ok=True)
    fs.save(os.path.join(config.UPLOAD_DIR, name))
    return name

def drop_file(name):
    try:
        os.remove(os.path.join(config.UPLOAD_DIR, name))
    except (OSError, TypeError):
        pass

def prices():
    return float(setting("rate", 4000)), int(setting("per_kg", 33000)), int(setting("default_fee", 4000)), float(setting("markup", 1.2))

@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        ip, now = request.remote_addr, time.time()
        _fails[ip] = [t for t in _fails.get(ip, []) if now - t < 600]
        pw = os.environ.get("ADMIN_PASSWORD", "")
        if not pw:
            flash("Chưa cấu hình ADMIN_PASSWORD (xem docs/DEPLOYMENT.md)")
        elif len(_fails[ip]) >= 5:
            flash("Sai quá nhiều lần, đợi 10 phút nha")
        elif hmac.compare_digest(request.form.get("password", ""), pw):
            session["admin"] = True; return redirect(url_for("admin.dash"))
        else:
            _fails[ip].append(now); flash("Sai mật khẩu")
    return render_template("admin/login.html")

@bp.route("/logout", methods=["POST"])
def logout():
    session.pop("admin", None); return redirect(url_for("customer.home"))

@bp.route("/")
@admin_required
def dash():
    p = request.args.get("p", "month"); a, b = reports.date_range(p, request.args.get("from"), request.args.get("to"))
    r = reports.summary(get_db(), a, b)
    r["max"] = max([v for _, v in r["days"]] or [1])
    return render_template("admin/dash.html", r=r, p=p)

@bp.route("/expense", methods=["POST"])
@admin_required
def expense():
    db = get_db(); db.execute("INSERT INTO expenses(day,note,amount) VALUES(?,?,?)", (request.form.get("day"), request.form.get("note", "")[:100], request.form.get("amount", 0, type=int)))
    db.commit(); return redirect(url_for("admin.dash"))

@bp.route("/orders")
@admin_required
def orders():
    return render_template("admin/orders.html", orders=get_db().execute("SELECT * FROM orders ORDER BY created_at DESC").fetchall(), ST=S.STATUS)

@bp.route("/orders/bulk", methods=["POST"])
@admin_required
def orders_bulk():
    db = get_db(); v = 1 if request.form.get("do") == "done" else 0
    for c in request.form.getlist("codes"):
        db.execute("UPDATE orders SET done=? WHERE code=?", (v, c))
    db.commit(); return redirect(url_for("admin.orders"))

@bp.route("/orders/<code>", methods=["GET", "POST"])
@admin_required
def order(code):
    db = get_db(); o = db.execute("SELECT * FROM orders WHERE code=?", (code,)).fetchone()
    if not o:
        return redirect(url_for("admin.orders"))
    items = db.execute("SELECT * FROM order_items WHERE order_code=?", (code,)).fetchall()
    if request.method == "POST":
        do, f = request.form.get("do"), request.form
        if do == "pay":
            S.mark_paid(db, code, o["total"], "Admin xác nhận đã nhận tiền (thủ công)")
        elif do == "status" and f.get("status") in S.STATUS:
            S.cancel(db, code) if f["status"] == "da_huy" else S.set_status(db, code, f["status"])
        elif do == "done":
            db.execute("UPDATE orders SET done=? WHERE code=?", (0 if o["done"] else 1, code)); db.commit()
        elif do == "weight":
            kg = max(0.0, f.get("kg", 0, type=float))
            db.execute("UPDATE orders SET weight_actual=?, actual_weight_fee=? WHERE code=?", (kg or None, pricing.weight_fee(kg, prices()[1]) if kg else None, code))
            S.log(db, code, f"Nhập cân thực tế {kg}kg"); db.commit()
        elif do == "spx_manual":
            db.execute("UPDATE orders SET spx_code=? WHERE code=?", (f.get("spx", "").strip()[:40] or None, code)); S.log(db, code, "Admin nhập mã vận đơn thủ công"); db.commit()
        elif do == "spx_export":
            try:
                spx.create_shipment(o, items)
            except spx.NotConnected as e:
                flash(f"{e}. Dùng ô nhập mã vận đơn thủ công bên dưới.")
        return redirect(url_for("admin.order", code=code))
    return render_template("admin/order.html", o=o, items=items, ST=S.STATUS, events=db.execute("SELECT * FROM order_events WHERE order_code=? ORDER BY id DESC", (code,)).fetchall(),
                           spx_ok=spx.is_connected(), est_fee=sum(i["ship_fee"] * i["qty"] for i in items))

# ---------- Danh mục ----------
@bp.route("/categories", methods=["GET", "POST"])
@admin_required
def categories():
    db = get_db()
    if request.method == "POST":
        do, cid, name = request.form.get("do"), request.form.get("id", type=int), request.form.get("name", "").strip()[:60]
        try:
            if do == "add" and name: db.execute("INSERT INTO categories(name) VALUES(?)", (name,))
            elif do == "rename" and name: db.execute("UPDATE categories SET name=? WHERE id=?", (name, cid))
            elif do == "hide": db.execute("UPDATE categories SET hidden=1-hidden WHERE id=?", (cid,))
            elif do == "del":
                if db.execute("SELECT 1 FROM products WHERE category_id=?", (cid,)).fetchone(): flash("Danh mục còn sản phẩm, không xóa được")
                else: db.execute("DELETE FROM categories WHERE id=?", (cid,))
            db.commit()
        except Exception:
            flash("Tên danh mục bị trùng")
        return redirect(url_for("admin.categories"))
    return render_template("admin/categories.html", cats=db.execute("SELECT c.*, (SELECT COUNT(*) FROM products WHERE category_id=c.id) n FROM categories c ORDER BY name").fetchall())

# ---------- Sản phẩm ----------
@bp.route("/products")
@admin_required
def products():
    return render_template("admin/products.html", ps=get_db().execute("SELECT p.*, c.name cat FROM products p LEFT JOIN categories c ON c.id=p.category_id ORDER BY p.id DESC").fetchall())

@bp.route("/products/new", methods=["GET", "POST"])
@bp.route("/products/<int:pid>", methods=["GET", "POST"])
@admin_required
def product(pid=None):
    db = get_db(); rate, per_kg, dfee, mk = prices()
    p = db.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone() if pid else None
    if pid and not p:
        return redirect(url_for("admin.products"))
    if request.method == "POST":
        f = request.form; name, desc = f.get("name", "").strip(), f.get("description", "").strip()
        newcat, cid = f.get("new_category", "").strip(), f.get("category_id", type=int)
        if newcat:  # tạo phân loại mới = tạo danh mục mới (không trùng)
            r = db.execute("SELECT id FROM categories WHERE name=?", (newcat,)).fetchone()
            cid = r["id"] if r else db.execute("INSERT INTO categories(name) VALUES(?)", (newcat,)).lastrowid
        try:
            cny, kg, stock = float(f["cny"]), float(f["kg"]), int(f["stock"])
        except (KeyError, ValueError):
            flash("Nhập đủ giá nhập (tệ), khối lượng (kg, nhập 0 nếu chưa có) và tồn kho"); return redirect(request.url)
        if not (name and desc and cid and f.get("kind") in ("PRE-ORDER", "IN STOCK")) or min(cny, kg, stock) < 0:
            flash("Thiếu: tên, phân loại, mô tả hoặc trạng thái"); return redirect(request.url)
        s = pricing.suggest(cny, rate, kg, per_kg, dfee, mk)
        price = s["price"] if (not f.get("price") or f.get("reprice")) else int(f["price"])
        vals = (name, cid, cny, s["cost"], kg, s["ship_fee"], price, stock, f["kind"], desc)
        if p:
            db.execute("UPDATE products SET name=?,category_id=?,cny=?,cost=?,kg=?,ship_fee=?,price=?,stock=?,kind=?,description=? WHERE id=?", vals + (pid,))
        else:
            pid = db.execute("INSERT INTO products(name,category_id,cny,cost,kg,ship_fee,price,stock,kind,description) VALUES(?,?,?,?,?,?,?,?,?,?)", vals).lastrowid
        n = db.execute("SELECT COALESCE(MAX(sort),0) m FROM product_images WHERE product_id=?", (pid,)).fetchone()["m"]
        for fs in request.files.getlist("images"):
            if fs and fs.filename and (nm := save_image(fs)):
                n += 1; db.execute("INSERT INTO product_images(product_id,filename,sort) VALUES(?,?,?)", (pid, nm, n))
        db.commit(); flash("Đã lưu sản phẩm")
        return redirect(url_for("admin.product", pid=pid))
    ctx = dict(p=p, cats=db.execute("SELECT * FROM categories ORDER BY name").fetchall(), rate=rate, per_kg=per_kg, dfee=dfee, mk=mk, imgs=[], revs=[])
    if p:
        ctx["imgs"] = db.execute("SELECT * FROM product_images WHERE product_id=? ORDER BY sort,id", (pid,)).fetchall()
        ctx["revs"] = db.execute("SELECT * FROM reviews WHERE product_id=? ORDER BY id DESC", (pid,)).fetchall()
    return render_template("admin/product.html", **ctx)

@bp.route("/products/<int:pid>/toggle", methods=["POST"])
@admin_required
def product_toggle(pid):
    db = get_db(); db.execute("UPDATE products SET active=1-active WHERE id=?", (pid,)); db.commit(); return redirect(url_for("admin.products"))

@bp.route("/products/<int:pid>/delete", methods=["POST"])
@admin_required
def product_delete(pid):
    db = get_db()
    if db.execute("SELECT 1 FROM order_items WHERE product_id=?", (pid,)).fetchone():
        flash("Sản phẩm đã có đơn, chỉ ẩn được (không xóa)")
    else:
        for r in db.execute("SELECT filename FROM product_images WHERE product_id=?", (pid,)): drop_file(r["filename"])
        db.execute("DELETE FROM products WHERE id=?", (pid,)); db.commit()
    return redirect(url_for("admin.products"))

@bp.route("/products/<int:pid>/img/<int:iid>/<act>", methods=["POST"])
@admin_required
def product_img(pid, iid, act):
    db = get_db(); rows = db.execute("SELECT id, filename FROM product_images WHERE product_id=? ORDER BY sort,id", (pid,)).fetchall()
    ids = [r["id"] for r in rows]
    if iid in ids:
        i = ids.index(iid)
        if act == "cover": ids.insert(0, ids.pop(i))
        elif act == "up" and i > 0: ids[i - 1], ids[i] = ids[i], ids[i - 1]
        elif act == "down" and i < len(ids) - 1: ids[i + 1], ids[i] = ids[i], ids[i + 1]
        elif act == "del":
            drop_file(rows[i]["filename"]); db.execute("DELETE FROM product_images WHERE id=?", (iid,)); ids.pop(i)
    for n, x in enumerate(ids):
        db.execute("UPDATE product_images SET sort=? WHERE id=?", (n, x))
    db.commit(); return redirect(url_for("admin.product", pid=pid))

@bp.route("/products/<int:pid>/reviews", methods=["POST"])
@admin_required
def review_add(pid):
    db = get_db(); f = request.form; img = save_image(request.files["image"]) if request.files.get("image") and request.files["image"].filename else None
    db.execute("INSERT INTO reviews(product_id,name,content,image) VALUES(?,?,?,?)", (pid, f.get("name", "")[:60], f.get("content", "")[:1000], img)); db.commit()
    return redirect(url_for("admin.product", pid=pid))

@bp.route("/reviews/<int:rid>/<act>", methods=["POST"])
@admin_required
def review_act(rid, act):
    db = get_db(); r = db.execute("SELECT * FROM reviews WHERE id=?", (rid,)).fetchone()
    if r and act == "save":
        db.execute("UPDATE reviews SET name=?, content=? WHERE id=?", (request.form.get("name", "")[:60], request.form.get("content", "")[:1000], rid))
    elif r and act == "del":
        drop_file(r["image"]); db.execute("DELETE FROM reviews WHERE id=?", (rid,))
    db.commit()
    return redirect(url_for("admin.product", pid=r["product_id"]) if r else url_for("admin.products"))

# ---------- Cài đặt & kết nối ----------
@bp.route("/settings", methods=["GET", "POST"])
@admin_required
def settings():
    if request.method == "POST":
        for k in ("rate", "markup", "per_kg", "default_fee", "rules", "social", "bank_bin", "bank_name_short", "bank_account", "bank_owner"):
            if k in request.form: set_setting(k, request.form[k].strip() if k not in ("rules", "social") else request.form[k])
        flash("Đã lưu cài đặt"); return redirect(url_for("admin.settings"))
    return render_template("admin/settings.html", s={k: setting(k) for k in ("rate", "markup", "per_kg", "default_fee", "rules", "social", "bank_bin", "bank_name_short", "bank_account", "bank_owner")})

@bp.route("/settings/reprice", methods=["POST"])
@admin_required
def reprice():  # áp tỉ giá mới cho TẤT CẢ sản phẩm (tính lại từ giá tệ + cân, không cộng chồng)
    db = get_db(); rate, per_kg, dfee, mk = prices()
    for p in db.execute("SELECT id,cny,kg FROM products"):
        s = pricing.suggest(p["cny"], rate, p["kg"], per_kg, dfee, mk)
        db.execute("UPDATE products SET cost=?, ship_fee=?, price=? WHERE id=?", (s["cost"], s["ship_fee"], s["price"], p["id"]))
    db.commit(); flash("Đã áp tỉ giá mới cho tất cả sản phẩm"); return redirect(url_for("admin.settings"))

@bp.route("/connect/<kind>", methods=["GET", "POST"])
@admin_required
def connect(kind):
    if kind == "spx":
        ok, msg = spx.test_connection() if request.args.get("test") else (spx.is_connected(), "")
        return render_template("admin/connect.html", kind="spx", connected=spx.is_connected(), msg=msg if request.args.get("test") else "")
    return render_template("admin/connect.html", kind="payment", connected=sepay.is_connected(), msg="")

@bp.route("/map", endpoint="map")
@admin_required
def map_page():
    rows = [("Tổng quan, KPI, doanh thu, lợi nhuận, cân", "admin.dash", "routes/admin.py (dash) + services/reports.py + templates/admin/dash.html"),
            ("Đơn hàng (tick chọn, hoàn thành)", "admin.orders", "routes/admin.py (orders) + templates/admin/orders.html"),
            ("Sản phẩm, ảnh, review, giá nhập", "admin.products", "routes/admin.py (product) + templates/admin/product.html"),
            ("Công thức giá & tiền cân", "admin.settings", "services/pricing.py (công thức) + Cài đặt (tỉ giá)"),
            ("Danh mục sản phẩm", "admin.categories", "routes/admin.py (categories) + templates/admin/categories.html"),
            ("Rule mua hàng, social, ngân hàng", "admin.settings", "Admin > Cài đặt (lưu trong database)"),
            ("Kết nối thanh toán (SePay/VietQR)", "admin.connect|payment", "integrations/sepay.py + integrations/vietqr.py + routes/webhook.py"),
            ("Kết nối SPX", "admin.connect|spx", "integrations/spx.py")]
    urls = [(l, url_for(e.split("|")[0], kind=e.split("|")[1]) if "|" in e else url_for(e), f) for l, e, f in rows]
    return render_template("admin/map.html", rows=urls)
