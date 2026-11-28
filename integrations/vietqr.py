"""Tạo link ảnh VietQR đúng số tiền + nội dung = mã đơn."""
from urllib.parse import quote

def qr_url(bank_bin, account, owner, amount, content):
    return f"https://img.vietqr.io/image/{bank_bin}-{account}-compact2.png?amount={int(amount)}&addInfo={quote(content)}&accountName={quote(owner)}"
