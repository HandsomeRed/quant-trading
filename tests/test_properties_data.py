"""
数据层属性测试。
使用 Hypothesis 对 Database 的 OHLCV 数据存储与读取进行基于属性的测试。
"""

import asyncio
import os

import pytest
from hypothesis import given, settings, assume
from hypothesis import strategies as st

from backend.db.database import Database
from backend.models.schemas import DailyOHLCV, StockInfo


# --- Hypothesis 策略 ---

# 生成合法的 YYYY-MM-DD 日期字符串
date_strategy = st.dates(
    min_value=st.just(2000).flatmap(lambda _: st.just(None)).example() if False else None,
).map(lambda d: d.isoformat())

# 生成有限浮点数（避免 NaN/Inf）
finite_float = st.floats(min_value=0.01, max_value=1e6, allow_nan=False, allow_infinity=False)

# 生成非负有限浮点数用于成交量
volume_float = st.floats(min_value=0.0, max_value=1e10, allow_nan=False, allow_infinity=False)


def daily_ohlcv_strategy():
    """生成具有唯一日期的 DailyOHLCV 记录列表。"""
    return st.lists(
        st.dates(
            min_value=__import__("datetime").date(2000, 1, 1),
            max_value=__import__("datetime").date(2030, 12, 31),
        ),
        min_size=1,
        max_size=30,
        unique=True,
    ).flatmap(
        lambda dates: st.tuples(
            *[
                st.tuples(
                    st.just(d.isoformat()),
                    finite_float,  # open
                    finite_float,  # close
                    finite_float,  # high
                    finite_float,  # low
                    volume_float,  # volume
                )
                for d in sorted(dates)
            ]
        ).map(
            lambda tuples: [
                DailyOHLCV(
                    date=t[0],
                    open=t[1],
                    close=t[2],
                    high=t[3],
                    low=t[4],
                    volume=t[5],
                )
                for t in tuples
            ]
        )
    )


# Feature: quant-trading, Property 3: OHLCV 数据存储往返一致性
# **Validates: Requirements 2.2, 2.5**
@settings(max_examples=100, deadline=None)
@given(records=daily_ohlcv_strategy())
def test_ohlcv_roundtrip_consistency(records, tmp_path_factory):
    """Property 3: OHLCV 数据存储往返一致性 — 数据存储后再读取应与原始数据等价。

    对于任意合法的 DailyOHLCV 数据列表，将其存储到 SQLite 数据库后再读取出来，
    应得到与原始数据等价的记录（包含日期、开盘价、收盘价、最高价、最低价、成交量全部六个字段）。
    """
    # 为每次测试运行使用唯一的临时数据库文件
    tmp_dir = tmp_path_factory.mktemp("db")
    db_path = str(tmp_dir / "test_roundtrip.db")

    stock_code = "600519"

    async def _run():
        db = Database(db_path=db_path)
        await db.init_db()
        # 先插入股票信息（外键约束）
        await db.insert_stock(StockInfo(code=stock_code, name="测试股票"))
        # 存储 OHLCV 数据
        await db.insert_daily_ohlcv(stock_code, records)
        # 读取 OHLCV 数据
        result = await db.get_daily_ohlcv(stock_code)
        return result

    result = asyncio.run(_run())

    # 验证记录数量一致
    assert len(result) == len(records), (
        f"存储 {len(records)} 条记录，但读取到 {len(result)} 条"
    )

    # 按日期排序后逐条比较全部 6 个字段
    sorted_original = sorted(records, key=lambda r: r.date)
    for orig, loaded in zip(sorted_original, result):
        assert orig.date == loaded.date, (
            f"日期不匹配: 原始={orig.date}, 读取={loaded.date}"
        )
        assert orig.open == pytest.approx(loaded.open), (
            f"开盘价不匹配 (date={orig.date}): 原始={orig.open}, 读取={loaded.open}"
        )
        assert orig.close == pytest.approx(loaded.close), (
            f"收盘价不匹配 (date={orig.date}): 原始={orig.close}, 读取={loaded.close}"
        )
        assert orig.high == pytest.approx(loaded.high), (
            f"最高价不匹配 (date={orig.date}): 原始={orig.high}, 读取={loaded.high}"
        )
        assert orig.low == pytest.approx(loaded.low), (
            f"最低价不匹配 (date={orig.date}): 原始={orig.low}, 读取={loaded.low}"
        )
        assert orig.volume == pytest.approx(loaded.volume), (
            f"成交量不匹配 (date={orig.date}): 原始={orig.volume}, 读取={loaded.volume}"
        )


