"""
KDJ 策略单元测试。
测试 KDJ 指标计算、超买超卖信号生成、参数校验、数据不足场景。
需求: 6.1-6.5
"""

import math
import pytest

from backend.models.schemas import DailyOHLCV, SignalType
from backend.strategies.kdj import KDJStrategy, compute_kdj


def make_ohlcv(
    closes: list[float],
    highs: list[float] | None = None,
    lows: list[float] | None = None,
) -> list[DailyOHLCV]:
    """根据价格列表生成测试用 DailyOHLCV 数据。"""
    if highs is None:
        highs = closes
    if lows is None:
        lows = closes
    return [
        DailyOHLCV(
            date=f"2024-{(i // 28) + 1:02d}-{(i % 28) + 1:02d}",
            open=closes[i],
            close=closes[i],
            high=highs[i],
            low=lows[i],
            volume=1000.0,
        )
        for i in range(len(closes))
    ]


class TestComputeKDJ:
    """测试 KDJ 指标计算。"""

    def test_basic_kdj(self):
        """基本 KDJ 计算：前 period-1 个为 NaN，之后有有效值。"""
        highs = [12.0, 14.0, 13.0, 15.0, 14.0]
        lows = [8.0, 9.0, 7.0, 10.0, 9.0]
        closes = [10.0, 12.0, 9.0, 14.0, 11.0]
        k_vals, d_vals, j_vals = compute_kdj(highs, lows, closes, 3)
        assert len(k_vals) == 5
        # 前2个应为 NaN
        assert math.isnan(k_vals[0])
        assert math.isnan(k_vals[1])
        assert math.isnan(d_vals[0])
        assert math.isnan(d_vals[1])
        # 第3个开始有有效值
        assert not math.isnan(k_vals[2])
        assert not math.isnan(d_vals[2])
        assert not math.isnan(j_vals[2])

    def test_kdj_first_value(self):
        """验证第一个有效 KDJ 值的计算。"""
        # period=3, 数据: highs=[10,20,30], lows=[5,10,15], closes=[8,15,25]
        highs = [10.0, 20.0, 30.0]
        lows = [5.0, 10.0, 15.0]
        closes = [8.0, 15.0, 25.0]
        k_vals, d_vals, j_vals = compute_kdj(highs, lows, closes, 3)
        # 第3天: highest_high=30, lowest_low=5, RSV=(25-5)/(30-5)*100=80
        # K = 2/3*50 + 1/3*80 = 33.33 + 26.67 = 60.0
        # D = 2/3*50 + 1/3*60 = 33.33 + 20.0 = 53.33
        # J = 3*60 - 2*53.33 = 180 - 106.67 = 73.33
        assert k_vals[2] == pytest.approx(60.0, abs=0.01)
        assert d_vals[2] == pytest.approx(53.33, abs=0.01)
        assert j_vals[2] == pytest.approx(73.33, abs=0.01)

    def test_kdj_flat_prices(self):
        """价格完全平坦时，RSV=50，K/D 趋向 50。"""
        n = 20
        highs = [50.0] * n
        lows = [50.0] * n
        closes = [50.0] * n
        k_vals, d_vals, j_vals = compute_kdj(highs, lows, closes, 9)
        # 所有有效 K/D 值应趋向 50
        for i in range(8, n):
            assert k_vals[i] == pytest.approx(50.0, abs=0.1)
            assert d_vals[i] == pytest.approx(50.0, abs=0.1)

    def test_kdj_insufficient_data(self):
        """数据量不足周期时，全部返回 NaN。"""
        highs = [10.0, 20.0]
        lows = [5.0, 10.0]
        closes = [8.0, 15.0]
        k_vals, d_vals, j_vals = compute_kdj(highs, lows, closes, 5)
        assert len(k_vals) == 2
        assert all(math.isnan(v) for v in k_vals)
        assert all(math.isnan(v) for v in d_vals)
        assert all(math.isnan(v) for v in j_vals)

    def test_kdj_j_can_exceed_range(self):
        """J 值可以超出 0-100 范围。"""
        # 构造极端价格使 RSV 接近 100，K 快速上升
        highs = [100.0] * 5
        lows = [0.0] * 5
        closes = [99.0] * 5  # 收盘价接近最高价
        k_vals, d_vals, j_vals = compute_kdj(highs, lows, closes, 2)
        # J = 3K - 2D，当 K 远大于 D 时 J 可以超过 100
        has_j_above_100 = any(
            not math.isnan(j) and j > 100 for j in j_vals
        )
        # 至少在后面几个点 J 应该超过 100
        assert has_j_above_100


class TestKDJStrategyMetadata:
    """测试策略元数据。"""

    def setup_method(self):
        self.strategy = KDJStrategy()

    def test_name(self):
        assert self.strategy.name() == "kdj"

    def test_description(self):
        desc = self.strategy.description()
        assert "KDJ" in desc

    def test_param_definitions(self):
        params = self.strategy.param_definitions()
        assert len(params) == 1
        assert params[0].name == "period"
        assert params[0].default == 9


