from datetime import date

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from models import db, TradeGroup, TradeRecord

trades_bp = Blueprint("trades", __name__)


def _current_user_id():
    return int(get_jwt_identity())


# ─── 交易组 CRUD ────────────────────────────────────────────


@trades_bp.route("/groups", methods=["POST"])
@jwt_required()
def create_group():
    """新建交易组（首次买入一支股票时创建）"""
    data = request.get_json(silent=True) or {}
    stock_code = (data.get("stock_code") or "").strip()
    stock_name = (data.get("stock_name") or "").strip()

    if not stock_code or not stock_name:
        return jsonify({"msg": "股票代码和名称不能为空"}), 400

    group = TradeGroup(
        user_id=_current_user_id(),
        stock_code=stock_code,
        stock_name=stock_name,
    )
    db.session.add(group)
    db.session.commit()
    return jsonify(group.to_dict()), 201


@trades_bp.route("/groups", methods=["GET"])
@jwt_required()
def list_groups():
    """获取当前用户所有交易组"""
    uid = _current_user_id()
    groups = TradeGroup.query.filter_by(user_id=uid).order_by(TradeGroup.created_at.desc()).all()
    return jsonify([g.to_dict() for g in groups])


@trades_bp.route("/groups/<int:group_id>", methods=["GET"])
@jwt_required()
def get_group(group_id):
    """获取单个交易组详情"""
    group = db.session.get(TradeGroup, group_id)
    if not group or group.user_id != _current_user_id():
        return jsonify({"msg": "交易组不存在"}), 404
    return jsonify(group.to_dict())


@trades_bp.route("/groups/<int:group_id>/close", methods=["PUT"])
@jwt_required()
def close_group(group_id):
    """结束（关闭）一轮交易"""
    group = db.session.get(TradeGroup, group_id)
    if not group or group.user_id != _current_user_id():
        return jsonify({"msg": "交易组不存在"}), 404
    group.is_closed = True
    db.session.commit()
    return jsonify(group.to_dict())


@trades_bp.route("/groups/<int:group_id>", methods=["DELETE"])
@jwt_required()
def delete_group(group_id):
    """删除交易组（同时删除所有记录）"""
    group = db.session.get(TradeGroup, group_id)
    if not group or group.user_id != _current_user_id():
        return jsonify({"msg": "交易组不存在"}), 404
    TradeRecord.query.filter_by(group_id=group_id).delete()
    db.session.delete(group)
    db.session.commit()
    return jsonify({"msg": "已删除"})


# ─── 交易记录 CRUD ──────────────────────────────────────────


@trades_bp.route("/groups/<int:group_id>/records", methods=["POST"])
@jwt_required()
def add_record(group_id):
    """向交易组添加一条交易记录"""
    group = db.session.get(TradeGroup, group_id)
    if not group or group.user_id != _current_user_id():
        return jsonify({"msg": "交易组不存在"}), 404

    data = request.get_json(silent=True) or {}

    trade_date_str = data.get("trade_date")
    action = (data.get("action") or "").strip().lower()
    price = data.get("price")
    position_pct = data.get("position_pct")

    if not trade_date_str or action not in ("buy", "sell") or price is None or position_pct is None:
        return jsonify({"msg": "缺少必填字段: trade_date, action, price, position_pct"}), 400

    try:
        trade_date = date.fromisoformat(trade_date_str)
    except (ValueError, TypeError):
        return jsonify({"msg": "日期格式无效，使用 YYYY-MM-DD"}), 400

    record = TradeRecord(
        group_id=group_id,
        trade_date=trade_date,
        action=action,
        price=float(price),
        position_pct=float(position_pct),
        profit_pct=data.get("profit_pct"),
        rating=data.get("rating"),
        summary=(data.get("summary") or "").strip() or None,
    )
    db.session.add(record)
    db.session.commit()
    return jsonify(record.to_dict()), 201


@trades_bp.route("/records/<int:record_id>", methods=["PUT"])
@jwt_required()
def update_record(record_id):
    """修改交易记录"""
    record = db.session.get(TradeRecord, record_id)
    if not record:
        return jsonify({"msg": "记录不存在"}), 404
    group = db.session.get(TradeGroup, record.group_id)
    if not group or group.user_id != _current_user_id():
        return jsonify({"msg": "无权操作"}), 403

    data = request.get_json(silent=True) or {}
    for field in ("trade_date", "action", "price", "position_pct", "profit_pct", "rating", "summary"):
        if field in data:
            value = data[field]
            if field == "trade_date":
                value = date.fromisoformat(value)
            if field == "action":
                value = value.strip().lower()
            setattr(record, field, value)

    db.session.commit()
    return jsonify(record.to_dict())


