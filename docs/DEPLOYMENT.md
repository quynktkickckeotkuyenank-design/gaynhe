# DEPLOYMENT (GitHub + PythonAnywhere)
**Máy bạn (Git Bash trong thư mục dự án):** lần đầu `sh push.sh`; các lần sau `git add .` → `git commit -m "update"` → `git push`.

**PythonAnywhere (Bash console):** `git clone https://github.com/quynktkickckeotkuyenank-design/gaynhe.git` (lần sau: `cd ~/gaynhe && git pull`).
Tab **Web** > dòng *WSGI configuration file* > xóa hết, dán (đổi mật khẩu của bạn):
```python
import sys, os
sys.path.insert(0, "/home/quinen/gaynhe")
os.environ["ADMIN_PASSWORD"] = "DAT_MAT_KHAU_ADMIN_O_DAY"
os.environ["SECRET_KEY"] = "mot-chuoi-ngau-nhien-dai"
# os.environ["SEPAY_API_KEY"] = "..."   (khi có SePay)
# os.environ["SPX_PARTNER_ID"] = "..."; os.environ["SPX_SECRET"] = "..."   (khi có SPX)
from app import app as application
```
Rồi **Reload**. Bấm **Run until 1 month from today** mỗi tháng. Trang admin: `/admin/`. Mật khẩu/API key chỉ nằm trên PythonAnywhere, KHÔNG đưa lên GitHub.

**Dữ liệu:** `database/noopishop.db` và `static/uploads/` nằm ngoài git nên `git pull` không làm mất. Sao lưu: `python backup.py`; đặt lịch hằng ngày ở tab **Tasks**: `python3 /home/quinen/gaynhe/backup.py`.
**Nếu lỗi:** tab Web > Error log. Test: `python -m unittest discover tests`.
