"""SePay webhook. Cần biến môi trường SEPAY_API_KEY (xem docs/PAYMENT_SETUP.md). Chưa có key => KHÔNG xác nhận giao dịch nào."""
import hmac, os, re

def api_key():
    return os.environ.get("SEPAY_API_KEY", "")

def is_connected():
    return bool(api_key())

def verify(headers):
    """SePay gửi header: Authorization: Apikey <KEY>"""
    k = api_key()
    got = headers.get("Authorization", "")
    return bool(k) and hmac.compare_digest(got, "Apikey " + k)

def find_code(text):
    # mã đơn mới = 6 chữ số (vd 000125) đứng riêng; vẫn nhận mã cũ dạng NPxxxxx
    m = re.search(r"NP[A-Z0-9]{5}|(?<!\d)\d{6}(?!\d)", (text or "").upper())
    return m.group(0) if m else None
