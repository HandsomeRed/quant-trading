"""FastAPI 应用入口。

初始化应用、配置 CORS、注册路由、初始化核心组件实例。
满足需求: 11.6（FastAPI 应用配置）
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend import config
from backend.adapters.akshare_adapter import AKShareAdapter
from backend.api.backtest import router as backtest_router
from backend.api.stocks import router as stocks_router
from backend.core.backtest_engine import BacktestEngine
from backend.core.data_manager import DataManager
from backend.core.strategy_registry import create_default_registry
from backend.db.database import Database


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理：启动时初始化数据库。"""
    db = Database(config.DATABASE_PATH)
    await db.init_db()

    adapter = AKShareAdapter()
    data_manager = DataManager(adapter=adapter, db=db)
    strategy_registry = create_default_registry()
    backtest_engine = BacktestEngine()

    app.state.db = db
    app.state.data_manager = data_manager
    app.state.strategy_registry = strategy_registry
    app.state.backtest_engine = backtest_engine

    yield


app = FastAPI(
    title="A股量化交易系统",
    description="面向股票新手的A股量化交易学习与回测平台",
    version="1.0.0",
    lifespan=lifespan,
)

# 配置 CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册 API 路由
app.include_router(stocks_router)
app.include_router(backtest_router)
