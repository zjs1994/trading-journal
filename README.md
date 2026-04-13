# 📈 Trading Journal — 股票交易日志

> 灵感来源于 Alexander Elder《以交易为生》  
> 帮助交易员记录每日操作、复盘总结、持续精进交易纪律。

## ✨ 功能特性

- **用户系统** — 注册 / 登录，JWT 无状态鉴权
- **智能表单** — 股票代码↔名称联想输入、自动获取行业板块和开盘价
- **完整记录** — 交易日期、买入/卖出、价格、仓位比例、盈利比例、操作评分、复盘总结
- **交易组管理** — 同一股票的所有买卖记录自动归入同一交易组，支持持续补充
- **多视图展示** — 按股票分组 / 按时间排序（升序/降序），支持翻页
- **个人中心** — 操作统计（交易次数、持股数量等）
- **数据导出** — 一键导出 Excel 格式
- **响应式设计** — 支持桌面和手机浏览器

## 🛠 技术栈

| 层级 | 技术 | 说明 |
|------|------|------|
| 后端 | Python Flask | 轻量 Web 框架 |
| ORM | SQLAlchemy | 数据库抽象层 |
| 认证 | JWT (Flask-JWT-Extended) | 无状态令牌认证 |
| 数据库 | MySQL 8.0 / SQLite | 生产用 MySQL，开发可用 SQLite |
| 前端 | Vue 3 + Element Plus (CDN) | 无构建工具，开箱即用 |
| 部署 | Docker Compose | 一键启动 |

## 📁 项目结构

```
trading-journal/
├── backend/
│   ├── app.py                # Flask 应用工厂
│   ├── config.py             # 配置（从 .env 读取）
│   ├── models.py             # 数据模型
│   ├── wsgi.py               # WSGI 入口
│   ├── stock_service.py      # 股票信息查询服务
│   ├── seed_test_data.py     # 测试数据生成脚本
│   ├── requirements.txt      # Python 依赖
│   └── routes/
│       ├── auth.py           # 注册 / 登录 API
│       ├── trades.py         # 交易记录 CRUD + 导出
│       └── stock.py          # 股票信息查询 API
├── frontend/
│   └── index.html            # Vue 3 单页应用
├── Dockerfile
├── docker-compose.yml
├── .env.example              # 环境变量模板
├── .gitignore
└── README.md
```

## 🚀 快速开始

### 方式一：Docker Compose 一键部署（推荐）

**前置条件**：安装 [Docker Desktop](https://www.docker.com/products/docker-desktop/)

```bash
# 1. 克隆项目
git clone https://github.com/your-username/trading-journal.git
cd trading-journal

# 2. 创建配置文件
cp .env.example .env

# 3. 【重要】修改 .env 中的密钥
#    - SECRET_KEY: 替换为随机字符串
#    - JWT_SECRET_KEY: 替换为另一个随机字符串
#    生成随机密钥: python3 -c "import secrets; print(secrets.token_hex(32))"

# 4. 一键启动
docker compose up --build -d

# 5. 访问
open http://localhost:5000
```

**管理命令**：

```bash
# 查看日志
docker compose logs -f web

# 停止服务
docker compose down

# 停止并清除数据
docker compose down -v

# 生成测试数据（可选）
docker compose exec web python seed_test_data.py
```

### 方式二：本地开发

**前置条件**：Python 3.10+

```bash
# 1. 克隆并进入项目
git clone https://github.com/your-username/trading-journal.git
cd trading-journal

# 2. 创建虚拟环境
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 3. 安装依赖
pip install -r backend/requirements.txt

# 4. 创建配置（本地开发可使用默认值，自动使用 SQLite）
cp .env.example .env
# 编辑 .env，将 MYSQL_HOST 留空即可使用 SQLite

# 5. 启动
cd backend
python wsgi.py

# 6. 访问 http://localhost:5000
```

## ⚙️ 配置说明

所有配置通过 `.env` 文件管理（从 `.env.example` 复制）：

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `SECRET_KEY` | `dev-secret...` | Flask 密钥，**生产环境必须修改** |
| `JWT_SECRET_KEY` | `jwt-secret...` | JWT 签名密钥，**生产环境必须修改** |
| `APP_PORT` | `5000` | 服务对外端口 |
| `APP_HOST` | `0.0.0.0` | 监听地址（`0.0.0.0`=允许远程，`127.0.0.1`=仅本地） |
| `APP_DEBUG` | `false` | 调试模式（生产环境务必关闭） |
| `MYSQL_HOST` | 空 | MySQL 地址（空=使用 SQLite） |
| `MYSQL_PORT` | `3306` | MySQL 端口 |
| `MYSQL_USER` | `trading` | MySQL 用户名 |
| `MYSQL_PASSWORD` | `trading123` | MySQL 密码 |
| `MYSQL_DB` | `trading_journal` | 数据库名 |
| `MYSQL_ROOT_PASSWORD` | `root123` | MySQL root 密码（仅 Docker） |
| `MYSQL_EXTERNAL_PORT` | `3307` | MySQL 对外端口（仅 Docker） |

## 📊 API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/auth/register` | 注册 |
| POST | `/api/auth/login` | 登录 |
| GET | `/api/auth/me` | 当前用户信息 |
| POST | `/api/trades/quick-create` | 一步创建交易组+记录 |
| GET | `/api/trades/all?view=stock\|time&page=1&page_size=20` | 交易记录（分页） |
| GET | `/api/trades/stats` | 交易统计 |
| GET | `/api/trades/export` | 导出 Excel |
| POST | `/api/trades/groups` | 创建交易组 |
| POST | `/api/trades/groups/:id/records` | 添加记录 |
| PUT | `/api/trades/records/:id` | 修改记录 |
| DELETE | `/api/trades/records/:id` | 删除记录 |
| DELETE | `/api/trades/groups/:id` | 删除交易组 |
| GET | `/api/stock/search?q=...&by=code\|name` | 股票联想搜索 |
| GET | `/api/stock/info?code=...\|name=...` | 精确查询 |
| GET | `/api/stock/price?code=...` | 实时行情 |
| GET | `/api/stock/sector?code=...` | 行业板块 |

## 🧪 测试数据

项目提供测试数据生成脚本，方便快速体验：

```bash
# Docker 环境
docker compose exec web python seed_test_data.py

# 本地环境
cd backend && python seed_test_data.py
```

生成内容：
- 测试账号：`test` / `test1234`
- 17 只股票，覆盖白酒、锂电池、新能源汽车、保险、银行、半导体等板块
- 100 条交易记录，买卖交替配对

## 📝 License

MIT
