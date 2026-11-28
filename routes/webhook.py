"""Nhận thông báo tiền về từ SePay. Xác thực API key, chống xử lý lặp (pay_tx.tx_id)."""
import sqlite3
from flask import Blueprint, request, jsonify
from db import get_db
from integrations import sepay
from services.orders import mark_paid, log

bp = Blueprint("webhook", __name__)

@bp.route("/webhook/sepay", methods=["POST"])
def sepay_hook():
    if not sepay.is_connected():
        return jsonify(success=False, error="chua cau hinh"), 503
    if not sepay.verify(request.headers):
        return jsonify(success=False), 401
    d = request.get_json(silent=True) or {}
    if d.get("transferType") != "in":
        return jsonify(success=True)
    db = get_db()
    code = sepay.find_code(d.get("content") or d.get("description"))
    o = db.execute("SELECT * FROM orders WHERE code=?", (code,)).fetchone() if code else None
    if not o:
        return jsonify(success=True)
    amount = int(d.get("transferAmount") or 0)
    try:
        db.execute("INSERT INTO pay_tx(tx_id,order_code,amount) VALUES(?,?,?)", (str(d.get("id")), code, amount))
    except sqlite3.IntegrityError:
        return jsonify(success=True)  # giao dịch đã xử lý rồi
    if o["pay_status"] != "paid" and amount >= o["total"]:
        mark_paid(db, code, amount, f"Đã nhận {amount:,}đ (SePay)")
    else:
        log(db, code, f"Nhận {amount:,}đ nhưng chưa đủ/đã thanh toán — admin kiểm tra"); db.commit()
    return jsonify(success=True)
