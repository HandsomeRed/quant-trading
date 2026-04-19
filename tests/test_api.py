"""API 集成测试

使用 FastAPI TestClient 测试所有 API 端点的正常响应、参数校验和错误响应。
覆盖需求: 11.1-11.6
"""

from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.api.backtest import router as backtest_router
from backend.api.stocks import router as stocks_router
from backend.core.exceptions import DataFetchError, NoDataError
from backend.models.schemas import (
    BacktestResult,
    DailyOHLCV,
    EquityPoint,
    SearchResult,
    StockInfo,
    StrategyInfo,
    StrategyParam,
    TradeRecord,
    TradeSignal,
    SignalType,
)


@pytest.fixture
def app():
    """Create a test FastAPI app with mocked dependencies."""
    test_app = FastAPI()
    test_app.include_router(stocks_router)
    test_app.include_router(backtest_router)

    test_app.state.data_manager = AsyncMock()
    test_app.state.strategy_registry = MagicMock()
    test_app.state.backtest_engine = MagicMock()

    return test_app


@pytest.fixture
def client(app):
    return TestClient(app)


# ============================================================
# Stock Search API Tests (GET /api/stocks/search)
# ============================================================

class TestStockSearch:
    """测试股票搜索 API 端点（需求 11.1）"""

    def test_search_returns_results(self, app, client):
        app.state.data_manager.search_stocks.return_value = SearchResult(
            stocks=[StockInfo(code="600519", name="贵州茅台")]
        )
        response = client.get("/api/stocks/search", params={"keyword": "茅台"})
        assert response.status_code == 200
        data = response.json()
        assert len(data["stocks"]) == 1
        assert data["stocks"][0]["code"] == "600519"

    def test_search_empty_results(self, app, client):
        app.state.data_manager.search_stocks.return_value = SearchResult(
            stocks=[], message="未找到匹配股票"
        )
        response = client.get("/api/stocks/search", params={"keyword": "不存在"})
        assert response.status_code == 200
        data = response.json()
        assert data["stocks"] == []
        assert data["message"] == "未找到匹配股票"

    def test_search_missing_keyword_returns_422(self, client):
        response = client.get("/api/stocks/search")
        assert response.status_code == 422

    def test_search_data_fetch_error_returns_502(self, app, client):
        app.state.data_manager.search_stocks.side_effect = DataFetchError("网络错误")
        response = client.get("/api/stocks/search", params={"keyword": "茅台"})
        assert response.status_code == 502
        assert "网络错误" in response.json()["detail"]


# ============================================================
# Daily Data API Tests (GET /api/stocks/{code}/daily)
# ============================================================

class TestDailyData:
    """测试K线数据 API 端点（需求 11.2）"""

    def test_get_daily_data_success(self, app, client):
        app.state.data_manager.get_daily_data.return_value = []
        app.state.data_manager.get_daily_data_range.return_value = [
            DailyOHLCV(date="2024-01-01", open=10.0, close=11.0, high=12.0, low=9.0, volume=1000.0)
        ]
        response = client.get("/api/stocks/600519/daily")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["date"] == "2024-01-01"

    def test_get_daily_data_with_date_range(self, app, client):
        app.state.data_manager.get_daily_data.return_value = []
        app.state.data_manager.get_daily_data_range.return_value = []
        response = client.get(
            "/api/stocks/600519/daily",
            params={"start_date": "2024-01-01", "end_date": "2024-06-30"},
        )
        assert response.status_code == 200

    def test_get_daily_data_fetch_error_returns_502(self, app, client):
        app.state.data_manager.get_daily_data.side_effect = DataFetchError("数据源不可用")
        response = client.get("/api/stocks/600519/daily")
        assert response.status_code == 502
        assert "数据源不可用" in response.json()["detail"]


# ============================================================
# Strategy List API Tests (GET /api/strategies)
# ============================================================

class TestStrategyList:
    """测试策略列表 API 端点（需求 11.4）"""

    def test_list_strategies_success(self, app, client):
        app.state.strategy_registry.list_all.return_value = [
            StrategyInfo(
                name="ma_cross",
                display_name="均线交叉",
                description="均线交叉策略",
                params=[
                    StrategyParam(
                        name="short_period", label="短期均线", type="int",
                        default=5, description="短期均线天数",
                    )
                ],
            )
        ]
        response = client.get("/api/strategies")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["name"] == "ma_cross"

    def test_list_strategies_empty(self, app, client):
        app.state.strategy_registry.list_all.return_value = []
        response = client.get("/api/strategies")
        assert response.status_code == 200
        assert response.json() == []


# ============================================================
# Backtest Run API Tests (POST /api/backtest/run)
# ============================================================

