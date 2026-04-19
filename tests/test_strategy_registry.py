"""
策略注册表单元测试。

测试 StrategyRegistry 的注册、获取、列出功能，以及默认注册表的初始化。
"""

import pytest

from backend.core.strategy_registry import StrategyRegistry, create_default_registry
from backend.models.schemas import StrategyInfo
from backend.strategies.base import Strategy
from backend.strategies.kdj import KDJStrategy
from backend.strategies.macd import MACDStrategy
from backend.strategies.ma_cross import MACrossStrategy


class TestStrategyRegistry:
    """StrategyRegistry 基本功能测试。"""

    def test_register_and_get(self):
        """注册策略后可以通过名称获取。"""
        registry = StrategyRegistry()
        strategy = MACrossStrategy()
        registry.register(strategy)

        result = registry.get("ma_cross")
        assert result is strategy

    def test_get_not_found_raises_key_error(self):
        """获取未注册的策略应抛出 KeyError。"""
        registry = StrategyRegistry()
        with pytest.raises(KeyError, match="策略 'nonexistent' 未注册"):
            registry.get("nonexistent")

    def test_list_all_empty(self):
        """空注册表返回空列表。"""
        registry = StrategyRegistry()
        assert registry.list_all() == []

    def test_list_all_returns_strategy_info(self):
        """list_all 返回所有已注册策略的 StrategyInfo。"""
        registry = StrategyRegistry()
        registry.register(MACrossStrategy())
        registry.register(MACDStrategy())

        result = registry.list_all()
        assert len(result) == 2
        assert all(isinstance(info, StrategyInfo) for info in result)

        names = {info.name for info in result}
        assert names == {"ma_cross", "macd"}

    def test_list_all_contains_params(self):
        """list_all 返回的策略信息包含参数定义。"""
        registry = StrategyRegistry()
        registry.register(MACrossStrategy())

        result = registry.list_all()
        assert len(result) == 1
        info = result[0]
        assert info.name == "ma_cross"
        assert len(info.params) == 2
        param_names = {p.name for p in info.params}
        assert param_names == {"short_period", "long_period"}

    def test_register_overwrites_existing(self):
        """重复注册同名策略会覆盖旧的。"""
        registry = StrategyRegistry()
        strategy1 = MACrossStrategy()
        strategy2 = MACrossStrategy()
        registry.register(strategy1)
        registry.register(strategy2)

        assert registry.get("ma_cross") is strategy2
        assert len(registry.list_all()) == 1


class TestCreateDefaultRegistry:
    """默认注册表工厂函数测试。"""

    def test_contains_three_strategies(self):
        """默认注册表包含三个内置策略。"""
        registry = create_default_registry()
        strategies = registry.list_all()
        assert len(strategies) == 3

    def test_contains_ma_cross(self):
        """默认注册表包含均线交叉策略。"""
        registry = create_default_registry()
        strategy = registry.get("ma_cross")
        assert isinstance(strategy, MACrossStrategy)

    def test_contains_macd(self):
        """默认注册表包含 MACD 策略。"""
        registry = create_default_registry()
        strategy = registry.get("macd")
        assert isinstance(strategy, MACDStrategy)

    def test_contains_kdj(self):
        """默认注册表包含 KDJ 策略。"""
        registry = create_default_registry()
        strategy = registry.get("kdj")
        assert isinstance(strategy, KDJStrategy)

    def test_all_strategy_names(self):
        """默认注册表包含正确的策略名称集合。"""
        registry = create_default_registry()
        names = {info.name for info in registry.list_all()}
        assert names == {"ma_cross", "macd", "kdj"}

    def test_all_strategies_have_descriptions(self):
        """所有策略信息都包含非空描述。"""
        registry = create_default_registry()
        for info in registry.list_all():
            assert info.description
            assert info.display_name
