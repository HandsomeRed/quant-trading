"""
MACD 策略（Moving Average Convergence Divergence）。

MACD 是一种趋势跟踪类技术指标，通过快慢两条指数移动平均线的差值来判断趋势方向和强度。

核心概念：
    DIF（快线/差离值）：
        DIF = EMA(close, fast_period) - EMA(close, slow_period)
        含义：短期趋势与长期趋势的偏离程度。DIF > 0 表示短期趋势强于长期趋势（多头市场），
        DIF < 0 表示短期趋势弱于长期趋势（空头市场）。

    DEA（信号线/讯号线）：
        DEA = EMA(DIF, signal_period)
        含义：DIF 的平滑值，用于过滤 DIF 的短期波动，作为交易信号的触发线。

    MACD 柱状图（红绿柱）：
        MACD柱 = 2 * (DIF - DEA)
        含义：DIF 与 DEA 的差值放大两倍。红柱（正值）表示多头力量增强，
        绿柱（负值）表示空头力量增强。柱状图由长变短预示趋势可能反转。

    EMA（指数移动平均线）计算方法：
        EMA_today = close_today * k + EMA_yesterday * (1 - k)
        其中 k = 2 / (period + 1)
        EMA 相比 SMA 对近期价格赋予更高权重，对价格变化反应更灵敏。

交易信号：
    金叉（Golden Cross）：DIF 从下方向上穿越 DEA → 买入信号
        含义：短期趋势加速上行，多头力量增强，适合买入。
    死叉（Death Cross）：DIF 从上方向下穿越 DEA → 卖出信号
        含义：短期趋势加速下行，空头力量增强，适合卖出。

满足需求: 5（MACD策略）
"""

from typing import List, Dict, Any

from backend.models.schemas import DailyOHLCV, TradeSignal, StrategyParam, SignalType
from backend.strategies.base import Strategy


def compute_ema(values: List[float], period: int) -> List[float]:
    """
    计算指数移动平均线（Exponential Moving Average）。

    EMA 的计算方法：
        1. 第一个 EMA 值使用前 period 个数据的简单平均值（SMA）作为初始值
        2. 之后每个 EMA 值 = 当前值 * k + 前一个 EMA * (1 - k)
        3. 其中平滑系数 k = 2 / (period + 1)

    前 period-1 个数据点因数据不足，用 NaN 表示（不参与信号判断）。

    Args:
        values: 数值列表（收盘价或 DIF 序列），按时间升序排列
        period: EMA 周期

    Returns:
        与 values 等长的 EMA 值列表，前 period-1 个元素为 float('nan')
    """
    if len(values) < period:
        return [float('nan')] * len(values)

    result: List[float] = []
    # 平滑系数：周期越短，k 越大，对近期价格越敏感
    k = 2.0 / (period + 1)

    # 前 period-1 个数据不足以计算 EMA，填充 NaN
    for i in range(period - 1):
        result.append(float('nan'))

    # 第一个 EMA 值 = 前 period 个数据的简单平均值（SMA）
    initial_sma = sum(values[:period]) / period
    result.append(initial_sma)

    # 后续 EMA 值递推计算
    for i in range(period, len(values)):
        ema_value = values[i] * k + result[-1] * (1 - k)
        result.append(ema_value)

    return result


