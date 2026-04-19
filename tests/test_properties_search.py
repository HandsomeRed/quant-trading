"""
搜索相关属性测试。
使用 Hypothesis 对 DataManager 的搜索功能进行基于属性的测试。
"""

import asyncio
from typing import List

import pytest
from hypothesis import given, settings, assume
from hypothesis import strategies as st

from backend.adapters.base import DataAdapter
from backend.core.data_manager import DataManager
from backend.db.database import Database
from backend.models.schemas import DailyOHLCV, StockInfo


# --- Hypothesis 策略 ---

# 生成非空的搜索关键字（1-4 个字符的中文或数字字符串）
keyword_strategy = st.text(
    alphabet=st.sampled_from(
        list("0123456789") + list("茅台银行科技电子医药能源汽车食品")
    ),
    min_size=1,
    max_size=4,
)

# 生成股票代码（6 位数字字符串）
stock_code_strategy = st.text(
    alphabet="0123456789", min_size=6, max_size=6
)

# 生成股票名称（2-6 个中文字符）
stock_name_strategy = st.text(
    alphabet=st.sampled_from(
        list("茅台银行科技电子医药能源汽车食品贵州招商平安中国上海深圳")
    ),
    min_size=2,
    max_size=6,
)

# 生成股票列表
stock_list_strategy = st.lists(
    st.tuples(stock_code_strategy, stock_name_strategy),
    min_size=0,
    max_size=80,
    unique_by=lambda x: x[0],
)


class MockSearchAdapter(DataAdapter):
    """Mock 适配器：按关键字过滤股票列表，模拟真实适配器行为。"""

    def __init__(self, all_stocks: List[StockInfo]):
        self._all_stocks = all_stocks

    async def search_stocks(self, keyword: str) -> List[StockInfo]:
        """返回代码或名称中包含关键字的股票。"""
        return [
            s for s in self._all_stocks
            if keyword in s.code or keyword in s.name
        ]

    async def get_daily_ohlcv(
        self, stock_code: str, start_date: str, end_date: str
    ) -> List[DailyOHLCV]:
        return []


# Feature: quant-trading, Property 1: 搜索结果相关性
# **Validates: Requirements 1.1, 1.2**
@settings(max_examples=100)
@given(keyword=keyword_strategy, stock_data=stock_list_strategy)
def test_search_results_relevance(keyword, stock_data):
    """Property 1: 搜索结果相关性 — 返回的每只股票的代码或名称都包含搜索关键字。

    对于任意搜索关键字和股票数据集，DataManager 返回的所有股票信息中，
    每只股票的代码或名称都应包含该关键字。
    """
    all_stocks = [StockInfo(code=code, name=name) for code, name in stock_data]
    adapter = MockSearchAdapter(all_stocks)

    # 使用内存数据库（search_stocks 不依赖 db）
    db = Database(db_path=":memory:")

    manager = DataManager(adapter=adapter, db=db)

    result = asyncio.run(manager.search_stocks(keyword))

    # 验证属性：每只返回的股票的代码或名称都包含搜索关键字
    for stock in result.stocks:
        assert keyword in stock.code or keyword in stock.name, (
            f"股票 {stock.code} ({stock.name}) 不包含关键字 '{keyword}'"
        )


# 生成大规模股票列表（用于测试搜索结果上限）
large_stock_list_strategy = st.lists(
    st.tuples(stock_code_strategy, stock_name_strategy),
    min_size=0,
    max_size=200,
    unique_by=lambda x: x[0],
)


# Feature: quant-trading, Property 2: 搜索结果数量上限
# **Validates: Requirements 1.4**
@settings(max_examples=100)
@given(keyword=keyword_strategy, stock_data=large_stock_list_strategy)
def test_search_results_max_limit(keyword, stock_data):
    """Property 2: 搜索结果数量上限 — 返回的股票列表长度不超过 50 条。

    对于任意搜索关键字和大规模股票数据集（最多 200 只），
    DataManager 返回的搜索结果数量不应超过 MAX_SEARCH_RESULTS (50)。
    """
    all_stocks = [StockInfo(code=code, name=name) for code, name in stock_data]
    adapter = MockSearchAdapter(all_stocks)

    db = Database(db_path=":memory:")
    manager = DataManager(adapter=adapter, db=db)

    result = asyncio.run(manager.search_stocks(keyword))

    # 验证属性：搜索结果数量不超过 50 条
    assert len(result.stocks) <= 50, (
        f"搜索结果数量 {len(result.stocks)} 超过上限 50 条"
    )
