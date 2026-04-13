"""
股票信息查询服务
- 优先使用 akshare 获取实时数据
- 网络不可用时使用内置常用 A 股数据
"""
import threading
import time

import pandas as pd

# ─── 内置常用 A 股（约 300+ 热门股票） ──────────────────────

_BUILTIN_STOCKS = [
    # 沪市主板
    ("600519", "贵州茅台", "白酒"), ("601318", "中国平安", "保险"),
    ("600036", "招商银行", "银行"), ("600276", "恒瑞医药", "医药"),
    ("601166", "兴业银行", "银行"), ("600887", "伊利股份", "乳品"),
    ("600900", "长江电力", "电力"), ("601888", "中国中免", "旅游"),
    ("600809", "山西汾酒", "白酒"), ("603259", "药明康德", "医药"),
    ("600030", "中信证券", "券商"), ("601398", "工商银行", "银行"),
    ("601857", "中国石油", "石油"), ("600000", "浦发银行", "银行"),
    ("601288", "农业银行", "银行"), ("600016", "民生银行", "银行"),
    ("600028", "中国石化", "石油"), ("601668", "中国建筑", "建筑"),
    ("601390", "中国中铁", "基建"), ("601186", "中国铁建", "基建"),
    ("600050", "中国联通", "通信"), ("601328", "交通银行", "银行"),
    ("600104", "上汽集团", "汽车"), ("601012", "隆基绿能", "光伏"),
    ("600309", "万华化学", "化工"), ("600585", "海螺水泥", "建材"),
    ("603288", "海天味业", "调味品"), ("600690", "海尔智家", "家电"),
    ("601111", "中国国航", "航空"), ("600018", "上港集团", "港口"),
    ("600196", "复星医药", "医药"), ("600436", "片仔癀", "中药"),
    ("600406", "国电南瑞", "电力设备"), ("601919", "中远海控", "航运"),
    ("600031", "三一重工", "工程机械"), ("601633", "长城汽车", "汽车"),
    ("600089", "特变电工", "电力设备"), ("600600", "青岛啤酒", "啤酒"),
    ("601225", "陕西煤业", "煤炭"), ("600150", "中国船舶", "船舶"),
    ("601899", "紫金矿业", "矿业"), ("600745", "闻泰科技", "半导体"),
    ("688981", "中芯国际", "半导体"), ("688012", "中微公司", "半导体"),
    ("688036", "传音控股", "消费电子"), ("688111", "金山办公", "软件"),
    ("688599", "天合光能", "光伏"), ("688561", "奇安信", "网络安全"),
    # 深市主板
    ("000001", "平安银行", "银行"), ("000002", "万科A", "房地产"),
    ("000333", "美的集团", "家电"), ("000651", "格力电器", "家电"),
    ("000858", "五粮液", "白酒"), ("000568", "泸州老窖", "白酒"),
    ("000725", "京东方A", "面板"), ("000661", "长春高新", "生物医药"),
    ("000063", "中兴通讯", "通信设备"), ("002594", "比亚迪", "新能源汽车"),
    ("002475", "立讯精密", "消费电子"), ("002415", "海康威视", "安防"),
    ("002714", "牧原股份", "养殖"), ("002304", "洋河股份", "白酒"),
    ("002027", "分众传媒", "广告"), ("002601", "龙蟒佰利", "化工"),
    ("002352", "顺丰控股", "快递"), ("002230", "科大讯飞", "人工智能"),
    ("002049", "紫光国微", "芯片"), ("002466", "天齐锂业", "锂电"),
    ("002460", "赣锋锂业", "锂电"), ("002371", "北方华创", "半导体设备"),
    ("002241", "歌尔股份", "消费电子"), ("002120", "韵达股份", "快递"),
    ("000100", "TCL科技", "面板"), ("000069", "华侨城A", "旅游地产"),
    ("000876", "新希望", "饲料"), ("000538", "云南白药", "中药"),
    # 创业板
    ("300750", "宁德时代", "锂电池"), ("300059", "东方财富", "互联网金融"),
    ("300015", "爱尔眼科", "医疗服务"), ("300274", "阳光电源", "光伏"),
    ("300122", "智飞生物", "疫苗"), ("300760", "迈瑞医疗", "医疗器械"),
    ("300124", "汇川技术", "工业自动化"), ("300033", "同花顺", "金融IT"),
    ("300413", "芒果超媒", "传媒"), ("300142", "沃森生物", "疫苗"),
    ("300498", "温氏股份", "养殖"), ("300782", "卓胜微", "射频芯片"),
    ("300014", "亿纬锂能", "锂电池"), ("300316", "晶盛机电", "光伏设备"),
    ("300529", "健帆生物", "医疗器械"), ("300394", "天孚通信", "光通信"),
    ("300896", "爱美客", "医美"), ("300661", "圣邦股份", "模拟芯片"),
    ("300763", "锦浪科技", "光伏逆变器"), ("300308", "中际旭创", "光模块"),
]

