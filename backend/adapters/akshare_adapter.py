"""
AKShare 数据源适配器实现。
通过 AKShare 库获取 A 股股票列表和日K线数据，转换为系统内部数据模型。
满足需求: 3.2（基于 AKShare 的 Data_Adapter 默认实现）、2.1（获取 Daily_OHLCV 数据）、2.4（数据获取失败处理）
"""

import asyncio
from typing import List

from backend.adapters.base import DataAdapter
from backend.core.exceptions import DataFetchError
from backend.models.schemas import StockInfo, DailyOHLCV


def _get_ak():
    """延迟导入 akshare，避免未安装时影响模块加载"""
    import akshare as ak
    return ak


class AKShareAdapter(DataAdapter):
    """基于 AKShare 的数据源适配器"""

    async def search_stocks(self, keyword: str) -> List[StockInfo]:
        """搜索 A 股股票，按关键字匹配代码或名称。

        调用 akshare.stock_info_a_code_name() 获取全量 A 股列表，
        然后按 keyword 过滤代码或名称中包含关键字的股票。
        """
        try:
            ak = _get_ak()
            loop = asyncio.get_event_loop()
            df = await loop.run_in_executor(None, ak.stock_info_a_code_name)
        except DataFetchError:
            raise
        except Exception as e:
            raise DataFetchError(f"获取 A 股股票列表失败: {e}") from e

        try:
            results: List[StockInfo] = []
            for _, row in df.iterrows():
                code = str(row["code"])
                name = str(row["name"])
                if keyword in code or keyword in name:
                    results.append(StockInfo(code=code, name=name))
            return results
        except Exception as e:
            raise DataFetchError(f"解析股票列表数据失败: {e}") from e

    async def get_daily_ohlcv(
        self, stock_code: str, start_date: str, end_date: str
    ) -> List[DailyOHLCV]:
        """获取指定股票的日K线数据。

        调用 akshare.stock_zh_a_hist() 获取日K线，
        将 DataFrame 转换为 DailyOHLCV 模型列表。
        """
        try:
            ak = _get_ak()
            loop = asyncio.get_event_loop()
            df = await loop.run_in_executor(
                None,
                lambda: ak.stock_zh_a_hist(
                    symbol=stock_code,
                    period="daily",
                    start_date=start_date.replace("-", ""),
                    end_date=end_date.replace("-", ""),
                    adjust="qfq",
                ),
            )
        except DataFetchError:
            raise
        except Exception as e:
            raise DataFetchError(
                f"获取股票 {stock_code} 日K线数据失败: {e}"
            ) from e

        try:
            results: List[DailyOHLCV] = []
            for _, row in df.iterrows():
                results.append(
                    DailyOHLCV(
                        date=str(row["日期"])[:10],
                        open=float(row["开盘"]),
                        close=float(row["收盘"]),
                        high=float(row["最高"]),
                        low=float(row["最低"]),
                        volume=float(row["成交量"]),
                    )
                )
            return results
        except Exception as e:
            raise DataFetchError(
                f"解析股票 {stock_code} K线数据失败: {e}"
            ) from e
