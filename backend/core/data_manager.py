"""
Data_Manager 数据管理器。
负责协调数据源适配器和本地数据库，处理增量更新逻辑和搜索结果限制。
满足需求: 1.1, 1.2, 1.3, 1.4（股票搜索）、2.1, 2.2, 2.3, 2.4（历史数据获取与增量更新）
"""

from datetime import datetime, timedelta
from typing import List

from backend.adapters.base import DataAdapter
from backend.config import MAX_SEARCH_RESULTS
from backend.core.exceptions import DataFetchError
from backend.db.database import Database
from backend.models.schemas import DailyOHLCV, SearchResult, StockInfo


class DataManager:
    """数据管理器，协调数据源适配器与本地数据库。"""

    def __init__(self, adapter: DataAdapter, db: Database):
        self.adapter = adapter
        self.db = db

    async def search_stocks(self, keyword: str) -> SearchResult:
        """搜索股票，最多返回 MAX_SEARCH_RESULTS (50) 条结果。

        调用适配器搜索，截断超出上限的结果。
        无匹配时返回空列表和提示信息。
        """
        results: List[StockInfo] = await self.adapter.search_stocks(keyword)
        results = results[:MAX_SEARCH_RESULTS]

        if not results:
            return SearchResult(stocks=[], message="未找到匹配股票")

        return SearchResult(stocks=results)

    async def get_daily_data(self, stock_code: str) -> List[DailyOHLCV]:
        """获取日K线数据，支持增量更新。

        - 本地无数据：从适配器获取全量数据（自 1990-01-01 起）并存储
        - 本地有数据：仅获取最后存储日期之后的增量数据并追加
        返回本地数据库中该股票的全部日K线数据。
        """
        today = datetime.now().strftime("%Y%m%d")
        last_date = await self.db.get_last_date(stock_code)

        if last_date is None:
            # 本地无数据，获取全量
            records = await self.adapter.get_daily_ohlcv(
                stock_code, start_date="19900101", end_date=today
            )
            if records:
                await self.db.insert_daily_ohlcv(stock_code, records)
        else:
            # 增量更新：从最后日期的下一天开始获取
            next_day = (
                datetime.strptime(last_date, "%Y-%m-%d") + timedelta(days=1)
            ).strftime("%Y%m%d")
            if next_day <= today:
                records = await self.adapter.get_daily_ohlcv(
                    stock_code, start_date=next_day, end_date=today
                )
                if records:
                    await self.db.insert_daily_ohlcv(stock_code, records)

        return await self.db.get_daily_ohlcv(stock_code)

    async def get_daily_data_range(
        self, stock_code: str, start_date: str, end_date: str
    ) -> List[DailyOHLCV]:
        """按日期范围查询本地数据库中的日K线数据。"""
        return await self.db.get_daily_ohlcv(stock_code, start_date, end_date)