_stock_map_lock = threading.Lock()
_stock_list_cache = None
_stock_list_ts = 0
_CACHE_TTL = 3600 * 4


def _load_stock_list():
    global _stock_list_cache, _stock_list_ts
    now = time.time()
    if _stock_list_cache is not None and now - _stock_list_ts < _CACHE_TTL:
        return _stock_list_cache
    with _stock_map_lock:
        if _stock_list_cache is not None and now - _stock_list_ts < _CACHE_TTL:
            return _stock_list_cache
        # 尝试 akshare
        try:
            import akshare as ak
            df = ak.stock_info_a_code_name()
            df.columns = ["code", "name"]
            _stock_list_cache = df
            _stock_list_ts = time.time()
            return _stock_list_cache
        except Exception:
            pass
        # fallback: 内置列表
        _stock_list_cache = pd.DataFrame(
            [(c, n) for c, n, _ in _BUILTIN_STOCKS],
            columns=["code", "name"]
        )
        _stock_list_ts = time.time()
    return _stock_list_cache


# 板块映射（内置）
_SECTOR_MAP = {code: sector for code, _, sector in _BUILTIN_STOCKS}


def search_by_code(code_prefix: str, limit: int = 10) -> list[dict]:
    df = _load_stock_list()
    matched = df[df["code"].str.startswith(code_prefix)].head(limit)
    return matched.to_dict("records")


def search_by_name(name_keyword: str, limit: int = 10) -> list[dict]:
    df = _load_stock_list()
    matched = df[df["name"].str.contains(name_keyword, na=False)].head(limit)
    return matched.to_dict("records")


def get_stock_info(code: str) -> dict | None:
    df = _load_stock_list()
    row = df[df["code"] == code]
    if row.empty:
        return None
    return row.iloc[0].to_dict()


def get_stock_info_by_name(name: str) -> dict | None:
    df = _load_stock_list()
    row = df[df["name"] == name]
    if row.empty:
        return None
    return row.iloc[0].to_dict()


def get_realtime_price(code: str) -> dict | None:
    """获取实时行情（优先 akshare，失败返回 None）"""
    try:
        import akshare as ak
        df = ak.stock_zh_a_spot_em()
        row = df[df["代码"] == code]
        if row.empty:
            return None
        r = row.iloc[0]
        return {
            "code": code,
            "name": str(r.get("名称", "")),
            "open": float(r.get("今开", 0) or 0),
            "price": float(r.get("最新价", 0) or 0),
            "high": float(r.get("最高", 0) or 0),
            "low": float(r.get("最低", 0) or 0),
        }
    except Exception:
        return None


def get_stock_sector(code: str) -> str:
    """获取板块（优先内置映射，再尝试 akshare）"""
    if code in _SECTOR_MAP:
        return _SECTOR_MAP[code]
    try:
        import akshare as ak
        df = ak.stock_individual_info_em(symbol=code)
        for _, row in df.iterrows():
            item = str(row.iloc[0])
            if "行业" in item:
                return str(row.iloc[1])
    except Exception:
        pass
    return ""
