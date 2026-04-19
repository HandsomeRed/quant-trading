"""股票相关 API 端点。

提供股票搜索和K线数据获取接口。
满足需求: 11.1（股票搜索 API）、11.2（K线数据 API）、11.5（参数校验与错误处理）
"""

from fastapi import APIRouter, Query, Request, HTTPException
from typing import List, Optional

from backend.core.exceptions import DataFetchError
from backend.models.schemas import SearchResult, DailyOHLCV

router = APIRouter(prefix="/api/stocks", tags=["stocks"])


@router.get("/search", response_model=SearchResult)
async def search_stocks(
    request: Request,
    keyword: str = Query(..., min_length=1, description="搜索关键字（股票代码或名称）"),
) -> SearchResult:
    """股票搜索，接受 keyword 参数，返回匹配的股票列表。"""
    data_manager = request.app.state.data_manager
    try:
        return await data_manager.search_stocks(keyword)
    except DataFetchError as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.get("/{code}/daily", response_model=List[DailyOHLCV])
async def get_daily_data(
    request: Request,
    code: str,
    start_date: Optional[str] = Query(None, description="起始日期 YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="结束日期 YYYY-MM-DD"),
) -> List[DailyOHLCV]:
    """获取指定股票的日K线数据。

    先调用 get_daily_data 确保本地数据存在（触发增量更新），
    再按日期范围查询返回。
    """
    data_manager = request.app.state.data_manager
    try:
        # 确保本地数据存在并触发增量更新
        await data_manager.get_daily_data(code)
    except DataFetchError as e:
        raise HTTPException(status_code=502, detail=str(e))

    # 按日期范围查询
    if start_date and end_date:
        return await data_manager.get_daily_data_range(code, start_date, end_date)
    elif start_date:
        return await data_manager.get_daily_data_range(code, start_date, "9999-12-31")
    elif end_date:
        return await data_manager.get_daily_data_range(code, "0000-01-01", end_date)
    else:
        return await data_manager.get_daily_data_range(code, "0000-01-01", "9999-12-31")
