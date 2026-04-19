"""回测引擎单元测试

测试 BacktestEngine 的交易模拟、绩效指标计算、边界场景处理。
覆盖需求: 7.1-7.8
"""

import pytest

from backend.core.backtest_engine import BacktestEngine
from backend.core.exceptions import NoDataError
from backend.models.schemas import (
    DailyOHLCV,
    TradeSignal,
    SignalType,
)


@pytest.fixture
def engine():
    return BacktestEngine()


def _make_data(prices, start_date="2024-01-01"):
    """根据收盘价列表生成 DailyOHLCV 数据。"""
    from datetime import datetime, timedelta

    base = datetime.strptime(start_date, "%Y-%m-%d")
    result = []
    for i, p in enumerate(prices):
        d = base + timedelta(days=i)
        result.append(
            DailyOHLCV(
                date=d.strftime("%Y-%m-%d"),
                open=p,
                close=p,
                high=p,
                low=p,
                volume=1000.0,
            )
        )
    return result


def _make_signal(date: str, signal_type: SignalType) -> TradeSignal:
    return TradeSignal(date=date, signal_type=signal_type)


class TestNoDataScenario:
    """测试无数据场景（需求 7.7）"""

    def test_empty_data_raises_no_data_error(self, engine):
        with pytest.raises(NoDataError):
            engine.run([], [], 100000.0)

    def test_no_data_error_message(self, engine):
        with pytest.raises(NoDataError, match="请先获取数据"):
            engine.run([], [], 100000.0)


class TestNoSignalScenario:
    """测试无信号场景（需求 7.6）"""

    def test_no_signals_returns_message(self, engine):
        data = _make_data([10.0, 11.0, 12.0])
        result = engine.run(data, [], 100000.0)
        assert result.message == "该时间段内策略未产生交易信号"

    def test_no_signals_zero_return(self, engine):
        data = _make_data([10.0, 11.0, 12.0])
        result = engine.run(data, [], 100000.0)
        assert result.total_return == 0.0
        assert result.annual_return == 0.0
        assert result.max_drawdown == 0.0
        assert result.win_rate == 0.0

    def test_no_signals_empty_trades(self, engine):
        data = _make_data([10.0, 11.0, 12.0])
        result = engine.run(data, [], 100000.0)
        assert result.trade_records == []

    def test_no_signals_equity_curve_length(self, engine):
        data = _make_data([10.0, 11.0, 12.0])
        result = engine.run(data, [], 100000.0)
        assert len(result.equity_curve) == len(data)
        # 无交易时每日资产等于初始资金
        for point in result.equity_curve:
            assert point.equity == 100000.0


class TestSingleTrade:
    """测试单笔交易计算（需求 7.1, 7.3, 7.4）"""

    def test_single_profitable_trade(self, engine):
        """买入10元，卖出12元，验证收益率为正"""
        data = _make_data([10.0, 10.0, 12.0, 12.0])
        signals = [
            _make_signal("2024-01-01", SignalType.BUY),
            _make_signal("2024-01-03", SignalType.SELL),
        ]
        result = engine.run(data, signals, 100000.0, commission_rate=0.0)
        assert result.total_return > 0
        assert len(result.trade_records) == 1
        assert result.trade_records[0].buy_price == 10.0
        assert result.trade_records[0].sell_price == 12.0

    def test_single_losing_trade(self, engine):
        """买入12元，卖出10元，验证收益率为负"""
        data = _make_data([12.0, 12.0, 10.0, 10.0])
        signals = [
            _make_signal("2024-01-01", SignalType.BUY),
            _make_signal("2024-01-03", SignalType.SELL),
        ]
        result = engine.run(data, signals, 100000.0, commission_rate=0.0)
        assert result.total_return < 0
        assert len(result.trade_records) == 1
        assert result.trade_records[0].return_rate < 0

    def test_trade_record_dates(self, engine):
        """验证交易记录的日期正确"""
        data = _make_data([10.0, 11.0, 12.0])
        signals = [
            _make_signal("2024-01-01", SignalType.BUY),
            _make_signal("2024-01-03", SignalType.SELL),
        ]
        result = engine.run(data, signals, 100000.0, commission_rate=0.0)
        assert result.trade_records[0].buy_date == "2024-01-01"
        assert result.trade_records[0].sell_date == "2024-01-03"


class TestCommission:
    """测试手续费计算（需求 7.2）"""

    def test_commission_reduces_return(self, engine):
        """有手续费时收益率低于无手续费"""
        data = _make_data([10.0, 10.0, 12.0, 12.0])
        signals = [
            _make_signal("2024-01-01", SignalType.BUY),
            _make_signal("2024-01-03", SignalType.SELL),
        ]
        result_no_fee = engine.run(data, signals, 100000.0, commission_rate=0.0)
        result_with_fee = engine.run(data, signals, 100000.0, commission_rate=0.001)
        assert result_with_fee.total_return < result_no_fee.total_return

    def test_zero_commission(self, engine):
        """零手续费时，买卖价差即为收益"""
        data = _make_data([10.0, 10.0, 20.0, 20.0])
        signals = [
            _make_signal("2024-01-01", SignalType.BUY),
            _make_signal("2024-01-03", SignalType.SELL),
        ]
        result = engine.run(data, signals, 100000.0, commission_rate=0.0)
        # 买入10元 * 10000股 = 100000, 卖出20元 * 10000股 = 200000
        # 总收益率 = (200000 - 100000) / 100000 = 1.0
        assert abs(result.total_return - 1.0) < 1e-9


