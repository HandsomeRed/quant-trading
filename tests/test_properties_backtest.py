"""
回测引擎属性测试。
使用 Hypothesis 对回测引擎的指标计算、交易记录、资金曲线、手续费和交易单位进行基于属性的测试。
"""

import math
from datetime import datetime, timedelta
from typing import List, Tuple

import pytest
from hypothesis import given, settings, assume
from hypothesis import strategies as st

from backend.core.backtest_engine import BacktestEngine
from backend.models.schemas import (
    DailyOHLCV,
    TradeSignal,
    SignalType,
    BacktestResult,
)


# --- Hypothesis 策略：生成价格序列和信号 ---

finite_price = st.floats(min_value=1.0, max_value=500.0, allow_nan=False, allow_infinity=False)


def make_dates(n: int, start: str = "2020-01-01") -> List[str]:
    """生成 n 个连续交易日日期字符串。"""
    base = datetime.strptime(start, "%Y-%m-%d")
    return [(base + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(n)]


@st.composite
def backtest_scenario(draw, min_data_size: int = 10, max_data_size: int = 100):
    """生成一个完整的回测场景：价格数据 + 交替买卖信号。

    确保信号日期在数据日期范围内，且买卖交替出现。
    """
    n = draw(st.integers(min_value=min_data_size, max_value=max_data_size))
    prices = draw(st.lists(finite_price, min_size=n, max_size=n))
    dates = make_dates(n)

    data = [
        DailyOHLCV(
            date=dates[i],
            open=prices[i] * 0.99,
            close=prices[i],
            high=prices[i] * 1.02,
            low=prices[i] * 0.97,
            volume=1000000.0,
        )
        for i in range(n)
    ]

    # 生成交替的买卖信号：从可用日期中选取偶数个索引
    available_indices = list(range(0, n))
    num_signals = draw(st.integers(min_value=2, max_value=min(10, n)))
    # 确保偶数个信号（成对买卖）
    num_signals = num_signals - (num_signals % 2)
    if num_signals < 2:
        num_signals = 2

    # 选取 num_signals 个不重复的排序索引
    signal_indices = draw(
        st.lists(
            st.sampled_from(available_indices),
            min_size=num_signals,
            max_size=num_signals,
            unique=True,
        )
    )
    signal_indices.sort()

    signals = []
    for i, idx in enumerate(signal_indices):
        sig_type = SignalType.BUY if i % 2 == 0 else SignalType.SELL
        signals.append(TradeSignal(date=dates[idx], signal_type=sig_type))

    initial_capital = draw(st.floats(min_value=10000, max_value=1000000, allow_nan=False, allow_infinity=False))
    commission_rate = draw(st.floats(min_value=0, max_value=0.01, allow_nan=False, allow_infinity=False))

    return data, signals, initial_capital, commission_rate


# Feature: quant-trading, Property 9: 回测指标计算正确性
# **Validates: Requirements 7.3**
@settings(max_examples=100, deadline=None)
@given(scenario=backtest_scenario())
def test_total_return_matches_equity(scenario):
    """Property 9: 回测指标计算正确性 — total_return = (final_equity - initial_capital) / initial_capital。

    对于任意包含至少一笔完整交易的回测结果，总收益率应等于
    (最终资产 - 初始资金) / 初始资金。
    """
    data, signals, initial_capital, commission_rate = scenario
    engine = BacktestEngine()
    result = engine.run(data, signals, initial_capital, commission_rate)

    # 从资金曲线获取最终资产
    final_equity = result.equity_curve[-1].equity
    expected_return = (final_equity - initial_capital) / initial_capital

    assert math.isclose(result.total_return, expected_return, rel_tol=1e-7, abs_tol=1e-9), (
        f"total_return={result.total_return}, expected={expected_return}, "
        f"final_equity={final_equity}, initial_capital={initial_capital}"
    )


# Feature: quant-trading, Property 10: 回测交易记录完整性
# **Validates: Requirements 7.4**
@settings(max_examples=100, deadline=None)
@given(scenario=backtest_scenario())
def test_trade_record_prices_match_data(scenario):
    """Property 10: 回测交易记录完整性 — 每笔交易记录的买入/卖出价格与历史数据对应日期收盘价一致。

    对于任意回测执行过程中产生的交易记录，每条记录的买入价格、卖出价格
    应与历史数据中对应日期的收盘价一致。
    """
    data, signals, initial_capital, commission_rate = scenario
    engine = BacktestEngine()
    result = engine.run(data, signals, initial_capital, commission_rate)

    # 构建日期->收盘价映射
    price_map = {d.date: d.close for d in data}

    for tr in result.trade_records:
        assert tr.buy_date in price_map, f"买入日期 {tr.buy_date} 不在数据中"
        assert tr.sell_date in price_map, f"卖出日期 {tr.sell_date} 不在数据中"

        assert math.isclose(tr.buy_price, price_map[tr.buy_date], rel_tol=1e-9), (
            f"买入价格 {tr.buy_price} != 收盘价 {price_map[tr.buy_date]} (日期: {tr.buy_date})"
        )
        assert math.isclose(tr.sell_price, price_map[tr.sell_date], rel_tol=1e-9), (
            f"卖出价格 {tr.sell_price} != 收盘价 {price_map[tr.sell_date]} (日期: {tr.sell_date})"
        )


# Feature: quant-trading, Property 11: 资金曲线一致性
# **Validates: Requirements 7.5**
@settings(max_examples=100, deadline=None)
@given(scenario=backtest_scenario())
def test_equity_curve_consistency(scenario):
    """Property 11: 资金曲线一致性 — 首点等于初始资金（或买入后接近），末点等于最终资产。

    对于任意回测结果，资金曲线的最后一个数据点应等于最终资产（与 total_return 一致）。
    如果第一天没有买入信号，首点应等于初始资金。
    """
    data, signals, initial_capital, commission_rate = scenario
    engine = BacktestEngine()
    result = engine.run(data, signals, initial_capital, commission_rate)

    assert len(result.equity_curve) == len(data), (
        f"资金曲线长度 {len(result.equity_curve)} != 数据长度 {len(data)}"
    )

    # 末点等于最终资产
    final_equity = result.equity_curve[-1].equity
    expected_final = initial_capital * (1 + result.total_return)
    assert math.isclose(final_equity, expected_final, rel_tol=1e-6, abs_tol=1e-2), (
        f"末点资产 {final_equity} != 预期 {expected_final}"
    )

    # 首点：如果第一天有买入信号，首点可能不等于初始资金（因为买入后持仓价值变化）
    # 如果第一天没有买入信号，首点应等于初始资金
    first_day_has_buy = any(
        s.date == data[0].date and s.signal_type == SignalType.BUY for s in signals
    )
    if not first_day_has_buy:
        assert math.isclose(result.equity_curve[0].equity, initial_capital, rel_tol=1e-9), (
            f"首点资产 {result.equity_curve[0].equity} != 初始资金 {initial_capital}"
        )


# Feature: quant-trading, Property 12: 手续费扣除正确性
# **Validates: Requirements 7.2**
@settings(max_examples=100, deadline=None)
@given(scenario=backtest_scenario())
def test_higher_commission_lower_return(scenario):
    """Property 12: 手续费扣除正确性 — 更高手续费率的总收益率不大于更低手续费率的结果。

    对于相同的交易信号序列和历史数据，使用更高手续费率的回测结果的总收益率
    应不大于使用更低手续费率的结果。

    注意：由于A股100股最小交易单位的取整效应，不同手续费率可能导致买入股数不同，
    从而影响收益率的单调性。因此仅在两次回测买入股数相同时验证此属性。
    """
    data, signals, initial_capital, commission_rate = scenario
    engine = BacktestEngine()

    # 使用两个不同的手续费率：0（无手续费）和给定的 commission_rate
    result_low = engine.run(data, signals, initial_capital, commission_rate=0.0)
    result_high = engine.run(data, signals, initial_capital, commission_rate=commission_rate)

    # 仅在两次回测的每笔交易股数相同时验证（排除100股取整导致的差异）
    if len(result_low.trade_records) == len(result_high.trade_records):
        same_shares = all(
            tl.shares == th.shares
            for tl, th in zip(result_low.trade_records, result_high.trade_records)
        )
        if same_shares:
            assert result_high.total_return <= result_low.total_return + 1e-9, (
                f"高手续费率({commission_rate})收益率 {result_high.total_return} > "
                f"零手续费率收益率 {result_low.total_return}"
            )


# Feature: quant-trading, Property 13: A股最小交易单位
# **Validates: Requirements 7.8**
@settings(max_examples=100, deadline=None)
@given(scenario=backtest_scenario())
def test_trade_shares_multiple_of_100(scenario):
    """Property 13: A股最小交易单位 — 所有交易记录的股数为100的正整数倍。

    对于任意回测产生的交易记录，交易股数应为 100 的正整数倍（即至少 1 手）。
    """
    data, signals, initial_capital, commission_rate = scenario
    engine = BacktestEngine()
    result = engine.run(data, signals, initial_capital, commission_rate)

    for tr in result.trade_records:
        assert tr.shares > 0, f"交易股数 {tr.shares} 应为正数"
        assert tr.shares % 100 == 0, (
            f"交易股数 {tr.shares} 不是100的整数倍 "
            f"(买入日期: {tr.buy_date}, 卖出日期: {tr.sell_date})"
        )
