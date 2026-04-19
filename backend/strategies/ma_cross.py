"""
均线交叉策略（MA Cross Strategy）。

均线交叉是最经典的技术分析方法之一，通过比较不同周期的移动平均线来判断趋势方向。

均线计算方法：
    简单移动平均线（SMA）= 最近 N 个交易日收盘价之和 / N
    例如：5日均线 = 最近5个交易日收盘价的算术平均值

金叉（Golden Cross）：
    短期均线从下方向上穿越长期均线，表示短期趋势转强，产生买入信号。
    含义：近期价格上涨速度超过长期趋势，市场可能进入上升通道。

死叉（Death Cross）：
    短期均线从上方向下穿越长期均线，表示短期趋势转弱，产生卖出信号。
    含义：近期价格下跌速度超过长期趋势，市场可能进入下降通道。

满足需求: 4（均线交叉策略）
"""

from typing import List, Dict, Any

from backend.models.schemas import DailyOHLCV, TradeSignal, StrategyParam, SignalType
from backend.strategies.base import Strategy


def compute_sma(prices: List[float], period: int) -> List[float]:
    """
    计算简单移动平均线（Simple Moving Average）。

    计算方法：对最近 period 个收盘价求算术平均值。
    前 period-1 个数据点因数据不足，用 NaN 表示（不参与信号判断）。

    Args:
        prices: 收盘价列表，按日期升序排列
        period: 均线周期（天数）

    Returns:
        与 prices 等长的均线值列表，前 period-1 个元素为 float('nan')
    """
    result: List[float] = []
    for i in range(len(prices)):
        if i < period - 1:
            # 数据不足一个完整周期，无法计算均线
            result.append(float('nan'))
        else:
            # 取最近 period 个收盘价的算术平均值
            window = prices[i - period + 1: i + 1]
            result.append(sum(window) / period)
    return result


class MACrossStrategy(Strategy):
    """
    均线交叉策略。

    通过比较短期均线和长期均线的相对位置变化来生成买卖信号：
    - 金叉（短期均线上穿长期均线）→ 买入信号
    - 死叉（短期均线下穿长期均线）→ 卖出信号
    """

    def name(self) -> str:
        return "ma_cross"

    def description(self) -> str:
        return "均线交叉策略：通过短期均线与长期均线的金叉死叉产生买卖信号"

    def param_definitions(self) -> List[StrategyParam]:
        return [
            StrategyParam(
                name="short_period",
                label="短期均线天数",
                type="int",
                default=5,
                description="短期均线的计算周期，默认5日。较小的值对价格变化更敏感。",
            ),
            StrategyParam(
                name="long_period",
                label="长期均线天数",
                type="int",
                default=20,
                description="长期均线的计算周期，默认20日。较大的值更能反映长期趋势。",
            ),
        ]

    def validate_params(self, params: Dict[str, Any]) -> None:
        """
        校验均线参数合法性。

        规则：短期均线天数必须严格小于长期均线天数，否则策略无意义。

        Args:
            params: 包含 short_period 和 long_period 的参数字典

        Raises:
            ValueError: 短期均线天数 >= 长期均线天数时抛出
        """
        short_period = int(params.get("short_period", 5))
        long_period = int(params.get("long_period", 20))

        if short_period >= long_period:
            raise ValueError(
                f"短期均线天数({short_period})必须小于长期均线天数({long_period})"
            )

    def generate_signals(
        self, data: List[DailyOHLCV], params: Dict[str, Any]
    ) -> List[TradeSignal]:
        """
        根据历史K线数据和均线参数生成买卖信号。

        算法流程：
        1. 提取收盘价序列
        2. 分别计算短期均线和长期均线
        3. 逐日比较两条均线的相对位置，检测交叉点：
           - 前一日短期均线 <= 长期均线，当日短期均线 > 长期均线 → 金叉（买入）
           - 前一日短期均线 >= 长期均线，当日短期均线 < 长期均线 → 死叉（卖出）

        Args:
            data: 日K线数据列表，按日期升序排列
            params: 策略参数，包含 short_period 和 long_period

        Returns:
            买卖信号列表
        """
        short_period = int(params.get("short_period", 5))
        long_period = int(params.get("long_period", 20))

        # 数据量不足以计算长期均线时，无法产生信号
        if len(data) < long_period:
            return []

        # 提取收盘价序列
        closes = [d.close for d in data]

        # 计算短期均线和长期均线
        short_ma = compute_sma(closes, short_period)
        long_ma = compute_sma(closes, long_period)

        signals: List[TradeSignal] = []

        # 从长期均线有效的第一个位置开始检测交叉
        # 需要至少两个连续有效点才能判断交叉，所以从 long_period 开始
        for i in range(long_period, len(data)):
            prev_short = short_ma[i - 1]
            prev_long = long_ma[i - 1]
            curr_short = short_ma[i]
            curr_long = long_ma[i]

            # 跳过包含 NaN 的数据点
            if any(
                v != v  # NaN 不等于自身，这是检测 NaN 的标准方法
                for v in [prev_short, prev_long, curr_short, curr_long]
            ):
                continue

            # 金叉判断：前一日短期均线 <= 长期均线，当日短期均线 > 长期均线
            if prev_short <= prev_long and curr_short > curr_long:
                signals.append(
                    TradeSignal(date=data[i].date, signal_type=SignalType.BUY)
                )
            # 死叉判断：前一日短期均线 >= 长期均线，当日短期均线 < 长期均线
            elif prev_short >= prev_long and curr_short < curr_long:
                signals.append(
                    TradeSignal(date=data[i].date, signal_type=SignalType.SELL)
                )

        return signals
