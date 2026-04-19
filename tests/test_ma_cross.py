"""
均线交叉策略单元测试。
测试金叉/死叉信号生成、参数校验、数据不足场景。
需求: 4.1-4.5
"""

import pytest

from backend.models.schemas import DailyOHLCV, SignalType
from backend.strategies.ma_cross import MACrossStrategy, compute_sma


def make_ohlcv(prices: list[float]) -> list[DailyOHLCV]:
    """根据收盘价列表生成测试用 DailyOHLCV 数据。"""
    return [
        DailyOHLCV(
            date=f"2024-01-{i + 1:02d}",
            open=p,
            close=p,
            high=p,
            low=p,
            volume=1000.0,
        )
        for i, p in enumerate(prices)
    ]


class TestComputeSMA:
    """测试简单移动平均线计算。"""

    def test_basic_sma(self):
        prices = [1.0, 2.0, 3.0, 4.0, 5.0]
        result = compute_sma(prices, 3)
        assert len(result) == 5
        # 前2个应为 NaN
        assert result[0] != result[0]
        assert result[1] != result[1]
        # SMA(3) for [1,2,3] = 2.0, [2,3,4] = 3.0, [3,4,5] = 4.0
        assert result[2] == pytest.approx(2.0)
        assert result[3] == pytest.approx(3.0)
        assert result[4] == pytest.approx(4.0)

    def test_sma_period_1(self):
        prices = [10.0, 20.0, 30.0]
        result = compute_sma(prices, 1)
        assert result == [10.0, 20.0, 30.0]

    def test_sma_period_equals_length(self):
        prices = [1.0, 2.0, 3.0]
        result = compute_sma(prices, 3)
        assert result[0] != result[0]  # NaN
        assert result[1] != result[1]  # NaN
        assert result[2] == pytest.approx(2.0)

    def test_empty_prices(self):
        assert compute_sma([], 5) == []


class TestMACrossStrategyMetadata:
    """测试策略元数据。"""

    def setup_method(self):
        self.strategy = MACrossStrategy()

    def test_name(self):
        assert self.strategy.name() == "ma_cross"

    def test_description(self):
        desc = self.strategy.description()
        assert "均线" in desc

    def test_param_definitions(self):
        params = self.strategy.param_definitions()
        assert len(params) == 2
        names = [p.name for p in params]
        assert "short_period" in names
        assert "long_period" in names
        # 检查默认值
        short_param = next(p for p in params if p.name == "short_period")
        long_param = next(p for p in params if p.name == "long_period")
        assert short_param.default == 5
        assert long_param.default == 20


class TestMACrossValidateParams:
    """测试参数校验。"""

    def setup_method(self):
        self.strategy = MACrossStrategy()

    def test_valid_params(self):
        # 不应抛出异常
        self.strategy.validate_params({"short_period": 5, "long_period": 20})

    def test_short_equals_long_raises(self):
        with pytest.raises(ValueError):
            self.strategy.validate_params({"short_period": 10, "long_period": 10})

    def test_short_greater_than_long_raises(self):
        with pytest.raises(ValueError):
            self.strategy.validate_params({"short_period": 20, "long_period": 5})

    def test_default_params_valid(self):
        # 使用默认参数不应抛出异常
        self.strategy.validate_params({})


class TestMACrossGenerateSignals:
    """测试信号生成逻辑。"""

    def setup_method(self):
        self.strategy = MACrossStrategy()

    def test_insufficient_data(self):
        """数据量不足长期均线周期时，不产生信号。"""
        data = make_ohlcv([10.0] * 5)
        signals = self.strategy.generate_signals(
            data, {"short_period": 3, "long_period": 10}
        )
        assert signals == []

    def test_flat_prices_no_signals(self):
        """价格完全平坦时，均线重合，不产生交叉信号。"""
        data = make_ohlcv([50.0] * 30)
        signals = self.strategy.generate_signals(
            data, {"short_period": 5, "long_period": 20}
        )
        assert signals == []

    def test_golden_cross(self):
        """测试金叉信号：价格从低位快速上涨，短期均线上穿长期均线。"""
        # 构造先低后高的价格序列，使短期均线从下方穿越长期均线
        # 前20天低价，后10天高价
        prices = [10.0] * 20 + [50.0] * 10
        data = make_ohlcv(prices)
        signals = self.strategy.generate_signals(
            data, {"short_period": 3, "long_period": 10}
        )
        buy_signals = [s for s in signals if s.signal_type == SignalType.BUY]
        assert len(buy_signals) > 0

    def test_death_cross(self):
        """测试死叉信号：价格从高位快速下跌，短期均线下穿长期均线。"""
        # 前20天高价，后10天低价
        prices = [50.0] * 20 + [10.0] * 10
        data = make_ohlcv(prices)
        signals = self.strategy.generate_signals(
            data, {"short_period": 3, "long_period": 10}
        )
        sell_signals = [s for s in signals if s.signal_type == SignalType.SELL]
        assert len(sell_signals) > 0

    def test_golden_then_death_cross(self):
        """测试先金叉后死叉的完整周期。"""
        # 低 → 高 → 低 的价格序列
        prices = [10.0] * 15 + [50.0] * 15 + [10.0] * 15
        data = make_ohlcv(prices)
        signals = self.strategy.generate_signals(
            data, {"short_period": 3, "long_period": 10}
        )
        buy_signals = [s for s in signals if s.signal_type == SignalType.BUY]
        sell_signals = [s for s in signals if s.signal_type == SignalType.SELL]
        assert len(buy_signals) >= 1
        assert len(sell_signals) >= 1

    def test_uses_default_params(self):
        """使用默认参数（short=5, long=20）时正常工作。"""
        prices = [10.0] * 25 + [50.0] * 10
        data = make_ohlcv(prices)
        signals = self.strategy.generate_signals(data, {})
        # 应该能产生至少一个金叉信号
        buy_signals = [s for s in signals if s.signal_type == SignalType.BUY]
        assert len(buy_signals) >= 1
