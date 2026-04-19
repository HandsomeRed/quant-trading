"""
策略模块属性测试。
使用 Hypothesis 对三种策略（MA Cross、MACD、KDJ）的信号正确性和参数校验进行基于属性的测试。
"""

import math
from typing import List

import pytest
from hypothesis import given, settings, assume
from hypothesis import strategies as st

from backend.models.schemas import DailyOHLCV, SignalType
from backend.strategies.ma_cross import MACrossStrategy, compute_sma
from backend.strategies.macd import MACDStrategy, compute_ema
from backend.strategies.kdj import KDJStrategy, compute_kdj


# --- Hypothesis 策略：生成价格序列 ---

finite_price = st.floats(min_value=1.0, max_value=1000.0, allow_nan=False, allow_infinity=False)


def ohlcv_list_strategy(min_size: int = 2, max_size: int = 120):
    """生成具有递增日期的 DailyOHLCV 列表，价格为有限正浮点数。"""
    return st.lists(
        finite_price,
        min_size=min_size,
        max_size=max_size,
    ).map(
        lambda closes: [
            DailyOHLCV(
                date=f"2020-{(i // 28) + 1:02d}-{(i % 28) + 1:02d}",
                open=c * 0.99,
                close=c,
                high=c * 1.02,
                low=c * 0.97,
                volume=1000000.0,
            )
            for i, c in enumerate(closes)
        ]
    )


def ohlcv_with_hlc_strategy(min_size: int = 2, max_size: int = 120):
    """生成具有独立 high/low/close 的 DailyOHLCV 列表，用于 KDJ 测试。"""
    return st.lists(
        st.tuples(finite_price, finite_price, finite_price),
        min_size=min_size,
        max_size=max_size,
    ).map(
        lambda triples: [
            DailyOHLCV(
                date=f"2020-{(i // 28) + 1:02d}-{(i % 28) + 1:02d}",
                open=sorted([h, l, c])[1],  # open between high and low
                close=c,
                high=max(h, l, c),
                low=min(h, l, c),
                volume=1000000.0,
            )
            for i, (h, l, c) in enumerate(triples)
        ]
    )



# Feature: quant-trading, Property 5: 均线交叉信号正确性
# **Validates: Requirements 4.2, 4.3**
@settings(max_examples=100, deadline=None)
@given(
    data=ohlcv_list_strategy(min_size=25, max_size=120),
    short_period=st.integers(min_value=2, max_value=10),
    long_period=st.integers(min_value=11, max_value=24),
)
def test_ma_cross_signal_correctness(data, short_period, long_period):
    """Property 5: 均线交叉信号正确性 — 买入信号对应短期均线上穿长期均线，卖出信号对应下穿。

    对于任意价格序列和合法的短期/长期均线参数，MA_Cross_Strategy 生成的每个买入信号
    应对应短期均线上穿长期均线的时刻，每个卖出信号应对应短期均线下穿长期均线的时刻。
    """
    assume(short_period < long_period)
    assume(len(data) >= long_period + 1)

    strategy = MACrossStrategy()
    params = {"short_period": short_period, "long_period": long_period}
    signals = strategy.generate_signals(data, params)

    # 独立计算均线进行验证
    closes = [d.close for d in data]
    short_ma = compute_sma(closes, short_period)
    long_ma = compute_sma(closes, long_period)

    # 建立日期到索引的映射
    date_to_idx = {d.date: i for i, d in enumerate(data)}

    for sig in signals:
        idx = date_to_idx[sig.date]
        assert idx >= 1, f"信号出现在第一个数据点，无法判断交叉"

        prev_short = short_ma[idx - 1]
        prev_long = long_ma[idx - 1]
        curr_short = short_ma[idx]
        curr_long = long_ma[idx]

        # 跳过含 NaN 的值（不应出现，但防御性检查）
        assert not any(math.isnan(v) for v in [prev_short, prev_long, curr_short, curr_long]), \
            f"信号日期 {sig.date} 对应的均线值包含 NaN"

        if sig.signal_type == SignalType.BUY:
            # 金叉：前一日短期 <= 长期，当日短期 > 长期
            assert prev_short <= prev_long, (
                f"BUY 信号 {sig.date}: 前一日短期均线({prev_short:.4f}) 应 <= 长期均线({prev_long:.4f})"
            )
            assert curr_short > curr_long, (
                f"BUY 信号 {sig.date}: 当日短期均线({curr_short:.4f}) 应 > 长期均线({curr_long:.4f})"
            )
        elif sig.signal_type == SignalType.SELL:
            # 死叉：前一日短期 >= 长期，当日短期 < 长期
            assert prev_short >= prev_long, (
                f"SELL 信号 {sig.date}: 前一日短期均线({prev_short:.4f}) 应 >= 长期均线({prev_long:.4f})"
            )
            assert curr_short < curr_long, (
                f"SELL 信号 {sig.date}: 当日短期均线({curr_short:.4f}) 应 < 长期均线({curr_long:.4f})"
            )


