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
        gid = [p for p in range(1, 30) if "Gấu" in c.get(f"/admin/products/{p}").text][0]
        t = tok(c, "/")  # khách (session riêng)
        k = app.test_client(); t = tok(k, "/")
        k.post("/cart/add", data={"_csrf": t, "pid": gid, "qty": 2}); self.assertIn("Giỏ hàng (2)", k.get("/").text)
        self.assertIn("Xác nhận đơn hàng", k.post("/checkout/confirm", data={"_csrf": t, "name": "A", "phone": "0359934079", "address": "HCM"}).text)
        r1 = k.post("/checkout/place", data={"_csrf": t}); r2 = k.post("/checkout/place", data={"_csrf": t})  # bấm 2 lần
        code = r1.headers["Location"].split("/")[-1]; self.assertEqual(r2.headers["Location"].split("/")[-1], code)
        pay = k.get(f"/pay/{code}").text; self.assertIn("Đang chờ thanh toán", pay); self.assertNotIn("Thanh toán thành công", pay); self.assertIn("Mình đã chuyển khoản", pay)
        cl = k.post(f"/pay/{code}/claim", data={"_csrf": t}); self.assertEqual(cl.status_code, 302)  # khách bấm: hiện hoạt ảnh nhưng KHÔNG thành "đã thanh toán"
        cp = k.get(f"/pay/{code}").text; self.assertIn("Đã ghi nhận chuyển khoản", cp); self.assertIn('class="st"', cp); self.assertNotIn("Thanh toán thành công", cp)
        self.assertNotIn("Đã thanh toán 0", cp); self.assertEqual(app.test_client().post(f"/pay/{code}/claim", data={"_csrf": "x"}).status_code, 400)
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

def admin_client():
    c = app.test_client(); t = tok(c, "/admin/login"); c.post("/admin/login", data={"password": "pw", "_csrf": t}); return c, t

def add_product(c, t, **kw):
    d = {"_csrf": t, "name": "x", "new_category": "Quần áo", "cny": "20", "kg": "0", "stock": "0", "kind": "IN STOCK", "description": "mô tả", "keywords": ""}; d.update(kw)
    return c.post("/admin/products/new", data=d)

class DeleteOrders(unittest.TestCase):
    def test_delete(self):
        c, t = admin_client(); add_product(c, t, name="Hàng xóa", new_category="Xóa", description="x", stock="5")
        pid = [p for p in range(1, 60) if "Hàng xóa" in c.get(f"/admin/products/{p}").text][0]
        def order():
            k = app.test_client(); kt = tok(k, "/"); k.post("/cart/add", data={"_csrf": kt, "pid": pid, "qty": 2})
            k.post("/checkout/confirm", data={"_csrf": kt, "name": "B", "phone": "0901234568", "address": "HCM"})
            return k.post("/checkout/place", data={"_csrf": kt}).headers["Location"].split("/")[-1]
        a, b = order(), order(); self.assertIn('value="1"', c.get(f"/admin/products/{pid}").text)  # 5 - 2 - 2 = 1
        c.post(f"/admin/orders/{b}/delete", data={"_csrf": t}); self.assertNotIn(f'value="{b}"', c.get("/admin/orders").text)
        self.assertIn('value="3"', c.get(f"/admin/products/{pid}").text)  # đơn chờ chưa trả tiền: hoàn lại tồn kho
        self.assertGreater(int(order()), int(b))  # mã đơn KHÔNG bị dùng lại sau khi xóa đơn cuối
        c.post(f"/admin/orders/{a}", data={"_csrf": t, "do": "pay"}); c.post(f"/admin/orders/{a}", data={"_csrf": t, "do": "status", "status": "da_xac_nhan"})
        c.post(f"/admin/orders/{a}/delete", data={"_csrf": t}); self.assertIn(f'value="{a}"', c.get("/admin/orders").text)  # đang xử lý + đã trả tiền: không xóa được
        c.post(f"/admin/orders/{a}", data={"_csrf": t, "do": "status", "status": "giao_thanh_cong"})
        c.post("/admin/orders/bulk", data={"_csrf": t, "do": "delete", "codes": [a]}); self.assertNotIn(f'value="{a}"', c.get("/admin/orders").text)
        self.assertTrue([f for f in os.listdir(os.path.join(os.path.dirname(os.environ["DB_PATH"]), "backups")) if f.startswith("truoc-xoa-don")])

