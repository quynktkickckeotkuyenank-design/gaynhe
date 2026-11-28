"""Cấu hình chung. Mật khẩu/API key đặt bằng BIẾN MÔI TRƯỜNG (xem docs/DEPLOYMENT.md), KHÔNG ghi vào code."""
import os, secrets
BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DB_PATH", os.path.join(BASE, "database", "noopishop.db"))
UPLOAD_DIR = os.path.join(BASE, "static", "uploads")
ALLOWED_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp"}

def secret_key():
    k = os.environ.get("SECRET_KEY")
    if k:
        return k
    p = os.path.join(BASE, "database", "secret.key")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if not os.path.exists(p):
        open(p, "w").write(secrets.token_hex(32))
    return open(p).read().strip()
