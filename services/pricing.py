"""CÔNG THỨC GIÁ & TIỀN CÂN — muốn đổi công thức, sửa file này."""
import math
from decimal import Decimal

def weight_fee(kg, per_kg=33000):
    """Tiền cân = làm tròn lên nghìn (kg x 33.000). 0kg = 0đ."""
    kg = Decimal(str(kg or 0))
    if kg <= 0:
        return 0
    return int(math.ceil(kg * Decimal(per_kg) / 1000) * 1000)

def ship_component(kg, per_kg=33000, default_fee=4000):
    """Phần tiền cân cộng vào giá: kg > 0 -> tính theo cân; kg = 0 -> chỉ phí mặc định 4.000đ."""
    return weight_fee(kg, per_kg) if Decimal(str(kg or 0)) > 0 else int(default_fee)

def suggest(cny, rate, kg, per_kg=33000, default_fee=4000):
    """Luôn tính lại từ giá tệ + tỉ giá + cân (không tính từ giá đã lưu) => không bao giờ cộng phí cân 2 lần."""
    cost = int(round(float(cny or 0) * float(rate)))
    fee = ship_component(kg, per_kg, default_fee)
    return {"cost": cost, "ship_fee": fee, "price": cost + fee}
