"""AKShareAdapter 单元测试。

使用 mock 替代真实 AKShare 网络调用，验证适配器的搜索、K线获取和异常处理逻辑。
"""

import pytest
import pandas as pd
from unittest.mock import patch, MagicMock

from backend.adapters.akshare_adapter import AKShareAdapter
from backend.core.exceptions import DataFetchError
from backend.models.schemas import StockInfo, DailyOHLCV


@pytest.fixture
def adapter():
    return AKShareAdapter()


@pytest.fixture
def mock_stock_list_df():
    """模拟 stock_info_a_code_name 返回的 DataFrame"""
    return pd.DataFrame({
        "code": ["600519", "000858", "600036", "000001"],
        "name": ["贵州茅台", "五粮液", "招商银行", "平安银行"],
    })


@pytest.fixture
def mock_daily_df():
    """模拟 stock_zh_a_hist 返回的 DataFrame"""
    return pd.DataFrame({
        "日期": ["2024-01-02", "2024-01-03"],
        "开盘": [1700.0, 1710.0],
        "收盘": [1720.0, 1705.0],
        "最高": [1730.0, 1715.0],
        "最低": [1695.0, 1700.0],
        "成交量": [10000, 12000],
    })


def _make_mock_ak(stock_list_df=None, daily_df=None, search_error=None, daily_error=None):
    """创建模拟的 akshare 模块"""
    mock_ak = MagicMock()
    if search_error:
        mock_ak.stock_info_a_code_name.side_effect = search_error
    elif stock_list_df is not None:
        mock_ak.stock_info_a_code_name.return_value = stock_list_df
    if daily_error:
        mock_ak.stock_zh_a_hist.side_effect = daily_error
    elif daily_df is not None:
        mock_ak.stock_zh_a_hist.return_value = daily_df
    return mock_ak


# --- search_stocks 测试 ---


@pytest.mark.asyncio
async def test_search_by_code(adapter, mock_stock_list_df):
    """按股票代码搜索应返回匹配结果"""
    mock_ak = _make_mock_ak(stock_list_df=mock_stock_list_df)
    with patch("backend.adapters.akshare_adapter._get_ak", return_value=mock_ak):
        results = await adapter.search_stocks("600519")
    assert len(results) == 1
    assert results[0].code == "600519"
    assert results[0].name == "贵州茅台"


@pytest.mark.asyncio
async def test_search_by_name(adapter, mock_stock_list_df):
    """按股票名称关键字搜索应返回匹配结果"""
    mock_ak = _make_mock_ak(stock_list_df=mock_stock_list_df)
    with patch("backend.adapters.akshare_adapter._get_ak", return_value=mock_ak):
        results = await adapter.search_stocks("银行")
    assert len(results) == 2
    codes = {r.code for r in results}
    assert codes == {"600036", "000001"}


@pytest.mark.asyncio
async def test_search_no_results(adapter, mock_stock_list_df):
    """搜索无匹配时应返回空列表"""
    mock_ak = _make_mock_ak(stock_list_df=mock_stock_list_df)
    with patch("backend.adapters.akshare_adapter._get_ak", return_value=mock_ak):
        results = await adapter.search_stocks("不存在的股票")
    assert results == []


@pytest.mark.asyncio
async def test_search_stocks_api_error(adapter):
    """AKShare 调用失败时应抛出 DataFetchError"""
    mock_ak = _make_mock_ak(search_error=Exception("网络超时"))
    with patch("backend.adapters.akshare_adapter._get_ak", return_value=mock_ak):
        with pytest.raises(DataFetchError, match="获取 A 股股票列表失败"):
            await adapter.search_stocks("茅台")


# --- get_daily_ohlcv 测试 ---


@pytest.mark.asyncio
async def test_get_daily_ohlcv(adapter, mock_daily_df):
    """获取日K线数据应正确转换为 DailyOHLCV 模型"""
    mock_ak = _make_mock_ak(daily_df=mock_daily_df)
    with patch("backend.adapters.akshare_adapter._get_ak", return_value=mock_ak):
        results = await adapter.get_daily_ohlcv("600519", "2024-01-02", "2024-01-03")
    assert len(results) == 2
    assert results[0].date == "2024-01-02"
    assert results[0].open == 1700.0
    assert results[0].close == 1720.0
    assert results[0].high == 1730.0
    assert results[0].low == 1695.0
    assert results[0].volume == 10000


@pytest.mark.asyncio
async def test_get_daily_ohlcv_api_error(adapter):
    """AKShare K线调用失败时应抛出 DataFetchError"""
    mock_ak = _make_mock_ak(daily_error=Exception("接口限流"))
    with patch("backend.adapters.akshare_adapter._get_ak", return_value=mock_ak):
        with pytest.raises(DataFetchError, match="获取股票 600519 日K线数据失败"):
            await adapter.get_daily_ohlcv("600519", "2024-01-01", "2024-01-31")