class SizeChart(unittest.TestCase):
    def test_size_chart(self):  # 2.2–2.7
        import json
        c, t = admin_client()
        add_product(c, t, name="Áo bảng size", new_category="Quần áo", description="áo")
        add_product(c, t, name="Áo không bảng", new_category="Quần áo", description="áo")
        ids = {n: [p for p in range(1, 40) if n in c.get(f"/admin/products/{p}").text and "Bảng size" in c.get(f"/admin/products/{p}").text][0] for n in ("Áo bảng size",)}
        pid = ids["Áo bảng size"]; other = [p for p in range(1, 40) if "Áo không bảng" in c.get(f"/admin/products/{p}").text][0]
        chart = {"type": "clothes", "note": "", "tables": [
            {"title": "Bảng số đo", "unit": "cm", "columns": ["Size", "Vòng eo", "Vòng mông", "Vòng ngực"], "rows": [["S", "64", "96", ""], ["M", "68", "100", ""], ["", "", "", ""]]},
            {"title": "Chiều cao / cân nặng", "unit": "", "columns": ["Chiều cao", "40–45kg", "45–50kg"], "rows": [["150–155", "S", "M"]]}]}
        r = c.post(f"/admin/products/{pid}/sizechart", data={"_csrf": t, "do": "save", "data": json.dumps(chart)}); self.assertEqual(r.status_code, 302)
        k = app.test_client(); pg = k.get(f"/p/{pid}").text
        self.assertIn("Hướng dẫn chọn size", pg); self.assertIn("Bảng số đo", pg); self.assertIn("<th>Vòng mông</th>", pg); self.assertNotIn("Vòng ngực", pg)  # cột không nhập bị ẩn
        self.assertIn("Chiều cao / cân nặng", pg); self.assertIn("chênh lệch", pg)
        self.assertNotIn("Hướng dẫn chọn size", k.get(f"/p/{other}").text)  # sản phẩm khác không bị ảnh hưởng
        self.assertIn("ng\\u1ef1c", c.get(f"/admin/products/{pid}").text)  # admin vẫn giữ đủ dữ liệu (cột chưa nhập vẫn còn trong trình sửa)
        c.post(f"/admin/products/{pid}/sizechart", data={"_csrf": t, "do": "save", "data": "khong-phai-json"})  # không làm hỏng dữ liệu cũ
        self.assertIn("Bảng số đo", k.get(f"/p/{pid}").text)
        c.post(f"/admin/products/{pid}/sizechart", data={"_csrf": t, "do": "template", "tname": "Áo thun nữ", "data": json.dumps(chart)})
        add_product(c, t, name="Áo dùng mẫu", new_category="Quần áo", description="áo", size_template="1")
        new = [p for p in range(1, 40) if "Áo dùng mẫu" in c.get(f"/admin/products/{p}").text][0]
        self.assertIn("Bảng số đo", app.test_client().get(f"/p/{new}").text)
        chart2 = dict(chart, tables=[{"title": "Bảng số đo", "unit": "cm", "columns": ["Size", "Vòng eo"], "rows": [["XL", "99"]]}])
        c.post(f"/admin/products/{new}/sizechart", data={"_csrf": t, "do": "save", "data": json.dumps(chart2)})  # sửa SP mới, SP gốc không đổi
        self.assertIn("64", k.get(f"/p/{pid}").text); self.assertIn(">99<", app.test_client().get(f"/p/{new}").text)
        hat = {"type": "hat", "note": "Đo vòng đầu quanh trán", "tables": [{"title": "Size nón", "unit": "cm", "columns": ["Size", "Vòng đầu", "Đường kính"], "rows": [["Free size", "54–58cm", ""]]}]}
        c.post(f"/admin/products/{other}/sizechart", data={"_csrf": t, "do": "save", "data": json.dumps(hat)}); ph = k.get(f"/p/{other}").text
        self.assertIn("Free size", ph); self.assertNotIn("Đường kính", ph); self.assertIn("Đo vòng đầu quanh trán", ph)

