"""Tìm kiếm sản phẩm: không phân biệt hoa/thường, có dấu hay không dấu. Tìm trên dữ liệu thật trong database."""
import re, unicodedata

COVER = "(SELECT filename FROM product_images WHERE product_id=p.id ORDER BY sort,id LIMIT 1) AS cover"

def norm(s):
    s = unicodedata.normalize("NFD", (s or "").lower().replace("đ", "d"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()

def avail(db, p):
    if p["kind"] != "IN STOCK":
        return "Pre-order"
    v = db.execute("SELECT COUNT(*) n, COALESCE(SUM(stock),0) s FROM product_variants WHERE product_id=?", (p["id"],)).fetchone()
    return "Còn hàng" if (v["s"] if v["n"] else p["stock"]) > 0 else "Hết hàng"

def search(db, q, limit=None):
    toks = norm(q).split()
    if not toks:
        return []
    rows = db.execute(f"SELECT p.*, c.name AS cat, {COVER}, (SELECT group_concat(name,' ') FROM product_colors WHERE product_id=p.id) AS colors, "
                      "(SELECT group_concat(size,' ') FROM product_variants WHERE product_id=p.id) AS sizes "
                      "FROM products p LEFT JOIN categories c ON c.id=p.category_id WHERE p.active=1").fetchall()
    out = []
    for p in rows:
        name = norm(p["name"])
        hay = " ".join([name, norm(p["description"]), norm(p["cat"]), norm(p["kind"]), norm(p["keywords"]), norm(p["colors"]), norm(p["sizes"])])
        if all(t in hay for t in toks):
            out.append((0 if all(t in name for t in toks) else 1, -p["id"], p))
    out.sort(key=lambda x: x[:2])
    res = [p for _, _, p in out]
    return res[:limit] if limit else res

def decorate(db, rows):
    """Trả về (trạng thái còn hàng theo id, tập id có màu/size, khoảng giá (thấp nhất, cao nhất) theo id)."""
    from services.variants import price_range
    hv = {r["product_id"] for r in db.execute("SELECT DISTINCT product_id FROM product_variants")}
    return {p["id"]: avail(db, p) for p in rows}, hv, {p["id"]: price_range(db, p) for p in rows}