class MACDStrategy(Strategy):
    """
    MACD 策略。

    通过 DIF（快线）与 DEA（信号线）的交叉来生成买卖信号：
    - 金叉（DIF 上穿 DEA）→ 买入信号
    - 死叉（DIF 下穿 DEA）→ 卖出信号

    默认参数：快线周期 12、慢线周期 26、信号线周期 9（经典 MACD 参数）。
    """

    def name(self) -> str:
        return "macd"

    def description(self) -> str:
        return "MACD策略：通过DIF与DEA的金叉死叉产生买卖信号"

    def param_definitions(self) -> List[StrategyParam]:
        return [
            StrategyParam(
                name="fast_period",
                label="快线周期",
                type="int",
                default=12,
                description="快线EMA周期，默认12日。较小的值对价格变化更敏感。",
            ),
            StrategyParam(
                name="slow_period",
                label="慢线周期",
                type="int",
                default=26,
                description="慢线EMA周期，默认26日。较大的值更能反映长期趋势。",
            ),
            StrategyParam(
                name="signal_period",
                label="信号线周期",
                type="int",
                default=9,
                description="信号线EMA周期，默认9日。用于平滑DIF，产生交易信号。",
            ),
        ]

    def validate_params(self, params: Dict[str, Any]) -> None:
        """
        校验 MACD 参数合法性。

        规则：快线周期必须严格小于慢线周期，否则 DIF 计算无意义。

        Args:
            params: 包含 fast_period、slow_period、signal_period 的参数字典

        Raises:
            ValueError: 快线周期 >= 慢线周期时抛出
        """
        fast_period = int(params.get("fast_period", 12))
        slow_period = int(params.get("slow_period", 26))

        if fast_period >= slow_period:
            raise ValueError(
                f"快线周期({fast_period})必须小于慢线周期({slow_period})"
            )

    def generate_signals(
        self, data: List[DailyOHLCV], params: Dict[str, Any]
    ) -> List[TradeSignal]:
        """
        根据历史K线数据和 MACD 参数生成买卖信号。

        算法流程：
        1. 提取收盘价序列
        2. 计算快线 EMA 和慢线 EMA
        3. 计算 DIF = 快线 EMA - 慢线 EMA
        4. 计算 DEA = EMA(DIF, signal_period)
        5. 逐日比较 DIF 和 DEA 的相对位置，检测交叉点：
           - 前一日 DIF <= DEA，当日 DIF > DEA → 金叉（买入）
           - 前一日 DIF >= DEA，当日 DIF < DEA → 死叉（卖出）

        注意：MACD 柱状图 = 2 * (DIF - DEA)，虽然本策略不直接使用柱状图
        产生信号，但柱状图的正负转换与金叉死叉一致。

        Args:
            data: 日K线数据列表，按日期升序排列
            params: 策略参数，包含 fast_period、slow_period、signal_period

        Returns:
            买卖信号列表
        """
        fast_period = int(params.get("fast_period", 12))
        slow_period = int(params.get("slow_period", 26))
        signal_period = int(params.get("signal_period", 9))

        # 数据量不足以计算慢线 EMA 时，无法产生信号
        if len(data) < slow_period:
            return []

        # 第一步：提取收盘价序列
        closes = [d.close for d in data]

        # 第二步：计算快线 EMA（短周期）和慢线 EMA（长周期）
        fast_ema = compute_ema(closes, fast_period)
        slow_ema = compute_ema(closes, slow_period)

        # 第三步：计算 DIF（快线 - 慢线）
        # DIF 反映短期趋势与长期趋势的偏离程度
        dif: List[float] = []
        for i in range(len(closes)):
            f = fast_ema[i]
            s = slow_ema[i]
            # 任一 EMA 为 NaN 时，DIF 也为 NaN
            if f != f or s != s:
                dif.append(float('nan'))
            else:
                dif.append(f - s)

        # 第四步：计算 DEA = EMA(DIF, signal_period)
        # 需要从 DIF 有效值开始计算，跳过前面的 NaN
        # 找到 DIF 中第一个有效值的位置（即 slow_period - 1）
        valid_start = slow_period - 1
        valid_dif = dif[valid_start:]

        # 对有效的 DIF 序列计算 EMA 得到 DEA
        dea_valid = compute_ema(valid_dif, signal_period)

        # 将 DEA 对齐回原始长度，前面填充 NaN
        dea: List[float] = [float('nan')] * valid_start + dea_valid

        # 第五步：检测 DIF 与 DEA 的交叉，生成买卖信号
        signals: List[TradeSignal] = []

        for i in range(1, len(data)):
            prev_dif = dif[i - 1]
            prev_dea = dea[i - 1]
            curr_dif = dif[i]
            curr_dea = dea[i]

            # 跳过包含 NaN 的数据点（NaN != NaN）
            if any(
                v != v
                for v in [prev_dif, prev_dea, curr_dif, curr_dea]
            ):
                continue

            # 金叉判断：前一日 DIF <= DEA，当日 DIF > DEA
            if prev_dif <= prev_dea and curr_dif > curr_dea:
                signals.append(
                    TradeSignal(date=data[i].date, signal_type=SignalType.BUY)
                )
            # 死叉判断：前一日 DIF >= DEA，当日 DIF < DEA
            elif prev_dif >= prev_dea and curr_dif < curr_dea:
                signals.append(
                    TradeSignal(date=data[i].date, signal_type=SignalType.SELL)
                )

        return signals
