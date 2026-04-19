"""
Database 类单元测试。
验证 stocks 和 daily_ohlcv 表的 CRUD 操作、UNIQUE 约束、增量查询等功能。
"""

import os
import pytest
import pytest_asyncio

from backend.db.database import Database
from backend.models.schemas import DailyOHLCV, StockInfo


@pytest_asyncio.fixture
async def db(tmp_path):
    """创建临时数据库实例并初始化表结构。"""
    db_path = str(tmp_path / "test.db")
    database = Database(db_path=db_path)
    await database.init_db()
    return database


@pytest.mark.asyncio
async def test_init_db_creates_tables(db):
    """init_db 应创建 stocks 和 daily_ohlcv 表。"""
    import aiosqlite

    async with aiosqlite.connect(db.db_path) as conn:
        async with conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ) as cursor:
            tables = {row[0] for row in await cursor.fetchall()}
    assert "stocks" in tables
    assert "daily_ohlcv" in tables


@pytest.mark.asyncio
async def test_insert_and_get_stocks(db):
    """插入股票后应能查询到。"""
    stock = StockInfo(code="600519", name="贵州茅台")
    await db.insert_stock(stock)
    stocks = await db.get_stocks()
    assert len(stocks) == 1
    assert stocks[0].code == "600519"
    assert stocks[0].name == "贵州茅台"


@pytest.mark.asyncio
async def test_insert_stock_upsert(db):
    """重复插入同一股票代码应更新名称。"""
    await db.insert_stock(StockInfo(code="600519", name="贵州茅台"))
    await db.insert_stock(StockInfo(code="600519", name="茅台更新"))
    stocks = await db.get_stocks()
    assert len(stocks) == 1
    assert stocks[0].name == "茅台更新"


@pytest.mark.asyncio
async def test_insert_and_get_daily_ohlcv(db):
    """插入日K线数据后应能按股票代码查询。"""
    await db.insert_stock(StockInfo(code="600519", name="贵州茅台"))
    records = [
        DailyOHLCV(date="2024-01-01", open=100.0, close=105.0, high=110.0, low=95.0, volume=10000.0),
        DailyOHLCV(date="2024-01-02", open=105.0, close=108.0, high=112.0, low=103.0, volume=12000.0),
    ]
    await db.insert_daily_ohlcv("600519", records)
    result = await db.get_daily_ohlcv("600519")
    assert len(result) == 2
    assert result[0].date == "2024-01-01"
    assert result[1].date == "2024-01-02"
    assert result[0].open == 100.0
    assert result[0].close == 105.0


@pytest.mark.asyncio
async def test_insert_daily_ohlcv_ignores_duplicates(db):
    """UNIQUE(stock_code, date) 约束应跳过重复记录。"""
    await db.insert_stock(StockInfo(code="600519", name="贵州茅台"))
    record = DailyOHLCV(date="2024-01-01", open=100.0, close=105.0, high=110.0, low=95.0, volume=10000.0)
    await db.insert_daily_ohlcv("600519", [record])
    # 再次插入相同日期的记录
    await db.insert_daily_ohlcv("600519", [record])
    result = await db.get_daily_ohlcv("600519")
    assert len(result) == 1


@pytest.mark.asyncio
async def test_get_daily_ohlcv_with_date_range(db):
    """按日期范围过滤应只返回范围内的记录。"""
    await db.insert_stock(StockInfo(code="600519", name="贵州茅台"))
    records = [
        DailyOHLCV(date="2024-01-01", open=100.0, close=105.0, high=110.0, low=95.0, volume=10000.0),
        DailyOHLCV(date="2024-01-02", open=105.0, close=108.0, high=112.0, low=103.0, volume=12000.0),
        DailyOHLCV(date="2024-01-03", open=108.0, close=107.0, high=109.0, low=106.0, volume=8000.0),
    ]
    await db.insert_daily_ohlcv("600519", records)
    result = await db.get_daily_ohlcv("600519", start_date="2024-01-02", end_date="2024-01-02")
    assert len(result) == 1
    assert result[0].date == "2024-01-02"


@pytest.mark.asyncio
async def test_get_last_date(db):
    """get_last_date 应返回最后存储的日期。"""
    await db.insert_stock(StockInfo(code="600519", name="贵州茅台"))
    records = [
        DailyOHLCV(date="2024-01-01", open=100.0, close=105.0, high=110.0, low=95.0, volume=10000.0),
        DailyOHLCV(date="2024-01-03", open=108.0, close=107.0, high=109.0, low=106.0, volume=8000.0),
    ]
    await db.insert_daily_ohlcv("600519", records)
    last_date = await db.get_last_date("600519")
    assert last_date == "2024-01-03"


@pytest.mark.asyncio
async def test_get_last_date_no_data(db):
    """无数据时 get_last_date 应返回 None。"""
    last_date = await db.get_last_date("999999")
    assert last_date is None


@pytest.mark.asyncio
async def test_insert_empty_records(db):
    """插入空列表不应报错。"""
    await db.insert_daily_ohlcv("600519", [])
    result = await db.get_daily_ohlcv("600519")
    assert len(result) == 0


@pytest.mark.asyncio
async def test_get_daily_ohlcv_sorted_by_date(db):
    """查询结果应按日期升序排列。"""
    await db.insert_stock(StockInfo(code="600519", name="贵州茅台"))
    records = [
        DailyOHLCV(date="2024-01-03", open=108.0, close=107.0, high=109.0, low=106.0, volume=8000.0),
        DailyOHLCV(date="2024-01-01", open=100.0, close=105.0, high=110.0, low=95.0, volume=10000.0),
    ]
    await db.insert_daily_ohlcv("600519", records)
    result = await db.get_daily_ohlcv("600519")
    assert result[0].date == "2024-01-01"
    assert result[1].date == "2024-01-03"