class TestKDJValidateParams:
    """测试参数校验。"""

    def setup_method(self):
        self.strategy = KDJStrategy()

    def test_valid_params(self):
        """合法参数不应抛出异常。"""
        self.strategy.validate_params({"period": 9})

    def test_period_2_valid(self):
        """周期为 2 是合法的最小值。"""
        self.strategy.validate_params({"period": 2})

    def test_period_1_raises(self):
        """周期 < 2 应抛出 ValueError。"""
        with pytest.raises(ValueError):
            self.strategy.validate_params({"period": 1})

    def test_period_0_raises(self):
        with pytest.raises(ValueError):
            self.strategy.validate_params({"period": 0})

    def test_period_negative_raises(self):
        with pytest.raises(ValueError):
            self.strategy.validate_params({"period": -5})

    def test_default_params_valid(self):
        """使用默认参数不应抛出异常。"""
        self.strategy.validate_params({})


class TestKDJGenerateSignals:
    """测试信号生成逻辑。"""

    def setup_method(self):
        self.strategy = KDJStrategy()

    def test_insufficient_data(self):
        """数据量不足周期时，不产生信号。"""
        data = make_ohlcv([10.0] * 5)
        signals = self.strategy.generate_signals(data, {"period": 9})
        assert signals == []

    def test_flat_prices_no_signals(self):
        """价格完全平坦时，K/D 趋向 50，不在超买超卖区，不产生信号。"""
        data = make_ohlcv([50.0] * 30)
        signals = self.strategy.generate_signals(data, {"period": 9})
        assert signals == []

    def test_oversold_golden_cross_buy_signal(self):
        """测试超卖区金叉买入信号：价格先大幅下跌使 K 进入超卖区，然后反弹。"""
        # 构造价格序列：先在高位，然后大幅下跌使 K 值降到 20 以下，再反弹触发金叉
        n = 40
        highs = []
        lows = []
        closes = []
        # 前 20 天：价格从 100 逐步下跌到接近底部
        for i in range(20):
            h = 100.0 - i * 4.0
            l = h - 5.0
            c = l + 1.0  # 收盘价接近最低价，使 RSV 很低
            highs.append(h)
            lows.append(l)
            closes.append(c)
        # 后 20 天：价格在底部小幅反弹
        for i in range(20):
            base = 25.0
            h = base + 3.0 + i * 0.5
            l = base - 2.0
            c = base + i * 0.3  # 收盘价逐步上升
            highs.append(h)
            lows.append(l)
            closes.append(c)

        data = make_ohlcv(closes, highs, lows)
        signals = self.strategy.generate_signals(data, {"period": 9})
        buy_signals = [s for s in signals if s.signal_type == SignalType.BUY]
        # 在超卖区反弹时应产生买入信号
        assert len(buy_signals) >= 1

    def test_overbought_death_cross_sell_signal(self):
        """测试超买区死叉卖出信号：价格先大幅上涨使 K 进入超买区，然后回落。"""
        n = 40
        highs = []
        lows = []
        closes = []
        # 前 20 天：价格从低位逐步上涨
        for i in range(20):
            h = 10.0 + i * 4.0 + 5.0
            l = 10.0 + i * 4.0
            c = h - 1.0  # 收盘价接近最高价，使 RSV 很高
            highs.append(h)
            lows.append(l)
            closes.append(c)
        # 后 20 天：价格在高位回落
        for i in range(20):
            base = 85.0
            h = base + 2.0
            l = base - 3.0 - i * 0.5
            c = base - i * 0.3  # 收盘价逐步下降
            highs.append(h)
            lows.append(l)
            closes.append(c)

        data = make_ohlcv(closes, highs, lows)
        signals = self.strategy.generate_signals(data, {"period": 9})
        sell_signals = [s for s in signals if s.signal_type == SignalType.SELL]
        # 在超买区回落时应产生卖出信号
        assert len(sell_signals) >= 1

    def test_no_signal_in_neutral_zone(self):
        """K/D 交叉发生在中性区域（20-80）时不产生信号。"""
        # 构造价格在中间区域波动，K 值在 30-70 之间
        n = 30
        closes = [50.0 + (i % 5) * 2.0 - 4.0 for i in range(n)]
        highs = [c + 3.0 for c in closes]
        lows = [c - 3.0 for c in closes]
        data = make_ohlcv(closes, highs, lows)
        signals = self.strategy.generate_signals(data, {"period": 9})
        # 中性区域的交叉不应产生信号
        assert signals == []

    def test_uses_default_params(self):
        """使用默认参数（period=9）时正常工作，不抛出异常。"""
        n = 40
        highs = []
        lows = []
        closes = []
        for i in range(20):
            h = 100.0 - i * 4.0
            l = h - 5.0
            c = l + 1.0
            highs.append(h)
            lows.append(l)
            closes.append(c)
        for i in range(20):
            base = 25.0
            h = base + 3.0 + i * 0.5
            l = base - 2.0
            c = base + i * 0.3
            highs.append(h)
            lows.append(l)
            closes.append(c)

        data = make_ohlcv(closes, highs, lows)
        # 使用空参数字典，应使用默认 period=9
        signals = self.strategy.generate_signals(data, {})
        # 不应抛出异常，且可能产生信号
        assert isinstance(signals, list)