class TestMinimumTradeUnit:
    """测试100股最小交易单位（需求 7.8）"""

    def test_shares_multiple_of_100(self, engine):
        """交易股数必须是100的整数倍"""
        data = _make_data([10.0, 10.0, 12.0, 12.0])
        signals = [
            _make_signal("2024-01-01", SignalType.BUY),
            _make_signal("2024-01-03", SignalType.SELL),
        ]
        result = engine.run(data, signals, 100000.0)
        for tr in result.trade_records:
            assert tr.shares >= 100
            assert tr.shares % 100 == 0

    def test_insufficient_funds_for_one_lot(self, engine):
        """资金不足以买入1手（100股）时不交易"""
        data = _make_data([1000.0, 1000.0, 1200.0, 1200.0])
        signals = [
            _make_signal("2024-01-01", SignalType.BUY),
            _make_signal("2024-01-03", SignalType.SELL),
        ]
        # 初始资金只有5000，股价1000，100股需要100000
        result = engine.run(data, signals, 5000.0)
        assert len(result.trade_records) == 0


class TestEquityCurve:
    """测试资金曲线（需求 7.5）"""

    def test_equity_curve_length_matches_data(self, engine):
        data = _make_data([10.0, 11.0, 12.0, 13.0, 14.0])
        signals = [
            _make_signal("2024-01-01", SignalType.BUY),
            _make_signal("2024-01-05", SignalType.SELL),
        ]
        result = engine.run(data, signals, 100000.0)
        assert len(result.equity_curve) == len(data)

    def test_equity_curve_first_point(self, engine):
        """资金曲线第一个点应等于初始资金（买入前）或买入后的资产"""
        data = _make_data([10.0, 11.0, 12.0])
        result = engine.run(data, [], 100000.0)
        assert result.equity_curve[0].equity == 100000.0

    def test_equity_curve_dates_match_data(self, engine):
        data = _make_data([10.0, 11.0, 12.0])
        signals = [
            _make_signal("2024-01-01", SignalType.BUY),
            _make_signal("2024-01-03", SignalType.SELL),
        ]
        result = engine.run(data, signals, 100000.0)
        for i, point in enumerate(result.equity_curve):
            assert point.date == data[i].date


class TestPerformanceMetrics:
    """测试绩效指标计算（需求 7.3）"""

    def test_total_return_calculation(self, engine):
        """总收益率 = (最终资产 - 初始资金) / 初始资金"""
        data = _make_data([10.0, 10.0, 20.0, 20.0])
        signals = [
            _make_signal("2024-01-01", SignalType.BUY),
            _make_signal("2024-01-03", SignalType.SELL),
        ]
        result = engine.run(data, signals, 100000.0, commission_rate=0.0)
        expected_final = result.equity_curve[-1].equity
        expected_return = (expected_final - 100000.0) / 100000.0
        assert abs(result.total_return - expected_return) < 1e-9

    def test_win_rate_all_wins(self, engine):
        """全部盈利交易，胜率应为1.0"""
        data = _make_data([10.0, 10.0, 20.0, 20.0, 10.0, 10.0, 20.0, 20.0])
        signals = [
            _make_signal("2024-01-01", SignalType.BUY),
            _make_signal("2024-01-03", SignalType.SELL),
            _make_signal("2024-01-05", SignalType.BUY),
            _make_signal("2024-01-07", SignalType.SELL),
        ]
        result = engine.run(data, signals, 100000.0, commission_rate=0.0)
        assert result.win_rate == 1.0

    def test_win_rate_all_losses(self, engine):
        """全部亏损交易，胜率应为0.0"""
        data = _make_data([20.0, 20.0, 10.0, 10.0, 20.0, 20.0, 10.0, 10.0])
        signals = [
            _make_signal("2024-01-01", SignalType.BUY),
            _make_signal("2024-01-03", SignalType.SELL),
            _make_signal("2024-01-05", SignalType.BUY),
            _make_signal("2024-01-07", SignalType.SELL),
        ]
        result = engine.run(data, signals, 100000.0, commission_rate=0.0)
        assert result.win_rate == 0.0

    def test_max_drawdown_no_decline(self, engine):
        """价格持续上涨，最大回撤应为0"""
        data = _make_data([10.0, 11.0, 12.0, 13.0])
        result = engine.run(data, [], 100000.0)
        assert result.max_drawdown == 0.0


class TestSignalHandling:
    """测试信号处理逻辑"""

    def test_duplicate_buy_signals_ignored(self, engine):
        """连续买入信号，只执行第一个"""
        data = _make_data([10.0, 10.0, 10.0, 12.0])
        signals = [
            _make_signal("2024-01-01", SignalType.BUY),
            _make_signal("2024-01-02", SignalType.BUY),  # 已持仓，忽略
            _make_signal("2024-01-04", SignalType.SELL),
        ]
        result = engine.run(data, signals, 100000.0)
        assert len(result.trade_records) == 1

    def test_sell_without_holding_ignored(self, engine):
        """未持仓时的卖出信号被忽略"""
        data = _make_data([10.0, 12.0, 10.0])
        signals = [
            _make_signal("2024-01-01", SignalType.SELL),  # 未持仓，忽略
            _make_signal("2024-01-02", SignalType.BUY),
            _make_signal("2024-01-03", SignalType.SELL),
        ]
        result = engine.run(data, signals, 100000.0)
        assert len(result.trade_records) == 1
        assert result.trade_records[0].buy_date == "2024-01-02"

    def test_signal_date_not_in_data_ignored(self, engine):
        """信号日期不在数据中时被忽略"""
        data = _make_data([10.0, 12.0])
        signals = [
            _make_signal("2024-01-01", SignalType.BUY),
            _make_signal("2099-12-31", SignalType.SELL),  # 不在数据中
        ]
        result = engine.run(data, signals, 100000.0)
        assert len(result.trade_records) == 0
