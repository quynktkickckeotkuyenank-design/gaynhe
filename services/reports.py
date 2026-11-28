"""Báo cáo KPI, doanh thu, giá vốn, phí cân, lợi nhuận. Doanh thu/lợi nhuận chỉ tính đơn ĐÃ THANH TOÁN và không bị hủy."""
from datetime import date, timedelta
from services.orders import SHIPPING

def date_range(preset, d1=None, d2=None):
    t = date.today()
    try:
        if preset == "day": return t, t
        if preset == "week": return t - timedelta(days=t.weekday()), t
        if preset == "year": return date(t.year, 1, 1), t
        if preset == "custom" and d1 and d2: return date.fromisoformat(d1), date.fromisoformat(d2)
    except ValueError:
        pass
    return date(t.year, t.month, 1), t

def summary(db, a, b):
    a, b = a.isoformat(), b.isoformat()
    orders = db.execute("SELECT * FROM orders WHERE date(created_at) BETWEEN ? AND ?", (a, b)).fetchall()
    items = {r["order_code"]: r for r in db.execute(
        "SELECT i.order_code, SUM(i.cost*i.qty) c, SUM(i.ship_fee*i.qty) f, SUM(i.qty) q FROM order_items i JOIN orders o ON o.code=i.order_code "
        "WHERE date(o.created_at) BETWEEN ? AND ? GROUP BY i.order_code", (a, b))}
    k = dict(total=len(orders), new=0, waiting=0, paid=0, shipping=0, finished=0, cancelled=0, sold=0)
    m = dict(rev=0, cost=0, fee=0, kg=0, fee_est_w=0, fee_real_w=0, with_w=0, no_w=0)
    days, today = {}, date.today().isoformat()
    for o in orders:
        st, it = o["status"], items.get(o["code"])
        q, c, f = (it["q"], it["c"], it["f"]) if it else (0, 0, 0)
        k["new"] += o["created_at"][:10] == today
        k["waiting"] += st == "cho_xac_nhan"
        k["paid"] += o["pay_status"] == "paid"
        k["shipping"] += st in SHIPPING
        k["finished"] += st == "giao_thanh_cong" or bool(o["done"])
        if st == "da_huy":
            k["cancelled"] += 1
            continue
        if o["pay_status"] != "paid":
            continue
        k["sold"] += q
        real = o["actual_weight_fee"] if o["actual_weight_fee"] is not None else f
        m["rev"] += o["total"]; m["cost"] += c; m["fee"] += real
        days[o["created_at"][:10]] = days.get(o["created_at"][:10], 0) + o["total"]
        if o["weight_actual"]:
            m["with_w"] += 1; m["kg"] += o["weight_actual"]; m["fee_est_w"] += f; m["fee_real_w"] += o["actual_weight_fee"] or 0
        else:
            m["no_w"] += 1
    exp = db.execute("SELECT COALESCE(SUM(amount),0) s FROM expenses WHERE day BETWEEN ? AND ?", (a, b)).fetchone()["s"]
    gross = m["rev"] - m["cost"] - m["fee"]
    return dict(k=k, m=m, gross=gross, expenses=exp, net=gross - exp, days=sorted(days.items()), a=a, b=b)