@trades_bp.route("/records/<int:record_id>", methods=["DELETE"])
@jwt_required()
def delete_record(record_id):
    """删除单条交易记录"""
    record = db.session.get(TradeRecord, record_id)
    if not record:
        return jsonify({"msg": "记录不存在"}), 404
    group = db.session.get(TradeGroup, record.group_id)
    if not group or group.user_id != _current_user_id():
        return jsonify({"msg": "无权操作"}), 403

    db.session.delete(record)
    db.session.commit()
    return jsonify({"msg": "已删除"})


# ─── 快捷创建（一步完成交易组 + 记录） ─────────────────────


@trades_bp.route("/quick-create", methods=["POST"])
@jwt_required()
def quick_create():
    """
    一步完成：
    - 如果指定了 group_id，直接向该组添加记录
    - 如果提供了 stock_code 且存在未关闭的交易组，添加到该组
    - 否则新建交易组并添加首条记录
    """
    uid = _current_user_id()
    data = request.get_json(silent=True) or {}

    stock_code = (data.get("stock_code") or "").strip()
    stock_name = (data.get("stock_name") or "").strip()
    group_id = data.get("group_id")
    trade_date_str = data.get("trade_date")
    action = (data.get("action") or "").strip().lower()
    price = data.get("price")
    position_pct = data.get("position_pct")

    # 校验必填字段
    if not trade_date_str or action not in ("buy", "sell") or price is None or position_pct is None:
        return jsonify({"msg": "缺少必填字段: trade_date, action, price, position_pct"}), 400

    try:
        trade_date = date.fromisoformat(trade_date_str)
    except (ValueError, TypeError):
        return jsonify({"msg": "日期格式无效，使用 YYYY-MM-DD"}), 400

    # 确定交易组
    group = None
    if group_id:
        group = db.session.get(TradeGroup, group_id)
        if not group or group.user_id != uid:
            return jsonify({"msg": "交易组不存在"}), 404
    else:
        if not stock_code or not stock_name:
            return jsonify({"msg": "股票代码和名称不能为空"}), 400
        # 查找已有交易组（同一股票只有一个组）
        group = (
            TradeGroup.query
            .filter_by(user_id=uid, stock_code=stock_code)
            .first()
        )
        if not group:
            sector = (data.get("sector") or "").strip()
            group = TradeGroup(user_id=uid, stock_code=stock_code, stock_name=stock_name, sector=sector)
            db.session.add(group)
            db.session.flush()  # 获取 group.id

    record = TradeRecord(
        group_id=group.id,
        trade_date=trade_date,
        action=action,
        price=float(price),
        position_pct=float(position_pct),
        profit_pct=data.get("profit_pct"),
        rating=data.get("rating"),
        summary=(data.get("summary") or "").strip() or None,
    )
    db.session.add(record)
    db.session.commit()

    result = group.to_dict()
    result["new_record"] = record.to_dict()
    return jsonify(result), 201


@trades_bp.route("/search-group", methods=["GET"])
@jwt_required()
def search_group():
    """根据股票代码查询用户的交易组"""
    uid = _current_user_id()
    stock_code = (request.args.get("stock_code") or "").strip()
    if not stock_code:
        return jsonify([])
    groups = (
        TradeGroup.query
        .filter_by(user_id=uid, stock_code=stock_code)
        .all()
    )
    return jsonify([g.to_dict() for g in groups])


# ─── 聚合查询 ──────────────────────────────────────────────


