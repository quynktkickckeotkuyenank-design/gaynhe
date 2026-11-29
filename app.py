"""Điểm khởi động web. PythonAnywhere dùng: from app import app as application"""
import secrets
from flask import Flask, session, request, abort
from markupsafe import Markup
import config, db
from routes import customer, admin, webhook

def create_app():
    app = Flask(__name__)
    app.secret_key = config.secret_key()
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    db.init_db()
    app.teardown_appcontext(db.close_db)
    app.jinja_env.filters["vnd"] = lambda n: f"{int(n or 0):,}".replace(",", ".") + "đ"

    def token():
        if "_csrf" not in session:
            session["_csrf"] = secrets.token_hex(16)
        return session["_csrf"]
    app.jinja_env.globals["csrf"] = lambda: Markup(f'<input type="hidden" name="_csrf" value="{token()}">')

    @app.before_request
    def csrf_check():  # chống giả mạo form; webhook dùng API key riêng nên bỏ qua
        if request.method == "POST" and request.endpoint != "webhook.sepay_hook":
            if not session.get("_csrf") or request.form.get("_csrf") != session["_csrf"]:
                abort(400)

    @app.context_processor
    def common():
        socials = [tuple(l.split("|", 1)) for l in db.setting("social").splitlines() if "|" in l]
        zalo = next((u for n, u in socials if n.lower() == "zalo"), "https://zalo.me/0359934079")
        head = ["Hàng PRE-ORDER về trong 10–17 ngày nha.", "Mua số lượng lớn vui lòng inbox riêng để nhận giá ưu đãi."]
        rules = head + [r for r in db.setting("rules").splitlines() if r.strip()]
        return dict(rules=rules, cart_count=sum(session.get("cart", {}).values()), socials=socials, zalo=zalo)

    for bp in (customer.bp, admin.bp, webhook.bp):
        app.register_blueprint(bp)
    return app

app = create_app()
application = app
