"""
配置文件：定义系统全局配置项，包括数据源选择、数据库路径等。
通过修改此文件中的配置即可切换数据源，无需修改业务代码。
满足需求 3.3（可插拔数据源配置切换）和 11.6（FastAPI 应用配置）。
"""

# 数据源适配器选择，可选值: "akshare"
# 后续扩展时可添加 "tushare"、"qmt" 等
DATA_SOURCE = "akshare"

# SQLite 数据库文件路径
DATABASE_PATH = "quant_trading.db"

# API 服务配置
API_HOST = "0.0.0.0"
API_PORT = 8000

# CORS 允许的前端源地址
CORS_ORIGINS = [
    "http://localhost:5173",
    "http://localhost:3000",
]

# 回测默认参数
DEFAULT_INITIAL_CAPITAL = 100000.0
DEFAULT_COMMISSION_RATE = 0.0005  # 万分之五

# 搜索结果最大返回条数
MAX_SEARCH_RESULTS = 50
