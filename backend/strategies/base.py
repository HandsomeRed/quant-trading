"""
策略抽象基类。
定义所有交易策略的统一接口，包括策略名称、描述、参数定义、参数校验和信号生成。
满足需求: 4（均线交叉策略）、5（MACD策略）、6（KDJ策略）
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any

from backend.models.schemas import DailyOHLCV, TradeSignal, StrategyParam


class Strategy(ABC):
    """策略抽象基类，所有交易策略必须继承此类并实现全部抽象方法。"""

    @abstractmethod
    def name(self) -> str:
        """策略标识名称（英文，用于注册和API调用）"""
        ...

    @abstractmethod
    def description(self) -> str:
        """策略中文描述"""
        ...

    @abstractmethod
    def param_definitions(self) -> List[StrategyParam]:
        """返回策略可配置参数定义列表"""
        ...

    @abstractmethod
    def validate_params(self, params: Dict[str, Any]) -> None:
        """
        校验参数合法性。

        Args:
            params: 用户传入的策略参数字典

        Raises:
            ValueError: 参数不合法时抛出，包含具体错误信息
        """
        ...

    @abstractmethod
    def generate_signals(self, data: List[DailyOHLCV], params: Dict[str, Any]) -> List[TradeSignal]:
        """
        根据历史数据和参数生成买卖信号。

        Args:
            data: 日K线数据列表，按日期升序排列
            params: 策略参数字典

        Returns:
            买卖信号列表
        """
        ...
