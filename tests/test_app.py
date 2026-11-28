"""Chạy thử toàn bộ luồng: python -m unittest tests.test_app  (dùng database tạm, không đụng dữ liệu thật)"""
import os, re, sys, tempfile, unittest, io
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "t.db"); os.environ["ADMIN_PASSWORD"] = "pw"; os.environ["SECRET_KEY"] = "x"
os.environ.pop("SEPAY_API_KEY", None)
from app import app

def tok(c, url="/tra-cuu"):
    return re.search(r'name="_csrf" value="(\w+)"', c.get(url).text).group(1)

class Flow(unittest.TestCase):
    def test_all(self):
        c = app.test_client(); self.assertEqual(c.get("/").status_code, 200)
        self.assertIn("PRE-ORDER về trong 10–17", c.get("/").text)
        self.assertEqual(c.post("/admin/products/new", data={}).status_code, 400)  # thiếu CSRF bị chặn
        self.assertEqual(c.get("/admin/").status_code, 302)  # chưa đăng nhập
        t = tok(c, "/admin/login"); c.post("/admin/login", data={"password": "pw", "_csrf": t})
        r = c.post("/admin/products/new", data={"_csrf": t, "name": "Gấu", "new_category": "Squishy", "cny": "25", "kg": "0.5", "stock": "5", "kind": "IN STOCK", "description": "mô tả",
                                                "images": (io.BytesIO(b"\x89PNG"), "a.png")}, content_type="multipart/form-data")
        self.assertEqual(r.status_code, 302)
        self.assertIn("137.000đ", c.get("/").text)  # 100.000 x 1.2 + 17.000 cân
        t = tok(c, "/")  # khách (session riêng)
        k = app.test_client(); t = tok(k, "/")
        k.post("/cart/add", data={"_csrf": t, "pid": 1, "qty": 2}); self.assertIn("Giỏ hàng (2)", k.get("/").text)
        self.assertIn("Xác nhận đơn hàng", k.post("/checkout/confirm", data={"_csrf": t, "name": "A", "phone": "0359934079", "address": "HCM"}).text)
        r1 = k.post("/checkout/place", data={"_csrf": t}); r2 = k.post("/checkout/place", data={"_csrf": t})  # bấm 2 lần
        code = r1.headers["Location"].split("/")[-1]; self.assertEqual(r2.headers["Location"].split("/")[-1], code)
        pay = k.get(f"/pay/{code}").text; self.assertIn("Đang chờ thanh toán", pay); self.assertNotIn("Thanh toán thành công", pay)
        self.assertIn("Không tìm thấy", k.post("/tra-cuu", data={"_csrf": t, "q": code, "phone": "0900000000"}).text)  # sai SĐT
        self.assertIn("Lịch sử", k.post("/tra-cuu", data={"_csrf": t, "q": code, "phone": "0359934079"}).text)
        self.assertEqual(k.post("/webhook/sepay", json={}).status_code, 503)  # chưa có key => không xác nhận
        os.environ["SEPAY_API_KEY"] = "abc"; h = {"Authorization": "Apikey abc"}
        self.assertEqual(k.post("/webhook/sepay", json={"id": 1, "transferType": "in", "transferAmount": 274000, "content": f"CK {code}"}).status_code, 401)
        for _ in range(2): self.assertEqual(k.post("/webhook/sepay", headers=h, json={"id": 1, "transferType": "in", "transferAmount": 274000, "content": f"CK {code}"}).status_code, 200)
        self.assertIn("Thanh toán thành công", k.get(f"/pay/{code}").text)
        self.assertEqual(c.get("/admin/").status_code, 200)
        self.assertIn("274.000đ", c.get("/admin/").text)
        for u in ("/admin/orders", f"/admin/orders/{code}", "/admin/products", "/admin/products/1", "/admin/categories", "/admin/settings", "/admin/connect/spx", "/admin/connect/payment", "/admin/map"):
            self.assertEqual(c.get(u).status_code, 200, u)
if __name__ == "__main__":
    unittest.main()
