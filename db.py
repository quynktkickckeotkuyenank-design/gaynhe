"""Kết nối SQLite + tạo bảng + cài đặt mặc định. Dữ liệu nằm ở database/noopishop.db (không bị git ghi đè)."""
import os, sqlite3
from flask import g
from config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS categories(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE COLLATE NOCASE, hidden INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, category_id INTEGER REFERENCES categories(id),
  cny REAL DEFAULT 0, cost INTEGER DEFAULT 0, kg REAL DEFAULT 0, ship_fee INTEGER DEFAULT 0, price INTEGER DEFAULT 0, stock INTEGER DEFAULT 0,
  kind TEXT DEFAULT 'PRE-ORDER', description TEXT DEFAULT '', active INTEGER DEFAULT 1, created_at TEXT DEFAULT (datetime('now','localtime')));
CREATE TABLE IF NOT EXISTS product_images(id INTEGER PRIMARY KEY AUTOINCREMENT, product_id INTEGER REFERENCES products(id) ON DELETE CASCADE, filename TEXT, sort INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS reviews(id INTEGER PRIMARY KEY AUTOINCREMENT, product_id INTEGER REFERENCES products(id) ON DELETE CASCADE, name TEXT, content TEXT, image TEXT, created_at TEXT DEFAULT (datetime('now','localtime')));
CREATE TABLE IF NOT EXISTS orders(code TEXT PRIMARY KEY, created_at TEXT DEFAULT (datetime('now','localtime')), name TEXT, phone TEXT, address TEXT, new_address TEXT, note TEXT,
  total INTEGER, status TEXT DEFAULT 'cho_xac_nhan', pay_status TEXT DEFAULT 'unpaid', paid_at TEXT, paid_amount INTEGER, weight_actual REAL, actual_weight_fee INTEGER,
  spx_code TEXT, done INTEGER DEFAULT 0, idem_key TEXT UNIQUE);
CREATE TABLE IF NOT EXISTS order_items(id INTEGER PRIMARY KEY AUTOINCREMENT, order_code TEXT REFERENCES orders(code), product_id INTEGER, name TEXT, qty INTEGER, price INTEGER, cost INTEGER, ship_fee INTEGER, kind TEXT);
CREATE TABLE IF NOT EXISTS order_events(id INTEGER PRIMARY KEY AUTOINCREMENT, order_code TEXT, at TEXT, text TEXT);
CREATE TABLE IF NOT EXISTS pay_tx(tx_id TEXT PRIMARY KEY, order_code TEXT, amount INTEGER, at TEXT DEFAULT (datetime('now','localtime')));
CREATE TABLE IF NOT EXISTS product_colors(id INTEGER PRIMARY KEY AUTOINCREMENT, product_id INTEGER REFERENCES products(id) ON DELETE CASCADE, name TEXT NOT NULL COLLATE NOCASE, hex TEXT DEFAULT '#ffffff', image TEXT, UNIQUE(product_id, name));
CREATE TABLE IF NOT EXISTS product_variants(id INTEGER PRIMARY KEY AUTOINCREMENT, product_id INTEGER REFERENCES products(id) ON DELETE CASCADE, color TEXT DEFAULT '', size TEXT DEFAULT '', stock INTEGER DEFAULT 0, UNIQUE(product_id, color, size));
CREATE TABLE IF NOT EXISTS product_size_prices(product_id INTEGER REFERENCES products(id) ON DELETE CASCADE, size TEXT, price INTEGER, delta INTEGER, PRIMARY KEY(product_id, size));
CREATE TABLE IF NOT EXISTS size_templates(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE COLLATE NOCASE, data TEXT);
CREATE TABLE IF NOT EXISTS expenses(id INTEGER PRIMARY KEY AUTOINCREMENT, day TEXT, note TEXT, amount INTEGER);
"""
# Rule mua hàng lấy từ nội dung đã có trên web cũ (sửa trong Admin > Cài đặt)
RULES = """Sản phẩm có thể có chút khác biệt về màu sắc do ánh sáng và màn hình, mong bạn thông cảm nha
Đơn hàng sẽ được đóng gói cẩn thận, tuy nhiên vẫn có thể bị trầy xước nhẹ trong quá trình vận chuyển
Nếu phát hiện thiếu/hỏng sản phẩm, vui lòng quay video khi mở hàng để được hỗ trợ nhanh nhất nha!
Các đơn có số lượng lớn, hoặc sản phẩm đặc biệt, vui lòng trao đổi trước với shop ạ
Nhớ kiểm tra kỹ thông tin đơn hàng, địa chỉ và số điện thoại trước khi đặt để tránh nhầm lẫn nha!
Shop sẽ đóng gói và giao hàng trong thời gian sớm nhất. Vui lòng kiên nhẫn chờ đợi nhé
Sản phẩm squishy có thể bị xẹp nhẹ trong quá trình vận chuyển, bạn có thể bóp nhẹ để phục hồi lại nha!
Nếu có bất kỳ vấn đề nào, đừng ngần ngại nhắn shop để được hỗ trợ nhanh chóng và tận tình nhé
Mọi người hãy giữ gìn sản phẩm cẩn thận, tránh để gần nhiệt cao, ẩm ướt hoặc vật sắc nhọn nhé ạ"""
# Cột thêm sau này: tự thêm vào database cũ (có sao lưu trước), KHÔNG mất dữ liệu
MIGRATE = [("products", "keywords", "TEXT DEFAULT ''"), ("products", "size_chart", "TEXT"), ("orders", "seq", "INTEGER"), ("orders", "transfer_content", "TEXT"), ("orders", "bill", "TEXT"), ("orders", "claimed_at", "TEXT"),
           ("order_items", "variant_id", "INTEGER"), ("order_items", "color", "TEXT DEFAULT ''"), ("order_items", "size", "TEXT DEFAULT ''"), ("order_items", "image", "TEXT"),
           ("reviews", "rating", "INTEGER"), ("reviews", "order_code", "TEXT"), ("reviews", "hidden", "INTEGER DEFAULT 0"), ("reviews", "verified", "INTEGER DEFAULT 0")]
DEFAULTS = {
    "rate": "4000", "markup": "1.2", "per_kg": "33000", "default_fee": "4000", "rules": RULES,
    "social": "Facebook|https://www.facebook.com/share/1LLTvYyDj4/?mibextid=wwXIfr\nInstagram|https://www.instagram.com/winenieeeee_?knvt=MXRsZ204dms5Z3RoZw%3D%3D&utm_source=qr\nThreads|https://www.threads.com/@winenieeeee_?igshid=NTc4MTIwNjQ2YQ==\nZalo|https://zalo.me/0359934079",
    "bank_bin": "BIDV", "bank_name_short": "BIDV", "bank_account": "8800067380", "bank_owner": "LE NGOC QUYNH ANH",
}

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db

def close_db(e=None):
    d = g.pop("db", None)
    if d:
        d.close()

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    c = sqlite3.connect(DB_PATH)
    c.executescript(SCHEMA)
    todo = [(tb, col, ddl) for tb, col, ddl in MIGRATE if col not in [r[1] for r in c.execute(f"PRAGMA table_info({tb})")]]
    if todo and c.execute("SELECT COUNT(*) FROM orders").fetchone()[0] + c.execute("SELECT COUNT(*) FROM products").fetchone()[0] > 0:
        import time
        bd = os.path.join(os.path.dirname(DB_PATH), "backups"); os.makedirs(bd, exist_ok=True)
        b = sqlite3.connect(os.path.join(bd, time.strftime("truoc-nang-cap-%Y%m%d-%H%M%S.db"))); c.backup(b); b.close()
    for tb, col, ddl in todo:
        c.execute(f"ALTER TABLE {tb} ADD COLUMN {col} {ddl}")
    c.execute("CREATE UNIQUE INDEX IF NOT EXISTS ux_review ON reviews(order_code, product_id) WHERE order_code IS NOT NULL")
    c.execute("CREATE UNIQUE INDEX IF NOT EXISTS ux_seq ON orders(seq) WHERE seq IS NOT NULL")
    for k, v in DEFAULTS.items():
        c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", (k, v))
    c.commit(); c.close()

def setting(k, d=""):
    r = get_db().execute("SELECT value FROM settings WHERE key=?", (k,)).fetchone()
    return r["value"] if r else d

def set_setting(k, v):
    db = get_db()
    db.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (k, str(v)))
    db.commit()
