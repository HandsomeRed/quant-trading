"""
DataManager 单元测试。
使用 mock 适配器和真实 SQLite 数据库验证数据管理器的核心逻辑。
"""

import pytest
import pytest_asyncio
from datetime import datetime, timedelta
from unittest.mock import AsyncMock

from backend.adapters.base import DataAdapter
from backend.config import MAX_SEARCH_RESULTS
from backend.core.data_manager import DataManager
from backend.db.database import Database
from backend.models.schemas import DailyOHLCV, StockInfo


@pytest_asyncio.fixture
async def db(tmp_path):
    """创建临时数据库"""
    db = Database(db_path=str(tmp_path / "test.db"))
    await db.init_db()
    return db


@pytest.fixture
def mock_adapter():
    """创建 mock 适配器"""
    adapter = AsyncMock(spec=DataAdapter)
    return adapter


@pytest_asyncio.fixture
async def manager(mock_adapter, db):
    return DataManager(adapter=mock_adapter, db=db)


# --- search_stocks 测试 ---


@pytest.mark.asyncio
async def test_search_stocks_returns_results(manager, mock_adapter):
    """搜索有匹配结果时返回股票列表"""
    mock_adapter.search_stocks.return_value = [
        StockInfo(code="600519", name="贵州茅台"),
        StockInfo(code="000858", name="五粮液"),
    ]
    result = await manager.search_stocks("酒")
    assert len(result.stocks) == 2
    assert result.message is None


@pytest.mark.asyncio
async def test_search_stocks_no_results(manager, mock_adapter):
    """搜索无匹配结果时返回空列表和提示信息"""
    mock_adapter.search_stocks.return_value = []
    result = await manager.search_stocks("不存在的股票")
    assert result.stocks == []
    assert result.message == "未找到匹配股票"


@pytest.mark.asyncio
async def test_search_stocks_limits_to_max(manager, mock_adapter):
    """搜索结果超过上限时截断为 MAX_SEARCH_RESULTS 条"""
    stocks = [StockInfo(code=f"{i:06d}", name=f"股票{i}") for i in range(100)]
    mock_adapter.search_stocks.return_value = stocks
    result = await manager.search_stocks("股票")
    assert len(result.stocks) == MAX_SEARCH_RESULTS


# --- get_daily_data 测试 ---


@pytest.mark.asyncio
async def test_get_daily_data_full_fetch(manager, mock_adapter, db):
    """本地无数据时从适配器获取全量数据并存储"""
    records = [
        DailyOHLCV(date="2024-01-02", open=10.0, close=11.0, high=12.0, low=9.0, volume=1000.0),
        DailyOHLCV(date="2024-01-03", open=11.0, close=12.0, high=13.0, low=10.0, volume=2000.0),
    ]
    mock_adapter.get_daily_ohlcv.return_value = records

    result = await manager.get_daily_data("600519")

    mock_adapter.get_daily_ohlcv.assert_called_once()
    args, kwargs = mock_adapter.get_daily_ohlcv.call_args
    start = kwargs.get("start_date") or (args[1] if len(args) > 1 else None)
    assert start == "19900101"
    assert len(result) == 2


@pytest.mark.asyncio
async def test_get_daily_data_incremental_update(manager, mock_adapter, db):
    """本地有数据时仅获取增量数据"""
    # 先插入一些初始数据
    initial = [
        DailyOHLCV(date="2024-01-02", open=10.0, close=11.0, high=12.0, low=9.0, volume=1000.0),
    ]
    await db.insert_daily_ohlcv("600519", initial)

    # 增量数据
    incremental = [
        DailyOHLCV(date="2024-01-03", open=11.0, close=12.0, high=13.0, low=10.0, volume=2000.0),
    ]
    mock_adapter.get_daily_ohlcv.return_value = incremental

    result = await manager.get_daily_data("600519")

    # 验证增量请求的 start_date 是最后日期的下一天
    call_args = mock_adapter.get_daily_ohlcv.call_args
    # 适配器调用: get_daily_ohlcv(stock_code, start_date=..., end_date=...)
    args, kwargs = call_args
    start = kwargs.get("start_date") or (args[1] if len(args) > 1 else None)
    assert start == "20240103"
    assert len(result) == 2


@pytest.mark.asyncio
async def test_get_daily_data_no_new_data(manager, mock_adapter, db):
    """增量更新时适配器返回空数据"""
    initial = [
        DailyOHLCV(date="2024-01-02", open=10.0, close=11.0, high=12.0, low=9.0, volume=1000.0),
    ]
    await db.insert_daily_ohlcv("600519", initial)

    mock_adapter.get_daily_ohlcv.return_value = []

    result = await manager.get_daily_data("600519")
    assert len(result) == 1


# --- get_daily_data_range 测试 ---


@pytest.mark.asyncio
async def test_get_daily_data_range(manager, mock_adapter, db):
    """按日期范围查询本地数据"""
    records = [
        DailyOHLCV(date="2024-01-02", open=10.0, close=11.0, high=12.0, low=9.0, volume=1000.0),
        DailyOHLCV(date="2024-01-03", open=11.0, close=12.0, high=13.0, low=10.0, volume=2000.0),
        DailyOHLCV(date="2024-01-04", open=12.0, close=13.0, high=14.0, low=11.0, volume=3000.0),
    ]
    await db.insert_daily_ohlcv("600519", records)

    result = await manager.get_daily_data_range("600519", "2024-01-02", "2024-01-03")
    assert len(result) == 2
    assert result[0].date == "2024-01-02"
    assert result[1].date == "2024-01-03"
