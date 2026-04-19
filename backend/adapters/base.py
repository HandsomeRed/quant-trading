"""
Data_Adapter 抽象基类。
定义统一的数据获取接口，通过配置文件切换具体实现，Data_Manager 仅依赖此抽象接口。
满足需求: 3.1（可插拔数据源架构 — 统一的 Data_Adapter 抽象接口）
"""

from abc import ABC, abstractmethod
from typing import List

from backend.models.schemas import StockInfo, DailyOHLCV


class DataAdapter(ABC):
    """数据源适配器抽象基类"""

    @abstractmethod
    async def search_stocks(self, keyword: str) -> List[StockInfo]:
        """搜索股票，返回匹配的股票信息列表"""
        ...

    @abstractmethod
    async def get_daily_ohlcv(self, stock_code: str, start_date: str, end_date: str) -> List[DailyOHLCV]:
        """获取指定股票的日K线数据"""
        ...