@trades_bp.route("/all", methods=["GET"])
@jwt_required()
def all_records():
    """
    获取当前用户所有记录，支持分类视图和分页：
    ?view=time&order=desc&page=1&page_size=20
    ?view=stock&page=1&page_size=20
    """
    uid = _current_user_id()
    view = request.args.get("view", "time")
    order = request.args.get("order", "desc")
    page = max(1, int(request.args.get("page", 1)))
    page_size = min(100, max(1, int(request.args.get("page_size", 20))))

    if view == "stock":
        query = TradeGroup.query.filter_by(user_id=uid).order_by(TradeGroup.stock_code)
        total = query.count()
        groups = query.offset((page - 1) * page_size).limit(page_size).all()
        return jsonify({
            "items": [g.to_dict() for g in groups],
            "total": total,
            "page": page,
            "page_size": page_size,
        })

    # 默认按时间
    order_col = TradeRecord.trade_date.desc() if order == "desc" else TradeRecord.trade_date.asc()
    base_query = (
        db.session.query(TradeRecord)
        .join(TradeGroup, TradeRecord.group_id == TradeGroup.id)
        .filter(TradeGroup.user_id == uid)
    )
    total = base_query.count()
    records = base_query.order_by(order_col).offset((page - 1) * page_size).limit(page_size).all()

    result = []
    for r in records:
        d = r.to_dict()
        g = db.session.get(TradeGroup, r.group_id)
        d["stock_code"] = g.stock_code
        d["stock_name"] = g.stock_name
        d["sector"] = g.sector
        result.append(d)
    return jsonify({
        "items": result,
        "total": total,
        "page": page,
        "page_size": page_size,
    })


# ─── 统计 ──────────────────────────────────────────────────


@trades_bp.route("/stats", methods=["GET"])
@jwt_required()
def stats():
    """用户交易统计数据"""
    uid = _current_user_id()
    total_groups = TradeGroup.query.filter_by(user_id=uid).count()
    open_groups = TradeGroup.query.filter_by(user_id=uid).count()
    total_records = (
        db.session.query(TradeRecord)
        .join(TradeGroup, TradeRecord.group_id == TradeGroup.id)
        .filter(TradeGroup.user_id == uid)
        .count()
    )
    # 持股数量 = 不同的股票代码数
    holding_stocks = (
        db.session.query(db.func.count(db.func.distinct(TradeGroup.stock_code)))
        .filter_by(user_id=uid)
        .scalar() or 0
    )
    return jsonify({
        "total_groups": total_groups,
        "open_groups": open_groups,
        "total_records": total_records,
        "holding_stocks": holding_stocks,
    })


# ─── Excel 导出 ────────────────────────────────────────────


@trades_bp.route("/export", methods=["GET"])
@jwt_required()
def export_excel():
    """将用户所有交易记录导出为 Excel"""
    from io import BytesIO
    from flask import send_file
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

    uid = _current_user_id()
    groups = (
        TradeGroup.query.filter_by(user_id=uid)
        .order_by(TradeGroup.stock_code)
        .all()
    )

    wb = Workbook()
    ws = wb.active
    ws.title = "交易记录"

    # 表头样式
    header_font = Font(bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill(start_color="1a1a2e", end_color="1a1a2e", fill_type="solid")
    header_align = Alignment(horizontal="center", vertical="center")
    thin_border = Border(
        left=Side(style="thin"), right=Side(style="thin"),
        top=Side(style="thin"), bottom=Side(style="thin"),
    )

    headers = ["股票代码", "股票名称", "板块", "交易日期", "操作",
               "价格", "仓位%", "盈利%", "评分", "复盘总结"]
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_align
        cell.border = thin_border

    row = 2
    for g in groups:
        for r in g.records.all():
            ws.cell(row=row, column=1, value=g.stock_code)
            ws.cell(row=row, column=2, value=g.stock_name)
            ws.cell(row=row, column=3, value=g.sector or "")
            ws.cell(row=row, column=4, value=r.trade_date.isoformat() if r.trade_date else "")
            ws.cell(row=row, column=5, value="买入" if r.action == "buy" else "卖出")
            ws.cell(row=row, column=6, value=r.price)
            ws.cell(row=row, column=7, value=r.position_pct)
            ws.cell(row=row, column=8, value=r.profit_pct if r.profit_pct is not None else "")
            ws.cell(row=row, column=9, value=r.rating if r.rating is not None else "")
            ws.cell(row=row, column=10, value=r.summary or "")
            for col in range(1, 11):
                ws.cell(row=row, column=col).border = thin_border
            row += 1

    # 自动列宽
    for col in ws.columns:
        max_len = 0
        col_letter = col[0].column_letter
        for cell in col:
            try:
                val_len = len(str(cell.value or ""))
                if val_len > max_len:
                    max_len = val_len
            except Exception:
                pass
        ws.column_dimensions[col_letter].width = min(max_len + 4, 50)

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return send_file(
        buf,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name="trading_journal.xlsx",
    )
