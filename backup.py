"""Sao lưu database: python backup.py  (giữ 14 bản gần nhất trong database/backups). Đặt lịch hằng ngày ở PythonAnywhere > Tasks."""
import os, shutil, sqlite3, time
from config import DB_PATH, BASE
d = os.path.join(BASE, "database", "backups"); os.makedirs(d, exist_ok=True)
out = os.path.join(d, time.strftime("noopishop-%Y%m%d-%H%M%S.db"))
src = sqlite3.connect(DB_PATH); dst = sqlite3.connect(out); src.backup(dst); dst.close(); src.close()
for f in sorted(os.listdir(d))[:-14]:
    os.remove(os.path.join(d, f))
print("Đã sao lưu:", out)