# Feature: quant-trading, Property 6: MACD 交叉信号正确性
# **Validates: Requirements 5.2, 5.3**
@settings(max_examples=100, deadline=None)
@given(
    data=ohlcv_list_strategy(min_size=40, max_size=120),
    fast_period=st.integers(min_value=5, max_value=12),
    slow_period=st.integers(min_value=13, max_value=30),
    signal_period=st.integers(min_value=3, max_value=12),
)
def test_macd_signal_correctness(data, fast_period, slow_period, signal_period):
    """Property 6: MACD 交叉信号正确性 — 买入信号对应 DIF 上穿 DEA，卖出信号对应下穿。

    对于任意价格序列和合法的快线/慢线/信号线参数，MACD_Strategy 生成的每个买入信号
    应对应 DIF 从下方上穿 DEA 的时刻，每个卖出信号应对应 DIF 从上方下穿 DEA 的时刻。
    """
    assume(fast_period < slow_period)
    assume(len(data) >= slow_period + signal_period)

    strategy = MACDStrategy()
    params = {
        "fast_period": fast_period,
        "slow_period": slow_period,
        "signal_period": signal_period,
    }
    signals = strategy.generate_signals(data, params)

    # 独立计算 DIF 和 DEA 进行验证
    closes = [d.close for d in data]
    fast_ema = compute_ema(closes, fast_period)
    slow_ema = compute_ema(closes, slow_period)

    # 计算 DIF
    dif: List[float] = []
    for i in range(len(closes)):
        f = fast_ema[i]
        s = slow_ema[i]
        if math.isnan(f) or math.isnan(s):
            dif.append(float('nan'))
        else:
            dif.append(f - s)

    # 计算 DEA = EMA(valid_dif, signal_period)
    valid_start = slow_period - 1
    valid_dif = dif[valid_start:]
    dea_valid = compute_ema(valid_dif, signal_period)
    dea: List[float] = [float('nan')] * valid_start + dea_valid

    # 建立日期到索引的映射
    date_to_idx = {d.date: i for i, d in enumerate(data)}

    for sig in signals:
        idx = date_to_idx[sig.date]
        assert idx >= 1, f"信号出现在第一个数据点，无法判断交叉"

        prev_dif = dif[idx - 1]
        prev_dea = dea[idx - 1]
        curr_dif = dif[idx]
        curr_dea = dea[idx]

        assert not any(math.isnan(v) for v in [prev_dif, prev_dea, curr_dif, curr_dea]), \
            f"信号日期 {sig.date} 对应的 DIF/DEA 值包含 NaN"

        if sig.signal_type == SignalType.BUY:
            # 金叉：前一日 DIF <= DEA，当日 DIF > DEA
            assert prev_dif <= prev_dea, (
                f"BUY 信号 {sig.date}: 前一日 DIF({prev_dif:.4f}) 应 <= DEA({prev_dea:.4f})"
            )
            assert curr_dif > curr_dea, (
                f"BUY 信号 {sig.date}: 当日 DIF({curr_dif:.4f}) 应 > DEA({curr_dea:.4f})"
            )
        elif sig.signal_type == SignalType.SELL:
            # 死叉：前一日 DIF >= DEA，当日 DIF < DEA
            assert prev_dif >= prev_dea, (
                f"SELL 信号 {sig.date}: 前一日 DIF({prev_dif:.4f}) 应 >= DEA({prev_dea:.4f})"
            )
            assert curr_dif < curr_dea, (
                f"SELL 信号 {sig.date}: 当日 DIF({curr_dif:.4f}) 应 < DEA({curr_dea:.4f})"
            )


