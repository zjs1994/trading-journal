"""
生成测试数据：用户 test/test1234，100条交易记录
覆盖场景：多只股票、不同板块、买入卖出配对、不同仓位/盈利/评分/日期
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from datetime import date, timedelta
import random

from app import create_app
from models import db, User, TradeGroup, TradeRecord
from werkzeug.security import generate_password_hash

app = create_app()

# 测试股票池 — 覆盖不同板块
STOCKS = [
    ("600519", "贵州茅台", "白酒"),
    ("300750", "宁德时代", "锂电池"),
    ("002594", "比亚迪", "新能源汽车"),
    ("000858", "五粮液", "白酒"),
    ("601318", "中国平安", "保险"),
    ("300059", "东方财富", "互联网金融"),
    ("002415", "海康威视", "安防"),
    ("600036", "招商银行", "银行"),
    ("000333", "美的集团", "家电"),
    ("688981", "中芯国际", "半导体"),
    ("300015", "爱尔眼科", "医疗服务"),
    ("601012", "隆基绿能", "光伏"),
    ("002475", "立讯精密", "消费电子"),
    ("600809", "山西汾酒", "白酒"),
    ("300124", "汇川技术", "工业自动化"),
    ("002230", "科大讯飞", "人工智能"),
    ("601899", "紫金矿业", "矿业"),
    ("300308", "中际旭创", "光模块"),
    ("000651", "格力电器", "家电"),
    ("600276", "恒瑞医药", "医药"),
]

# 复盘总结模板
SUMMARIES_BUY = [
    "MACD金叉，量价配合良好，突破20日均线买入。市场情绪偏暖，板块整体走强。",
    "基本面优异，业绩超预期。技术面站上60日均线，放量突破平台。仓位控制在合理范围内。",
    "行业景气度提升，政策利好频出。股价回踩支撑位后放量反弹，属于左侧交易。",
    "龙头标的回调到位，KDJ超卖信号出现。计划分批建仓，本次先买入底仓。",
    "板块轮动到位，资金流入明显。短期有催化剂，中期看好行业逻辑。情绪控制良好，按计划执行。",
    "均线多头排列，BOLL中轨支撑有效。盘口买盘积极，大单持续流入。这次操作比较有信心。",
    "利空出尽，筹码结构良好。底部放量，主力资金开始介入。计划持有1-2周观察。",
    "赛道长期看好，估值处于历史低位。技术面形成W底形态，右侧确认后买入。",
    "跟随市场热点操作。板块持续走强，个股量能持续放大。注意设好止损位。",
    "财报季前布局，预期公司业绩增长30%+。技术面处于上升通道内，回踩通道下沿买入。",
]

SUMMARIES_SELL = [
    "到达目标位，止盈离场。本轮交易收益符合预期，操作纪律执行到位。",
    "MACD顶背离，量价背离明显。板块开始走弱，主动减仓锁定利润。",
    "跌破关键支撑位，按止损计划执行。这次判断失误，需要反思入场时机的选择。",
    "大盘系统性风险加大，减仓避险。个股基本面没有变化，后续回调后可考虑重新介入。",
    "持有周期已到，按照交易计划止盈。虽然还有上涨空间，但严格执行纪律更重要。",
    "获利了结。板块进入调整期，资金面开始外流。保住利润等待下一次机会。",
    "业绩不及预期，逻辑被破坏。果断止损出局，避免更大损失。复盘看入场前的分析不够细致。",
    "追高买入后被套，及时止损认错。下次要等回调确认后再入场，不追高。",
    "波段高点卖出，计划回调后再接回。技术面出现明显的顶部信号。",
    "仓位管理需要，降低整体持仓。个股本身没有问题，但需要释放资金配置其他标的。",
]

# 价格区间（模拟不同价位的股票）
PRICE_RANGES = {
    "600519": (1500, 1800), "300750": (180, 260), "002594": (230, 310),
    "000858": (130, 175), "601318": (42, 58), "300059": (14, 22),
    "002415": (28, 42), "600036": (32, 42), "000333": (52, 68),
    "688981": (65, 95), "300015": (12, 18), "601012": (22, 35),
    "002475": (28, 40), "600809": (180, 260), "300124": (55, 78),
    "002230": (38, 58), "601899": (12, 18), "300308": (80, 140),
    "000651": (35, 48), "600276": (35, 52),
}


def gen_price(code, base=None):
    lo, hi = PRICE_RANGES.get(code, (10, 50))
    if base:
        # 卖出价格在买入价格基础上随机波动 -10% ~ +20%
        p = base * random.uniform(0.90, 1.20)
        return round(max(lo * 0.8, min(hi * 1.2, p)), 2)
    return round(random.uniform(lo, hi), 2)


with app.app_context():
    # 清除旧的 test 用户
    old_user = User.query.filter_by(username="test").first()
    if old_user:
        for g in TradeGroup.query.filter_by(user_id=old_user.id).all():
            TradeRecord.query.filter_by(group_id=g.id).delete()
            db.session.delete(g)
        db.session.delete(old_user)
        db.session.commit()

    # 创建测试用户
    user = User(username="test", password_hash=generate_password_hash("test1234"))
    db.session.add(user)
    db.session.flush()
    uid = user.id

    record_count = 0
    start_date = date(2026, 1, 2)  # 从年初开始

    for code, name, sector in STOCKS:
        group = TradeGroup(user_id=uid, stock_code=code, stock_name=name, sector=sector)
        db.session.add(group)
        db.session.flush()

        # 每只股票生成 4-7 条记录（买入卖出交替）
        n_records = random.randint(4, 7)
        current_date = start_date + timedelta(days=random.randint(0, 20))
        last_buy_price = None

        for i in range(n_records):
            if record_count >= 100:
                break

            # 交替买入卖出，第一条必为买入
            if i == 0:
                action = "buy"
            elif i % 2 == 1:
                action = "sell"
            else:
                action = "buy"

            price = gen_price(code, last_buy_price if action == "sell" else None)
            if action == "buy":
                last_buy_price = price

            # 计算盈利（卖出时有盈利数据）
            profit = None
            if action == "sell" and last_buy_price:
                profit = round((price - last_buy_price) / last_buy_price * 100, 2)

            position = random.choice([10, 15, 20, 25, 30, 40, 50, 60, 70, 80])
            rating = random.randint(3, 10)
            summary = random.choice(SUMMARIES_BUY if action == "buy" else SUMMARIES_SELL)

            record = TradeRecord(
                group_id=group.id,
                trade_date=current_date,
                action=action,
                price=price,
                position_pct=position,
                profit_pct=profit,
                rating=rating,
                summary=summary,
            )
            db.session.add(record)
            record_count += 1

            # 下一条记录日期往后推 2-15 天
            current_date += timedelta(days=random.randint(2, 15))

        if record_count >= 100:
            break

    db.session.commit()
    print(f"✅ 测试数据生成完成！用户: test / test1234")
    print(f"   股票数: {TradeGroup.query.filter_by(user_id=uid).count()}")
    print(f"   记录数: {record_count}")
