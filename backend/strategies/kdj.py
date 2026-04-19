"""
KDJ 策略（KDJ Stochastic Oscillator）。

KDJ 是一种超买超卖类技术指标，通过比较收盘价在一段时间内的相对位置来判断市场状态。

核心概念：
    RSV（未成熟随机值）：
        RSV = (close - lowest_low_N) / (highest_high_N - lowest_low_N) * 100
        含义：当前收盘价在最近 N 日价格区间中的相对位置。
        RSV 接近 100 表示收盘价接近区间最高点（强势），接近 0 表示接近最低点（弱势）。

    K 值（快速随机指标）：
        K = 2/3 * K_prev + 1/3 * RSV
        初始 K 值 = 50
        含义：RSV 的平滑值，反映近期价格的相对强弱。K 值越高表示越强势。

    D 值（慢速随机指标）：
        D = 2/3 * D_prev + 1/3 * K
        初始 D 值 = 50
        含义：K 值的再次平滑，比 K 值更稳定，用于确认趋势方向。

    J 值：
        J = 3 * K - 2 * D
        含义：K 值与 D 值的偏离程度。J 值可以超出 0-100 范围，
        J > 100 表示极度超买，J < 0 表示极度超卖。

超买超卖判断逻辑：
    超卖区（K < 20）：市场处于弱势，价格可能被低估，存在反弹机会。
    超买区（K > 80）：市场处于强势，价格可能被高估，存在回调风险。

交易信号：
    买入信号（超卖区金叉）：K 线从下方上穿 D 线，且 K 值 < 20
        含义：市场在超卖区出现反转迹象，是潜在的买入时机。
    卖出信号（超买区死叉）：K 线从上方下穿 D 线，且 K 值 > 80
        含义：市场在超买区出现反转迹象，是潜在的卖出时机。

满足需求: 6（KDJ策略）
"""

from typing import List, Dict, Any

from backend.models.schemas import DailyOHLCV, TradeSignal, StrategyParam, SignalType
from backend.strategies.base import Strategy


def compute_kdj(
    highs: List[float],
    lows: List[float],
    closes: List[float],
    period: int,
) -> tuple[List[float], List[float], List[float]]:
    """
    计算 KDJ 指标的 K、D、J 值。

    计算步骤：
    1. 计算 RSV：当前收盘价在最近 period 日最高价和最低价区间中的相对位置
       RSV = (close - lowest_low) / (highest_high - lowest_low) * 100
    2. 递推计算 K 值：K = 2/3 * K_prev + 1/3 * RSV（初始 K = 50）
    3. 递推计算 D 值：D = 2/3 * D_prev + 1/3 * K（初始 D = 50）
    4. 计算 J 值：J = 3 * K - 2 * D

    Args:
        highs: 最高价列表，按日期升序排列
        lows: 最低价列表，按日期升序排列
        closes: 收盘价列表，按日期升序排列
        period: 计算周期（回看天数）

    Returns:
        (K值列表, D值列表, J值列表) 三元组，
        前 period-1 个元素为 NaN（数据不足以计算）
    """
    n = len(closes)
    if n < period:
        return (
            [float("nan")] * n,
            [float("nan")] * n,
            [float("nan")] * n,
        )

    k_values: List[float] = []
    d_values: List[float] = []
    j_values: List[float] = []

    # 前 period-1 个数据点不足以计算 RSV，填充 NaN
    for _ in range(period - 1):
        k_values.append(float("nan"))
        d_values.append(float("nan"))
        j_values.append(float("nan"))

    # K 和 D 的初始值设为 50（中性位置）
    k_prev = 50.0
    d_prev = 50.0

    for i in range(period - 1, n):
        # 取最近 period 日的最高价和最低价
        window_highs = highs[i - period + 1 : i + 1]
        window_lows = lows[i - period + 1 : i + 1]
        highest_high = max(window_highs)
        lowest_low = min(window_lows)

        # 计算 RSV：收盘价在区间中的相对位置（0-100）
        # 当最高价等于最低价时（价格无波动），RSV 设为 50（中性值）
        if highest_high == lowest_low:
            rsv = 50.0
        else:
            rsv = (closes[i] - lowest_low) / (highest_high - lowest_low) * 100.0

        # 递推计算 K 值：K = 2/3 * K_prev + 1/3 * RSV
        k = (2.0 / 3.0) * k_prev + (1.0 / 3.0) * rsv
        # 递推计算 D 值：D = 2/3 * D_prev + 1/3 * K
        d = (2.0 / 3.0) * d_prev + (1.0 / 3.0) * k
        # 计算 J 值：J = 3K - 2D，可超出 0-100 范围
        j = 3.0 * k - 2.0 * d

        k_values.append(k)
        d_values.append(d)
        j_values.append(j)

        k_prev = k
        d_prev = d

    return k_values, d_values, j_values