# Feature: quant-trading, Property 7: KDJ 信号正确性
# **Validates: Requirements 6.2, 6.3**
@settings(max_examples=100, deadline=None)
@given(
    data=ohlcv_with_hlc_strategy(min_size=15, max_size=120),
    period=st.integers(min_value=2, max_value=14),
)
def test_kdj_signal_correctness(data, period):
    """Property 7: KDJ 信号正确性 — 买入信号对应 K 上穿 D 且 K<20，卖出信号对应 K 下穿 D 且 K>80。

    对于任意价格序列和合法的计算周期参数，KDJ_Strategy 生成的每个买入信号
    应对应 K 线上穿 D 线且 K 值小于 20 的时刻，每个卖出信号应对应 K 线下穿 D 线且 K 值大于 80 的时刻。
    """
    assume(len(data) >= period + 1)

    strategy = KDJStrategy()
    params = {"period": period}
    signals = strategy.generate_signals(data, params)

    # 独立计算 KDJ 进行验证
    highs = [d.high for d in data]
    lows = [d.low for d in data]
    closes = [d.close for d in data]
    k_values, d_values, j_values = compute_kdj(highs, lows, closes, period)

    # 建立日期到索引的映射
    date_to_idx = {d.date: i for i, d in enumerate(data)}

    for sig in signals:
        idx = date_to_idx[sig.date]
        assert idx >= 1, f"信号出现在第一个数据点，无法判断交叉"

        prev_k = k_values[idx - 1]
        prev_d = d_values[idx - 1]
        curr_k = k_values[idx]
        curr_d = d_values[idx]

        assert not any(math.isnan(v) for v in [prev_k, prev_d, curr_k, curr_d]), \
            f"信号日期 {sig.date} 对应的 K/D 值包含 NaN"

        if sig.signal_type == SignalType.BUY:
            # 超卖区金叉：前一日 K <= D，当日 K > D，且当日 K < 20
            assert prev_k <= prev_d, (
                f"BUY 信号 {sig.date}: 前一日 K({prev_k:.4f}) 应 <= D({prev_d:.4f})"
            )
            assert curr_k > curr_d, (
                f"BUY 信号 {sig.date}: 当日 K({curr_k:.4f}) 应 > D({curr_d:.4f})"
            )
            assert curr_k < 20, (
                f"BUY 信号 {sig.date}: 当日 K({curr_k:.4f}) 应 < 20（超卖区）"
            )
        elif sig.signal_type == SignalType.SELL:
            # 超买区死叉：前一日 K >= D，当日 K < D，且当日 K > 80
            assert prev_k >= prev_d, (
                f"SELL 信号 {sig.date}: 前一日 K({prev_k:.4f}) 应 >= D({prev_d:.4f})"
            )
            assert curr_k < curr_d, (
                f"SELL 信号 {sig.date}: 当日 K({curr_k:.4f}) 应 < D({curr_d:.4f})"
            )
            assert curr_k > 80, (
                f"SELL 信号 {sig.date}: 当日 K({curr_k:.4f}) 应 > 80（超买区）"
            )


# Feature: quant-trading, Property 8: 策略参数校验
# **Validates: Requirements 4.5, 5.5, 6.5**
@settings(max_examples=100, deadline=None)
@given(
    short_period=st.integers(min_value=1, max_value=100),
    long_period=st.integers(min_value=1, max_value=100),
)
def test_ma_cross_invalid_params_raises(short_period, long_period):
    """Property 8a: MA 策略参数校验 — 短期 >= 长期时应抛出 ValueError。"""
    assume(short_period >= long_period)

    strategy = MACrossStrategy()
    with pytest.raises(ValueError):
        strategy.validate_params({"short_period": short_period, "long_period": long_period})


@settings(max_examples=100, deadline=None)
@given(
    fast_period=st.integers(min_value=1, max_value=100),
    slow_period=st.integers(min_value=1, max_value=100),
)
def test_macd_invalid_params_raises(fast_period, slow_period):
    """Property 8b: MACD 策略参数校验 — 快线 >= 慢线时应抛出 ValueError。"""
    assume(fast_period >= slow_period)

    strategy = MACDStrategy()
    with pytest.raises(ValueError):
        strategy.validate_params({"fast_period": fast_period, "slow_period": slow_period})


@settings(max_examples=100, deadline=None)
@given(
    period=st.integers(min_value=-100, max_value=1),
)
def test_kdj_invalid_params_raises(period):
    """Property 8c: KDJ 策略参数校验 — 周期 < 2 时应抛出 ValueError。"""
    strategy = KDJStrategy()
    with pytest.raises(ValueError):
        strategy.validate_params({"period": period})
