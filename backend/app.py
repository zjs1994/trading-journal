from flask import Flask, make_response
from flask_cors import CORS
from flask_jwt_extended import JWTManager

from config import Config
from models import db


def create_app():
    app = Flask(__name__, static_folder="../frontend", static_url_path="")
    app.config.from_object(Config)

    # 扩展初始化
    CORS(app, supports_credentials=True)
    JWTManager(app)
    db.init_app(app)

    # 注册蓝图
    from routes.auth import auth_bp
    from routes.trades import trades_bp
    from routes.stock import stock_bp
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(trades_bp, url_prefix="/api/trades")
    app.register_blueprint(stock_bp, url_prefix="/api/stock")

    # 前端入口（禁止缓存，开发阶段确保加载最新文件）
    @app.route("/")
    def index():
        resp = make_response(app.send_static_file("index.html"))
        resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        resp.headers["Pragma"] = "no-cache"
        resp.headers["Expires"] = "0"
        return resp

    # 自动建表
    with app.app_context():
        db.create_all()

    return app
