"""
Pydantic 数据模型定义。
定义系统中所有 API 请求/响应和内部数据传递使用的数据结构。
满足需求: 2.5（OHLCV 字段定义）、7.3（回测指标）、7.4（交易记录）、7.5（资金曲线）、10.2（策略参数展示）
"""

from pydantic import BaseModel
from typing import List, Optional
from enum import Enum


# --- 基础模型 ---

class StockInfo(BaseModel):
    """股票基本信息"""
    code: str          # 股票代码
    name: str          # 股票名称


class DailyOHLCV(BaseModel):
    """日K线数据"""
    date: str          # 日期 YYYY-MM-DD
    open: float        # 开盘价
    close: float       # 收盘价
    high: float        # 最高价
    low: float         # 最低价
    volume: float      # 成交量


# --- 策略相关 ---

class SignalType(str, Enum):
    """买卖信号类型"""
    BUY = "buy"
    SELL = "sell"


class TradeSignal(BaseModel):
    """买卖信号"""
    date: str                # 信号日期
    signal_type: SignalType  # 买入/卖出


class StrategyParam(BaseModel):
    """策略参数定义"""
    name: str          # 参数名
    label: str         # 中文显示名
    type: str          # 参数类型（int/float）
    default: float     # 默认值
    description: str   # 中文说明


class StrategyInfo(BaseModel):
    """策略信息（用于前端展示）"""
    name: str                        # 策略标识名
    display_name: str                # 中文显示名
    description: str                 # 策略描述
    params: List[StrategyParam]      # 可配置参数列表


# --- 回测相关 ---

class BacktestRequest(BaseModel):
    """回测请求参数"""
    stock_code: str                        # 股票代码
    strategy_name: str                     # 策略名称
    strategy_params: dict                  # 策略参数
    start_date: str                        # 起始日期
    end_date: str                          # 结束日期
    initial_capital: float                 # 初始资金
    commission_rate: float = 0.0005        # 手续费率，默认万五


class TradeRecord(BaseModel):
    """单笔交易记录"""
    buy_date: str        # 买入日期
    buy_price: float     # 买入价格
    sell_date: str       # 卖出日期
    sell_price: float    # 卖出价格
    shares: int          # 交易股数
    return_rate: float   # 单笔收益率


class EquityPoint(BaseModel):
    """资金曲线数据点"""
    date: str            # 日期
    equity: float        # 当日总资产


class BacktestResult(BaseModel):
    """回测结果"""
    total_return: float                    # 总收益率
    annual_return: float                   # 年化收益率
    max_drawdown: float                    # 最大回撤
    win_rate: float                        # 胜率
    profit_loss_ratio: float               # 盈亏比
    trade_records: List[TradeRecord]       # 交易记录列表
    equity_curve: List[EquityPoint]        # 每日资金曲线
    signals: List[TradeSignal]             # 买卖信号列表
    message: Optional[str] = None          # 提示信息（如无信号提示）


class SearchResult(BaseModel):
    """股票搜索结果"""
    stocks: List[StockInfo]                # 匹配的股票列表
    message: Optional[str] = None          # 提示信息（如无匹配提示）
