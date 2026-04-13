from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone

db = SQLAlchemy()


class User(db.Model):
    """用户表"""
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # 关联
    trade_groups = db.relationship("TradeGroup", backref="user", lazy="dynamic")

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class TradeGroup(db.Model):
    """交易组 — 每只股票的一轮完整买卖构成一组"""
    __tablename__ = "trade_groups"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    stock_code = db.Column(db.String(16), nullable=False, index=True)
    stock_name = db.Column(db.String(64), nullable=False)
    sector = db.Column(db.String(64), nullable=True)  # 所属行业板块
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    is_closed = db.Column(db.Boolean, default=False)  # 该轮交易是否已结束

    # 关联
    records = db.relationship(
        "TradeRecord", backref="trade_group", lazy="dynamic",
        order_by="TradeRecord.trade_date"
    )

    def to_dict(self, include_records=True):
        result = {
            "id": self.id,
            "stock_code": self.stock_code,
            "stock_name": self.stock_name,
            "sector": self.sector,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "is_closed": self.is_closed,
        }
        if include_records:
            result["records"] = [r.to_dict() for r in self.records.all()]
        return result


class TradeRecord(db.Model):
    """单条交易记录（买入或卖出）"""
    __tablename__ = "trade_records"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    group_id = db.Column(db.Integer, db.ForeignKey("trade_groups.id"), nullable=False, index=True)
    trade_date = db.Column(db.Date, nullable=False)
    action = db.Column(db.String(4), nullable=False)  # buy / sell
    price = db.Column(db.Float, nullable=False)
    position_pct = db.Column(db.Float, nullable=False)  # 仓位比例 0-100
    profit_pct = db.Column(db.Float, nullable=True)     # 盈利比例（卖出时填写）
    rating = db.Column(db.Integer, nullable=True)        # 操作评分 1-10
    summary = db.Column(db.Text, nullable=True)          # 复盘总结
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id,
            "group_id": self.group_id,
            "trade_date": self.trade_date.isoformat() if self.trade_date else None,
            "action": self.action,
            "price": self.price,
            "position_pct": self.position_pct,
            "profit_pct": self.profit_pct,
            "rating": self.rating,
            "summary": self.summary,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
