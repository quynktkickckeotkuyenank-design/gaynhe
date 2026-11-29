"""Màu sắc / size / tồn kho theo từng biến thể."""

def has(db, pid):
    return bool(db.execute("SELECT 1 FROM product_variants WHERE product_id=?", (pid,)).fetchone())

def find(db, pid, color, size):
    return db.execute("SELECT * FROM product_variants WHERE product_id=? AND color=? AND size=?", (pid, color, size)).fetchone()

def color_image(db, pid, color):
    r = db.execute("SELECT image FROM product_colors WHERE product_id=? AND name=?", (pid, color)).fetchone()
    return r["image"] if r else None

def size_price(db, p, size):
    """Giá bán theo size: ô điều chỉnh trống => giá gốc; có số => giá riêng; dạng +20000 => giá gốc cộng thêm. KHÔNG đổi giá gốc của sản phẩm."""
    if not size:
        return p["price"]
    r = db.execute("SELECT price, delta FROM product_size_prices WHERE product_id=? AND size=?", (p["id"], size)).fetchone()
    if r and r["price"] is not None:
        return r["price"]
    if r and r["delta"] is not None:
        return max(0, p["price"] + r["delta"])
    return p["price"]

def price_range(db, p):
    ps = [size_price(db, p, s["size"]) for s in db.execute("SELECT DISTINCT size FROM product_variants WHERE product_id=? AND size<>''", (p["id"],))]
    return (min(ps), max(ps)) if ps else (p["price"], p["price"])

def options(db, pid, url_of, enforce, p):
    vs = db.execute("SELECT * FROM product_variants WHERE product_id=? ORDER BY id", (pid,)).fetchall()
    if not vs:
        return None
    colors = {r["name"]: r for r in db.execute("SELECT * FROM product_colors WHERE product_id=?", (pid,))}
    groups = {}
    for v in vs:
        groups.setdefault(v["color"], []).append({"id": v["id"], "size": v["size"], "stock": v["stock"], "price": size_price(db, p, v["size"])})
    out = []
    for name, items in groups.items():
        c = colors.get(name)
        out.append({"name": name, "hex": c["hex"] if c else "", "image": url_of(c["image"]) if c and c["image"] else None, "items": items})
    return {"groups": out, "has_color": any(g["name"] for g in out), "has_size": any(i["size"] for g in out for i in g["items"]), "enforce": enforce}
