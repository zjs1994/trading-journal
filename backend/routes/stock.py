"""股票信息查询 API"""
from flask import Blueprint, request, jsonify

import stock_service

stock_bp = Blueprint("stock", __name__)


@stock_bp.route("/search", methods=["GET"])
def search():
    """
    股票代码/名称联想搜索
    ?q=600519  或  ?q=贵州
    ?by=code  (默认) 或  ?by=name
    """
    q = (request.args.get("q") or "").strip()
    by = request.args.get("by", "code")
    if not q or len(q) < 1:
        return jsonify([])
    if by == "name":
        results = stock_service.search_by_name(q, limit=10)
    else:
        results = stock_service.search_by_code(q, limit=10)
    return jsonify(results)


@stock_bp.route("/info", methods=["GET"])
def info():
    """
    精确查询股票信息
    ?code=600519  或  ?name=贵州茅台
    返回 { code, name }
    """
    code = (request.args.get("code") or "").strip()
    name = (request.args.get("name") or "").strip()

    result = None
    if code:
        result = stock_service.get_stock_info(code)
    elif name:
        result = stock_service.get_stock_info_by_name(name)

    if not result:
        return jsonify({"msg": "未找到该股票"}), 404
    return jsonify(result)


@stock_bp.route("/price", methods=["GET"])
def price():
    """
    获取实时行情
    ?code=600519
    返回 { code, name, open, price, high, low }
    """
    code = (request.args.get("code") or "").strip()
    if not code:
        return jsonify({"msg": "请提供股票代码"}), 400
    data = stock_service.get_realtime_price(code)
    if not data:
        return jsonify({"msg": "行情查询失败"}), 404
    return jsonify(data)


@stock_bp.route("/sector", methods=["GET"])
def sector():
    """
    获取行业板块
    ?code=600519
    返回 { code, sector }
    """
    code = (request.args.get("code") or "").strip()
    if not code:
        return jsonify({"msg": "请提供股票代码"}), 400
    s = stock_service.get_stock_sector(code)
    return jsonify({"code": code, "sector": s})
