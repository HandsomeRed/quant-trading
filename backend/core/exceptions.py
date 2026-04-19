"""自定义异常类定义

用于量化交易系统中各模块的错误处理。
"""


class DataFetchError(Exception):
    """数据获取失败

    当 Data_Adapter 从外部数据源（如 AKShare）获取数据失败时抛出。
    """
    pass


class StrategyValidationError(ValueError):
    """策略参数校验失败

    当用户提供的策略参数不合法时抛出，例如：
    - MA 策略短期均线天数 >= 长期均线天数
    - MACD 策略快线周期 >= 慢线周期
    - KDJ 策略计算周期 < 2
    """
    pass


class NoDataError(Exception):
    """本地无数据

    当回测引擎需要的股票数据在本地数据库中不存在时抛出。
    """
    pass