class TestBacktestRun:
    """测试回测执行 API 端点（需求 11.3, 11.5）"""

    VALID_PAYLOAD = {
        "stock_code": "600519",
        "strategy_name": "ma_cross",
        "strategy_params": {"short_period": 5, "long_period": 20},
        "start_date": "2023-01-01",
        "end_date": "2023-12-31",
        "initial_capital": 100000.0,
    }

    def _setup_successful_backtest(self, app):
        """Configure mocks for a successful backtest."""
        mock_strategy = MagicMock()
        mock_strategy.validate_params.return_value = None
        mock_strategy.generate_signals.return_value = [
            TradeSignal(date="2023-03-01", signal_type=SignalType.BUY),
            TradeSignal(date="2023-06-01", signal_type=SignalType.SELL),
        ]
        app.state.strategy_registry.get.return_value = mock_strategy

        app.state.data_manager.get_daily_data_range.return_value = [
            DailyOHLCV(date="2023-03-01", open=10.0, close=10.0, high=10.0, low=10.0, volume=1000.0),
            DailyOHLCV(date="2023-06-01", open=12.0, close=12.0, high=12.0, low=12.0, volume=1000.0),
        ]

        app.state.backtest_engine.run.return_value = BacktestResult(
            total_return=0.2,
            annual_return=0.25,
            max_drawdown=0.05,
            win_rate=1.0,
            profit_loss_ratio=2.0,
            trade_records=[
                TradeRecord(
                    buy_date="2023-03-01", buy_price=10.0,
                    sell_date="2023-06-01", sell_price=12.0,
                    shares=100, return_rate=0.2,
                )
            ],
            equity_curve=[
                EquityPoint(date="2023-03-01", equity=100000.0),
                EquityPoint(date="2023-06-01", equity=120000.0),
            ],
            signals=[
                TradeSignal(date="2023-03-01", signal_type=SignalType.BUY),
                TradeSignal(date="2023-06-01", signal_type=SignalType.SELL),
            ],
        )

    def test_run_backtest_success(self, app, client):
        self._setup_successful_backtest(app)
        response = client.post("/api/backtest/run", json=self.VALID_PAYLOAD)
        assert response.status_code == 200
        data = response.json()
        assert data["total_return"] == 0.2
        assert len(data["trade_records"]) == 1

    def test_run_backtest_missing_stock_code_returns_422(self, client):
        payload = {k: v for k, v in self.VALID_PAYLOAD.items() if k != "stock_code"}
        response = client.post("/api/backtest/run", json=payload)
        assert response.status_code == 422

    def test_run_backtest_missing_strategy_name_returns_422(self, client):
        payload = {k: v for k, v in self.VALID_PAYLOAD.items() if k != "strategy_name"}
        response = client.post("/api/backtest/run", json=payload)
        assert response.status_code == 422

    def test_run_backtest_missing_initial_capital_returns_422(self, client):
        payload = {k: v for k, v in self.VALID_PAYLOAD.items() if k != "initial_capital"}
        response = client.post("/api/backtest/run", json=payload)
        assert response.status_code == 422

    def test_run_backtest_empty_body_returns_422(self, client):
        response = client.post("/api/backtest/run", json={})
        assert response.status_code == 422

    def test_run_backtest_strategy_not_found_returns_422(self, app, client):
        app.state.strategy_registry.get.side_effect = KeyError("策略 'unknown' 未注册")
        response = client.post("/api/backtest/run", json=self.VALID_PAYLOAD)
        assert response.status_code == 422

    def test_run_backtest_invalid_params_returns_422(self, app, client):
        mock_strategy = MagicMock()
        mock_strategy.validate_params.side_effect = ValueError("短期均线天数必须小于长期均线天数")
        app.state.strategy_registry.get.return_value = mock_strategy
        response = client.post("/api/backtest/run", json=self.VALID_PAYLOAD)
        assert response.status_code == 422
        assert "短期均线" in response.json()["detail"]

    def test_run_backtest_no_data_returns_404(self, app, client):
        mock_strategy = MagicMock()
        mock_strategy.validate_params.return_value = None
        app.state.strategy_registry.get.return_value = mock_strategy
        app.state.data_manager.get_daily_data_range.return_value = []
        response = client.post("/api/backtest/run", json=self.VALID_PAYLOAD)
        assert response.status_code == 404

    def test_run_backtest_data_fetch_error_returns_502(self, app, client):
        mock_strategy = MagicMock()
        mock_strategy.validate_params.return_value = None
        app.state.strategy_registry.get.return_value = mock_strategy
        app.state.data_manager.get_daily_data_range.side_effect = DataFetchError("数据源不可用")
        response = client.post("/api/backtest/run", json=self.VALID_PAYLOAD)
        assert response.status_code == 502

    def test_run_backtest_with_default_commission_rate(self, app, client):
        """commission_rate is optional with default 0.0005."""
        self._setup_successful_backtest(app)
        payload = {k: v for k, v in self.VALID_PAYLOAD.items()}
        # Don't include commission_rate — should use default
        payload.pop("commission_rate", None)
        response = client.post("/api/backtest/run", json=payload)
        assert response.status_code == 200
