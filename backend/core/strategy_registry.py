"""
策略注册表（Strategy Registry）。

管理所有可用交易策略的注册与查找，为 API 层提供策略发现和获取能力。

满足需求: 10.1（策略选择下拉菜单）、11.4（获取可用策略列表 API）
"""

from typing import Dict, List

from backend.models.schemas import StrategyInfo
from backend.strategies.base import Strategy


class StrategyRegistry:
    """
    策略注册表，管理所有可用策略的注册与查找。

    使用方式：
        registry = create_default_registry()
        strategy = registry.get("ma_cross")
        all_strategies = registry.list_all()
    """

    def __init__(self) -> None:
        self._strategies: Dict[str, Strategy] = {}

    def register(self, strategy: Strategy) -> None:
        """
        注册一个策略实例。

        Args:
            strategy: 策略实例，通过 strategy.name() 作为注册键
        """
        self._strategies[strategy.name()] = strategy

    def get(self, name: str) -> Strategy:
        """
        按名称获取已注册的策略。

        Args:
            name: 策略标识名称

        Returns:
            对应的策略实例

        Raises:
            KeyError: 策略名称未注册时抛出
        """
        if name not in self._strategies:
            raise KeyError(f"策略 '{name}' 未注册")
        return self._strategies[name]

    def list_all(self) -> List[StrategyInfo]:
        """
        列出所有已注册策略的信息。

        Returns:
            策略信息列表，包含名称、显示名、描述和参数定义
        """
        return [
            StrategyInfo(
                name=s.name(),
                display_name=s.description().split("：")[0] if "：" in s.description() else s.name(),
                description=s.description(),
                params=s.param_definitions(),
            )
            for s in self._strategies.values()
        ]


def create_default_registry() -> StrategyRegistry:
    """
    创建并返回包含所有内置策略的默认注册表。

    内置策略：
        - MACrossStrategy（均线交叉策略）
        - MACDStrategy（MACD 策略）
        - KDJStrategy（KDJ 策略）
    """
    from backend.strategies.kdj import KDJStrategy
    from backend.strategies.macd import MACDStrategy
    from backend.strategies.ma_cross import MACrossStrategy

    registry = StrategyRegistry()
    registry.register(MACrossStrategy())
    registry.register(MACDStrategy())
    registry.register(KDJStrategy())
    return registry