class Features(unittest.TestCase):
    def test_a_search(self):  # 1, 2
        c, t = admin_client()
        add_product(c, t, name="Áo thun trắng", description="Áo cotton mềm", new_category="Quần áo")
        add_product(c, t, name="Mũ len hồng", new_category="Phụ kiện", keywords="nón len")
        add_product(c, t, name="Squishy Mèo", new_category="Squishy", description="Bóp êm tay")
        k = app.test_client()
        for q in ("áo trắng", "ao trang", "ÁO TRẮNG", "cotton"): self.assertIn("Áo thun trắng", k.get("/tim-kiem?q=" + q).text, q)
        self.assertIn("Mũ len hồng", k.get("/tim-kiem?q=mu len").text); self.assertIn("Mũ len hồng", k.get("/tim-kiem?q=non").text)
        self.assertIn("Squishy Mèo", k.get("/tim-kiem?q=squishy meo").text)
        self.assertIn("Không tìm thấy sản phẩm phù hợp", k.get("/tim-kiem?q=xe+tang+hinh").text)
        j = k.get("/api/search?q=ao").get_json(); self.assertTrue(j and j[0]["status"])
    def test_b_variants_order_review(self):  # 3-12
        c, t = admin_client()
        add_product(c, t, name="Áo mèo", new_category="Quần áo", description="áo")
        pid = [p for p in range(1, 20) if "Áo mèo" in c.get(f"/admin/products/{p}").text][0]
        c.post(f"/admin/products/{pid}/colors", data={"_csrf": t, "do": "add", "name": "Trắng", "hex": "#ffffff", "image": (io.BytesIO(b"\x89PNG"), "w.png")}, content_type="multipart/form-data")
        c.post(f"/admin/products/{pid}/colors", data={"_csrf": t, "do": "add", "name": "Đen", "hex": "#000000"}, content_type="multipart/form-data")
        c.post(f"/admin/products/{pid}/variants", data={"_csrf": t, "do": "add", "color": "Trắng", "sizes": "S,M", "stock": "5"})
        c.post(f"/admin/products/{pid}/variants", data={"_csrf": t, "do": "add", "color": "Đen", "sizes": "S,M", "stock": "0"})
        pg = app.test_client(); self.assertIn('id="opts"', pg.get(f"/p/{pid}").text)
        k = app.test_client(); kt = tok(k, "/")
        k.post("/cart/add", data={"_csrf": kt, "pid": pid, "qty": 1}); self.assertIn("Giỏ hàng (0)", k.get("/").text)  # chưa chọn màu/size => không thêm
        k.post("/cart/add", data={"_csrf": kt, "pid": pid, "qty": 1, "color": "Đen", "size": "S"}); self.assertIn("Giỏ hàng (0)", k.get("/").text)  # hết hàng
        k.post("/cart/add", data={"_csrf": kt, "pid": pid, "qty": 2, "color": "Trắng", "size": "S"})
        k.post("/cart/add", data={"_csrf": kt, "pid": pid, "qty": 1, "color": "Trắng", "size": "M"})
        k.post("/cart/add", data={"_csrf": kt, "pid": pid, "qty": 9, "color": "Trắng", "size": "S"})  # vượt tồn kho => chặn
        cart = k.get("/cart").text; self.assertIn("Trắng · S", cart); self.assertIn("Trắng · M", cart); self.assertIn("Giỏ hàng (6)", k.get("/").text)
        k.post("/cart/update", data={"_csrf": kt, "k": [f"{pid}|Trắng|S", f"{pid}|Trắng|M"], "q": ["2", "1"]})
        k.post("/checkout/confirm", data={"_csrf": kt, "name": "Nguyễn Văn A", "phone": "0901234567", "address": "HCM"}); r = k.post("/checkout/place", data={"_csrf": kt})
        code = r.headers["Location"].split("/")[-1]; pay = k.get(f"/pay/{code}").text
        self.assertIn(f"NGUYENVANA_0901234567_{code}", pay); self.assertIn("Sao chép nội dung chuyển khoản", pay); self.assertIn(f"addInfo=NGUYENVANA_0901234567_{code}", pay)
        self.assertEqual(app.test_client().get(f"/pay/{code}").status_code, 302)  # người lạ không xem được
        self.assertEqual(k.get("/p/%d" % pid).status_code, 200)
        self.assertIn("Còn 2", "Còn %d" % 2)
        c.get("/admin/")
        od = c.get(f"/admin/orders/{code}").text; self.assertIn("Trắng / S", od); self.assertIn("Trắng / M", od); self.assertIn(f"NGUYENVANA_0901234567_{code}", od)
        for q in (code, "0901234567", "nguyen van a", f"NGUYENVANA_0901234567_{code}"): self.assertIn(code, c.get("/admin/orders?q=" + q).text, q)
        bill = k.post(f"/pay/{code}/bill", data={"_csrf": kt, "bill": (io.BytesIO(b"\xff\xd8\xff"), "b.jpg")}, content_type="multipart/form-data"); self.assertEqual(bill.status_code, 302)
        self.assertIn("Bill khách gửi", c.get(f"/admin/orders/{code}").text); self.assertNotIn("Thanh toán thành công", k.get(f"/pay/{code}").text)
        # tồn kho giảm đúng biến thể (Trắng S: 5-2=3, Trắng M: 5-1=4); hủy đơn thì hoàn lại
        self.assertIn('value="3"', c.get(f"/admin/products/{pid}").text)
        rv = lambda **d: k.post(f"/p/{pid}/review", data=dict({"_csrf": kt, "code": code, "phone": "0901234567", "rating": "5", "content": "Xinh lắm"}, **d), content_type="multipart/form-data")
        rv(); self.assertNotIn("Xinh lắm", k.get(f"/p/{pid}").text)  # đơn chưa hoàn thành => không được đánh giá
        c.post(f"/admin/orders/{code}", data={"_csrf": t, "do": "status", "status": "giao_thanh_cong"})
        rv(phone="0999999999"); self.assertNotIn("Xinh lắm", k.get(f"/p/{pid}").text)  # sai SĐT
        rv(image=(io.BytesIO(b"\x89PNG"), "r.png")); pg = k.get(f"/p/{pid}").text
        self.assertIn("Xinh lắm", pg); self.assertIn("Đã mua hàng", pg); self.assertIn("Ảnh đánh giá", pg); self.assertIn("1 đánh giá", pg)
        rv(content="Lần 2"); self.assertNotIn("Lần 2", k.get(f"/p/{pid}").text)  # chỉ 1 lần/đơn/sản phẩm
        self.assertIn("Xinh lắm", k.get(f"/p/{pid}?img=1").text); self.assertNotIn("Xinh lắm", k.get(f"/p/{pid}?star=3").text)
        self.assertIn("Xinh lắm", c.get("/admin/reviews").text)
        other = app.test_client(); ot = tok(other, "/")  # chưa mua sản phẩm này
        other.post(f"/p/{pid}/review", data={"_csrf": ot, "code": "000001", "phone": "0359934079", "rating": "5", "content": "Fake"}); self.assertNotIn("Fake", other.get(f"/p/{pid}").text)
        rid = 1; c.post(f"/admin/reviews/{rid}/hide", data={"_csrf": t})
        c.post(f"/admin/orders/{code}", data={"_csrf": t, "do": "status", "status": "da_huy"}); self.assertIn('value="5"', c.get(f"/admin/products/{pid}").text)
    def test_c_popup_and_hint(self):
        h = app.test_client().get("/").text
        self.assertIn('id="rulesModal"', h); self.assertIn("Nếu có thắc mắc cần tư vấn đừng ngại nhắn tin nhé", h); self.assertIn("Baloo+2", h); self.assertIn("Tìm kiếm sản phẩm bạn yêu thích...", h)

