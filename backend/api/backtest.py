"""回测相关 API 端点。

提供策略列表查询和回测执行接口。
满足需求: 11.3（运行回测 API）、11.4（策略列表 API）、11.5（参数校验与错误处理）
"""

from fastapi import APIRouter, Request, HTTPException
from typing import List

from backend.core.exceptions import DataFetchError, NoDataError
from backend.models.schemas import StrategyInfo, BacktestRequest, BacktestResult

router = APIRouter(prefix="/api", tags=["backtest"])


@router.get("/strategies", response_model=List[StrategyInfo])
async def list_strategies(request: Request) -> List[StrategyInfo]:
    """获取所有可用策略列表。"""
    registry = request.app.state.strategy_registry
    return registry.list_all()


@router.post("/backtest/run", response_model=BacktestResult)
async def run_backtest(request: Request, req: BacktestRequest) -> BacktestResult:
    """运行回测。

    1. 验证策略存在
    2. 校验策略参数
    3. 获取历史数据
    4. 生成交易信号
    5. 执行回测引擎
    """
    registry = request.app.state.strategy_registry
    data_manager = request.app.state.data_manager
    backtest_engine = request.app.state.backtest_engine

    # 1. 验证策略存在
    try:
        strategy = registry.get(req.strategy_name)
    except KeyError:
        raise HTTPException(status_code=422, detail=f"策略 '{req.strategy_name}' 不存在")

    # 2. 校验策略参数
    try:
        strategy.validate_params(req.strategy_params)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    # 3. 获取历史数据
    try:
        data = await data_manager.get_daily_data_range(
            req.stock_code, req.start_date, req.end_date
        )
    except DataFetchError as e:
        raise HTTPException(status_code=502, detail=str(e))

    if not data:
        raise HTTPException(status_code=404, detail="本地无该股票数据，请先在首页获取数据")

    # 4. 生成交易信号
    signals = strategy.generate_signals(data, req.strategy_params)

    # 5. 执行回测
    try:
        result = backtest_engine.run(
            data=data,
            signals=signals,
            initial_capital=req.initial_capital,
            commission_rate=req.commission_rate,
        )
    except NoDataError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return result
