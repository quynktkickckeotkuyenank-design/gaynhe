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

def suggest(cny, rate, kg, per_kg=33000, default_fee=4000, markup=1.2):
    """Giá bán dự kiến = (giá tệ x tỉ giá) x HỆ SỐ 120% (làm tròn lên nghìn) + tiền cân.
    Hệ số chỉ nhân vào tiền hàng, KHÔNG nhân vào tiền cân. Luôn tính lại từ giá tệ + tỉ giá + cân => không cộng phí cân 2 lần.
    cost = giá vốn thật (chưa nhân hệ số) dùng để tính lợi nhuận."""
    cost = int(round(Decimal(str(cny or 0)) * Decimal(str(rate))))
    goods = int(math.ceil(Decimal(cost) * Decimal(str(markup)) / 1000) * 1000)
    fee = ship_component(kg, per_kg, default_fee)
    return {"cost": cost, "goods": goods, "ship_fee": fee, "price": goods + fee}