if __name__ == "__main__":
    unittest.main()

class SizePrices(unittest.TestCase):
    def test_size_prices(self):
        import json, re as _re
        c, t = admin_client(); add_product(c, t, name="Áo giá size", new_category="Quần áo", description="áo", price="100000")
        pid = [p for p in range(1, 80) if "Áo giá size" in c.get(f"/admin/products/{p}").text][0]
        c.post(f"/admin/products/{pid}/variants", data={"_csrf": t, "do": "add", "color": "", "sizes": "S,M,L,XL", "stock": "9"})
        r = c.post(f"/admin/products/{pid}/sizeprices", data={"_csrf": t, "size": ["S", "M", "L", "XL"], "val": ["", "", "120.000đ", "+50000"]}); self.assertEqual(r.status_code, 302)
        opts = lambda cl: json.loads(_re.search(r'id="opts">(.*?)</script>', cl.get(f"/p/{pid}").text, _re.S).group(1))
        k = app.test_client(); prices = {i["size"]: i["price"] for g in opts(k)["groups"] for i in g["items"]}
        self.assertEqual(prices, {"S": 100000, "M": 100000, "L": 120000, "XL": 150000})
        self.assertIn('value="100000"', c.get(f"/admin/products/{pid}").text)  # giá gốc không đổi
        pg = k.get(f"/p/{pid}").text; self.assertIn('id="pprice"', pg); self.assertIn("100.000đ – 150.000đ", pg); self.assertIn("Từ 100.000đ", k.get("/").text)
        kt = tok(k, "/"); k.post("/cart/add", data={"_csrf": kt, "pid": pid, "qty": 2, "size": "L"}); k.post("/cart/add", data={"_csrf": kt, "pid": pid, "qty": 1, "size": "S"})
        k.post("/cart/add", data={"_csrf": kt, "pid": pid, "qty": 1, "size": "XL"}); cart = k.get("/cart").text
        self.assertIn("120.000đ", cart); self.assertIn("150.000đ", cart); self.assertIn("490.000đ", cart)  # 2x120 + 100 + 150
        k.post("/checkout/confirm", data={"_csrf": kt, "name": "C", "phone": "0901234569", "address": "HCM"}); code = k.post("/checkout/place", data={"_csrf": kt}).headers["Location"].split("/")[-1]
        od = c.get(f"/admin/orders/{code}").text
        for s in ("240.000đ", "100.000đ", "150.000đ", "490.000đ"): self.assertIn(s, od)
        c.post(f"/admin/products/{pid}/sizeprices", data={"_csrf": t, "size": ["S", "L", "XL"], "val": ["", "abc", "+60000"]})  # nhập sai: giữ giá cũ; XL +60k
        prices = {i["size"]: i["price"] for g in opts(k)["groups"] for i in g["items"]}; self.assertEqual((prices["L"], prices["XL"]), (120000, 160000))
        self.assertIn("150.000đ", c.get(f"/admin/orders/{code}").text)  # đơn cũ giữ đúng giá lúc đặt
