"""SPX Shipping — module CHỜ tích hợp. Chưa có API => không tạo mã/ trạng thái giả.
Khi được SPX cấp API: đặt SPX_PARTNER_ID, SPX_SECRET (biến môi trường) rồi viết thân hàm create_shipment ở đây (chỉ sửa file này)."""
import os

class NotConnected(Exception):
    pass

def is_connected():
    return bool(os.environ.get("SPX_PARTNER_ID") and os.environ.get("SPX_SECRET"))

def test_connection():
    if not is_connected():
        return False, "Chưa nhập SPX_PARTNER_ID / SPX_SECRET."
    return False, "Đã có thông tin nhưng chưa viết phần gọi API (chờ tài liệu SPX)."

def payload_for(order, items):
    """Dữ liệu sẽ gửi SPX (đã sẵn sàng)."""
    return {"receiver_name": order["name"], "receiver_phone": order["phone"], "receiver_address": order["new_address"] or order["address"],
            "items": [{"name": i["name"], "qty": i["qty"]} for i in items], "weight_kg": order["weight_actual"] or 0, "cod": 0, "note": order["note"] or ""}

def create_shipment(order, items):
    if not is_connected():
        raise NotConnected("Chưa kết nối SPX")
    raise NotConnected("Chưa tích hợp API SPX")  # TODO: gọi API thật, trả về mã vận đơn