# --- Property 4 所需的额外导入和辅助 ---

from datetime import date, timedelta
from typing import List

from backend.adapters.base import DataAdapter
from backend.core.data_manager import DataManager


def _split_ohlcv_strategy():
    """生成初始 OHLCV 记录和增量 OHLCV 记录（日期严格递增，增量日期在初始之后）。

    返回 (initial_records, incremental_records) 元组。
    """
    return st.lists(
        st.dates(
            min_value=date(2000, 1, 1),
            max_value=date(2025, 12, 31),
        ),
        min_size=2,
        max_size=30,
        unique=True,
    ).flatmap(
        lambda dates: st.integers(min_value=1, max_value=len(dates) - 1).flatmap(
            lambda split: _build_split_records(sorted(dates), split)
        )
    )


def _build_split_records(sorted_dates: List[date], split: int):
    """为给定的排序日期列表和分割点生成两组 OHLCV 记录。"""
    initial_dates = sorted_dates[:split]
    incremental_dates = sorted_dates[split:]

    def _records_for_dates(ds):
        return st.tuples(
            *[
                st.tuples(
                    st.just(d.isoformat()),
                    finite_float,
                    finite_float,
                    finite_float,
                    finite_float,
                    volume_float,
                )
                for d in ds
            ]
        ).map(
            lambda tuples: [
                DailyOHLCV(
                    date=t[0], open=t[1], close=t[2],
                    high=t[3], low=t[4], volume=t[5],
                )
                for t in tuples
            ]
        )

    return st.tuples(
        _records_for_dates(initial_dates),
        _records_for_dates(incremental_dates),
    )


# Feature: quant-trading, Property 4: 增量数据更新
# **Validates: Requirements 2.3**
@settings(max_examples=100, deadline=None)
@given(data=_split_ohlcv_strategy())
def test_incremental_data_update(data, tmp_path_factory):
    """Property 4: 增量数据更新 — 更新时仅请求最后存储日期之后的数据，最早日期不变。

    对于任意已存在本地数据的股票，当触发 DataManager.get_daily_data 时，
    适配器应仅被请求 last_stored_date + 1 天之后的数据，
    且更新后本地数据的最早日期不变。
    """
    initial_records, incremental_records = data

    tmp_dir = tmp_path_factory.mktemp("db")
    db_path = str(tmp_dir / "test_incremental.db")
    stock_code = "600519"

    # 记录适配器被调用时的 start_date
    adapter_calls: List[str] = []

    class RecordingAdapter(DataAdapter):
        """记录 get_daily_ohlcv 调用参数的 mock 适配器。"""

        async def search_stocks(self, keyword: str) -> List[StockInfo]:
            return []

        async def get_daily_ohlcv(
            self, stock_code: str, start_date: str, end_date: str
        ) -> List[DailyOHLCV]:
            adapter_calls.append(start_date)
            return incremental_records

    async def _run():
        db = Database(db_path=db_path)
        await db.init_db()
        await db.insert_stock(StockInfo(code=stock_code, name="测试股票"))

        # 1. 先存储初始数据
        await db.insert_daily_ohlcv(stock_code, initial_records)

        # 记录初始最早日期
        initial_all = await db.get_daily_ohlcv(stock_code)
        earliest_before = initial_all[0].date  # 按日期升序

        # 记录最后存储日期
        last_date = await db.get_last_date(stock_code)

        # 2. 使用 DataManager 触发增量更新
        adapter = RecordingAdapter()
        dm = DataManager(adapter=adapter, db=db)
        await dm.get_daily_data(stock_code)

        # 更新后再次查询
        updated_all = await db.get_daily_ohlcv(stock_code)
        earliest_after = updated_all[0].date

        return last_date, earliest_before, earliest_after

    last_date, earliest_before, earliest_after = asyncio.run(_run())

    # 验证 1: 适配器被调用，且 start_date == last_stored_date + 1 天
    assert len(adapter_calls) == 1, (
        f"适配器应被调用恰好 1 次，实际调用 {len(adapter_calls)} 次"
    )
    expected_start = (
        __import__("datetime").datetime.strptime(last_date, "%Y-%m-%d")
        + timedelta(days=1)
    ).strftime("%Y%m%d")
    assert adapter_calls[0] == expected_start, (
        f"适配器 start_date 应为 {expected_start}，实际为 {adapter_calls[0]}"
    )

    # 验证 2: 最早日期在更新后不变
    assert earliest_before == earliest_after, (
        f"最早日期应不变: 更新前={earliest_before}, 更新后={earliest_after}"
    )