class KDJStrategy(Strategy):
    """
    KDJ 策略。

    通过 K 线与 D 线在超买超卖区域的交叉来生成买卖信号：
    - 超卖区金叉（K 上穿 D 且 K < 20）→ 买入信号
    - 超买区死叉（K 下穿 D 且 K > 80）→ 卖出信号

    默认参数：计算周期 9 日（经典 KDJ 参数）。
    """

    def name(self) -> str:
        return "kdj"

    def description(self) -> str:
        return "KDJ策略：通过K线与D线在超买超卖区域的交叉产生买卖信号"

    def param_definitions(self) -> List[StrategyParam]:
        return [
            StrategyParam(
                name="period",
                label="计算周期",
                type="int",
                default=9,
                description="KDJ计算周期，默认9日。用于计算RSV时回看的天数。",
            ),
        ]

    def validate_params(self, params: Dict[str, Any]) -> None:
        """
        校验 KDJ 参数合法性。

        规则：计算周期必须 >= 2，否则无法计算有意义的最高价/最低价区间。

        Args:
            params: 包含 period 的参数字典

        Raises:
            ValueError: 周期 < 2 时抛出
        """
        period = int(params.get("period", 9))

        if period < 2:
            raise ValueError(
                f"计算周期({period})必须大于或等于2"
            )

    def generate_signals(
        self, data: List[DailyOHLCV], params: Dict[str, Any]
    ) -> List[TradeSignal]:
        """
        根据历史K线数据和 KDJ 参数生成买卖信号。

        算法流程：
        1. 提取最高价、最低价、收盘价序列
        2. 计算 K、D、J 值
        3. 逐日检测 K 线与 D 线的交叉，结合超买超卖区域判断：
           - 前一日 K <= D，当日 K > D，且当日 K < 20 → 超卖区金叉（买入）
           - 前一日 K >= D，当日 K < D，且当日 K > 80 → 超买区死叉（卖出）

        Args:
            data: 日K线数据列表，按日期升序排列
            params: 策略参数，包含 period

        Returns:
            买卖信号列表
        """
        period = int(params.get("period", 9))

        # 数据量不足以计算 KDJ 时，无法产生信号
        if len(data) < period:
            return []

        # 提取价格序列
        highs = [d.high for d in data]
        lows = [d.low for d in data]
        closes = [d.close for d in data]

        # 计算 K、D、J 值
        k_values, d_values, j_values = compute_kdj(highs, lows, closes, period)

        signals: List[TradeSignal] = []

        # 从第二个有效数据点开始检测交叉（需要前一日数据做比较）
        for i in range(1, len(data)):
            prev_k = k_values[i - 1]
            prev_d = d_values[i - 1]
            curr_k = k_values[i]
            curr_d = d_values[i]

            # 跳过包含 NaN 的数据点（NaN != NaN）
            if any(
                v != v
                for v in [prev_k, prev_d, curr_k, curr_d]
            ):
                continue

            # 超卖区金叉判断：前一日 K <= D，当日 K > D，且当日 K < 20
            if prev_k <= prev_d and curr_k > curr_d and curr_k < 20:
                signals.append(
                    TradeSignal(date=data[i].date, signal_type=SignalType.BUY)
                )
            # 超买区死叉判断：前一日 K >= D，当日 K < D，且当日 K > 80
            elif prev_k >= prev_d and curr_k < curr_d and curr_k > 80:
                signals.append(
                    TradeSignal(date=data[i].date, signal_type=SignalType.SELL)
                )

        return signals
