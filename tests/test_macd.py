"""
MACD 策略单元测试。
测试 EMA 计算、DIF/DEA 交叉信号生成、参数校验、数据不足场景。
需求: 5.1-5.5
"""

import math
import pytest

from backend.models.schemas import DailyOHLCV, SignalType
from backend.strategies.macd import MACDStrategy, compute_ema


def make_ohlcv(prices: list[float]) -> list[DailyOHLCV]:
    """根据收盘价列表生成测试用 DailyOHLCV 数据。"""
    return [
        DailyOHLCV(
            date=f"2024-{(i // 28) + 1:02d}-{(i % 28) + 1:02d}",
            open=p,
            close=p,
            high=p,
            low=p,
            volume=1000.0,
        )
        for i, p in enumerate(prices)
    ]


class TestComputeEMA:
    """测试指数移动平均线计算。"""

    def test_basic_ema(self):
        """基本 EMA 计算：前 period-1 个为 NaN，第 period 个为 SMA。"""
        prices = [1.0, 2.0, 3.0, 4.0, 5.0]
        result = compute_ema(prices, 3)
        assert len(result) == 5
        # 前2个应为 NaN
        assert math.isnan(result[0])
        assert math.isnan(result[1])
        # 第3个 = SMA(1,2,3) = 2.0
        assert result[2] == pytest.approx(2.0)
        # 第4个 = 4 * (2/4) + 2.0 * (2/4) = 2.0 + 1.0 = 3.0
        k = 2.0 / (3 + 1)
        expected_4 = 4.0 * k + 2.0 * (1 - k)
        assert result[3] == pytest.approx(expected_4)

    def test_ema_period_equals_length(self):
        prices = [10.0, 20.0, 30.0]
        result = compute_ema(prices, 3)
        assert math.isnan(result[0])
        assert math.isnan(result[1])
        assert result[2] == pytest.approx(20.0)

    def test_ema_insufficient_data(self):
        """数据量不足周期时，全部返回 NaN。"""
        prices = [1.0, 2.0]
        result = compute_ema(prices, 5)
        assert len(result) == 2
        assert all(math.isnan(v) for v in result)

    def test_empty_values(self):
        assert compute_ema([], 5) == []

    def test_ema_period_1(self):
        """周期为1时，EMA 等于原始值。"""
        prices = [10.0, 20.0, 30.0]
        result = compute_ema(prices, 1)
        assert result == [10.0, 20.0, 30.0]


class TestMACDStrategyMetadata:
    """测试策略元数据。"""

    def setup_method(self):
        self.strategy = MACDStrategy()

    def test_name(self):
        assert self.strategy.name() == "macd"

    def test_description(self):
        desc = self.strategy.description()
        assert "MACD" in desc

    def test_param_definitions(self):
        params = self.strategy.param_definitions()
        assert len(params) == 3
        names = [p.name for p in params]
        assert "fast_period" in names
        assert "slow_period" in names
        assert "signal_period" in names
        # 检查默认值
        fast = next(p for p in params if p.name == "fast_period")
        slow = next(p for p in params if p.name == "slow_period")
        signal = next(p for p in params if p.name == "signal_period")
        assert fast.default == 12
        assert slow.default == 26
        assert signal.default == 9


class TestMACDValidateParams:
    """测试参数校验。"""

    def setup_method(self):
        self.strategy = MACDStrategy()

    def test_valid_params(self):
        # 不应抛出异常
        self.strategy.validate_params(
            {"fast_period": 12, "slow_period": 26, "signal_period": 9}
        )

    def test_fast_equals_slow_raises(self):
        with pytest.raises(ValueError):
            self.strategy.validate_params(
                {"fast_period": 12, "slow_period": 12, "signal_period": 9}
            )

    def test_fast_greater_than_slow_raises(self):
        with pytest.raises(ValueError):
            self.strategy.validate_params(
                {"fast_period": 26, "slow_period": 12, "signal_period": 9}
            )

    def test_default_params_valid(self):
        # 使用默认参数不应抛出异常
        self.strategy.validate_params({})


class TestMACDGenerateSignals:
    """测试信号生成逻辑。"""

    def setup_method(self):
        self.strategy = MACDStrategy()

    def test_insufficient_data(self):
        """数据量不足慢线周期时，不产生信号。"""
        data = make_ohlcv([10.0] * 10)
        signals = self.strategy.generate_signals(
            data, {"fast_period": 5, "slow_period": 15, "signal_period": 5}
        )
        assert signals == []

    def test_flat_prices_no_signals(self):
        """价格完全平坦时，DIF 始终为 0，DEA 也为 0，不产生交叉信号。"""
        data = make_ohlcv([50.0] * 60)
        signals = self.strategy.generate_signals(
            data, {"fast_period": 12, "slow_period": 26, "signal_period": 9}
        )
        assert signals == []

    def test_golden_cross(self):
        """测试金叉信号：价格从低位快速上涨，DIF 上穿 DEA。"""
        # 先低后高的价格序列，使 DIF 从负转正并上穿 DEA
        prices = [10.0] * 40 + [50.0] * 20
        data = make_ohlcv(prices)
        signals = self.strategy.generate_signals(
            data, {"fast_period": 5, "slow_period": 15, "signal_period": 5}
        )
        buy_signals = [s for s in signals if s.signal_type == SignalType.BUY]
        assert len(buy_signals) > 0

    def test_death_cross(self):
        """测试死叉信号：价格从高位快速下跌，DIF 下穿 DEA。"""
        prices = [50.0] * 40 + [10.0] * 20
        data = make_ohlcv(prices)
        signals = self.strategy.generate_signals(
            data, {"fast_period": 5, "slow_period": 15, "signal_period": 5}
        )
        sell_signals = [s for s in signals if s.signal_type == SignalType.SELL]
        assert len(sell_signals) > 0

    def test_golden_then_death_cross(self):
        """测试先金叉后死叉的完整周期。"""
        prices = [10.0] * 30 + [50.0] * 30 + [10.0] * 30
        data = make_ohlcv(prices)
        signals = self.strategy.generate_signals(
            data, {"fast_period": 5, "slow_period": 15, "signal_period": 5}
        )
        buy_signals = [s for s in signals if s.signal_type == SignalType.BUY]
        sell_signals = [s for s in signals if s.signal_type == SignalType.SELL]
        assert len(buy_signals) >= 1
        assert len(sell_signals) >= 1

    def test_uses_default_params(self):
        """使用默认参数（fast=12, slow=26, signal=9）时正常工作。"""
        prices = [10.0] * 40 + [50.0] * 30
        data = make_ohlcv(prices)
        signals = self.strategy.generate_signals(data, {})
        buy_signals = [s for s in signals if s.signal_type == SignalType.BUY]
        assert len(buy_signals) >= 1
