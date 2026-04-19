"""异常类单元测试"""

import pytest
from backend.core.exceptions import DataFetchError, StrategyValidationError, NoDataError


class TestDataFetchError:
    def test_inherits_from_exception(self):
        assert issubclass(DataFetchError, Exception)

    def test_raise_and_catch(self):
        with pytest.raises(DataFetchError, match="连接超时"):
            raise DataFetchError("连接超时")

    def test_catch_as_exception(self):
        with pytest.raises(Exception):
            raise DataFetchError("数据源不可用")


class TestStrategyValidationError:
    def test_inherits_from_value_error(self):
        assert issubclass(StrategyValidationError, ValueError)

    def test_raise_and_catch(self):
        with pytest.raises(StrategyValidationError, match="短期均线天数必须小于长期"):
            raise StrategyValidationError("短期均线天数必须小于长期")

    def test_catch_as_value_error(self):
        with pytest.raises(ValueError):
            raise StrategyValidationError("参数不合法")


class TestNoDataError:
    def test_inherits_from_exception(self):
        assert issubclass(NoDataError, Exception)

    def test_raise_and_catch(self):
        with pytest.raises(NoDataError, match="本地无数据"):
            raise NoDataError("本地无数据")

    def test_catch_as_exception(self):
        with pytest.raises(Exception):
            raise NoDataError("请先获取数据")
