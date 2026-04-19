"""
API 属性测试。
使用 Hypothesis 对 API 端点的参数校验进行基于属性的测试。
"""

# Feature: quant-trading, Property 14: API 参数校验
# **Validates: Requirements 11.5**

from typing import List
from unittest.mock import AsyncMock, MagicMock

import pytest
from hypothesis import given, settings, assume
from hypothesis import strategies as st
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.api.backtest import router as backtest_router
from backend.api.stocks import router as stocks_router
from backend.models.schemas import (
    SearchResult,
    StockInfo,
    StrategyInfo,
    StrategyParam,
    BacktestResult,
    EquityPoint,
    TradeSignal,
)


def _create_test_app() -> FastAPI:
    """Create a minimal FastAPI app for testing (no lifespan)."""
    app = FastAPI()
    app.include_router(stocks_router)
    app.include_router(backtest_router)

    # Mock app.state dependencies
    app.state.data_manager = AsyncMock()
    app.state.strategy_registry = MagicMock()
    app.state.backtest_engine = MagicMock()

    # Default mock returns
    app.state.data_manager.search_stocks.return_value = SearchResult(stocks=[])
    app.state.strategy_registry.list_all.return_value = []

    return app


# --- Hypothesis strategies for generating invalid payloads ---

# Generate arbitrary JSON-like values that are NOT valid BacktestRequest
invalid_field_value = st.one_of(
    st.none(),
    st.booleans(),
    st.lists(st.integers(), max_size=3),
    st.dictionaries(st.text(max_size=3), st.integers(), max_size=2),
)

# Required fields for BacktestRequest
BACKTEST_REQUIRED_FIELDS = [
    "stock_code", "strategy_name", "strategy_params",
    "start_date", "end_date", "initial_capital",
]


@st.composite
def invalid_backtest_payload_missing_field(draw):
    """Generate a BacktestRequest payload with one required field removed."""
    field_to_remove = draw(st.sampled_from(BACKTEST_REQUIRED_FIELDS))
    payload = {
        "stock_code": "600519",
        "strategy_name": "ma_cross",
        "strategy_params": {"short_period": 5, "long_period": 20},
        "start_date": "2023-01-01",
        "end_date": "2023-12-31",
        "initial_capital": 100000.0,
    }
    del payload[field_to_remove]
    return payload, field_to_remove


@st.composite
def invalid_backtest_payload_wrong_type(draw):
    """Generate a BacktestRequest payload with a field set to wrong type.

    Note: Pydantic coerces many types (bool->float, int->str, etc.),
    so we use values that truly fail validation: lists/dicts for string fields,
    non-numeric strings for float fields, non-dict for dict fields.
    """
    choice = draw(st.integers(min_value=0, max_value=2))

    payload = {
        "stock_code": "600519",
        "strategy_name": "ma_cross",
        "strategy_params": {"short_period": 5, "long_period": 20},
        "start_date": "2023-01-01",
        "end_date": "2023-12-31",
        "initial_capital": 100000.0,
    }

    if choice == 0:
        # Set a string field to a list (Pydantic cannot coerce list->str)
        field = draw(st.sampled_from(["stock_code", "strategy_name", "start_date", "end_date"]))
        payload[field] = draw(st.lists(st.integers(), min_size=1, max_size=3))
    elif choice == 1:
        # Set initial_capital to a non-numeric string (Pydantic cannot coerce "abc"->float)
        payload["initial_capital"] = draw(st.sampled_from(["not_a_number", "abc", "xyz", [], {}]))
    else:
        # Set strategy_params to a non-dict value that Pydantic rejects
        payload["strategy_params"] = draw(st.sampled_from(["string", 123, True]))

    return payload


# Feature: quant-trading, Property 14: API 参数校验
# **Validates: Requirements 11.5**
@settings(max_examples=100, deadline=None)
@given(payload_info=invalid_backtest_payload_missing_field())
def test_backtest_missing_required_field_returns_422(payload_info):
    """Property 14: API 参数校验 — 缺失必填字段的 POST /api/backtest/run 请求返回 HTTP 422。

    对于任意缺失一个必填字段的回测请求，系统应返回 HTTP 422 状态码。
    """
    payload, removed_field = payload_info
    app = _create_test_app()
    client = TestClient(app)

    response = client.post("/api/backtest/run", json=payload)
    assert response.status_code == 422, (
        f"缺失字段 '{removed_field}' 时应返回 422，实际返回 {response.status_code}"
    )


# Feature: quant-trading, Property 14: API 参数校验
# **Validates: Requirements 11.5**
@settings(max_examples=100, deadline=None)
@given(payload=invalid_backtest_payload_wrong_type())
def test_backtest_wrong_type_returns_422(payload):
    """Property 14: API 参数校验 — 字段类型错误的 POST /api/backtest/run 请求返回 HTTP 422。

    对于任意包含类型错误字段的回测请求，系统应返回 HTTP 422 状态码。
    """
    app = _create_test_app()
    client = TestClient(app)

    response = client.post("/api/backtest/run", json=payload)
    assert response.status_code == 422, (
        f"字段类型错误时应返回 422，实际返回 {response.status_code}，payload={payload}"
    )


# Feature: quant-trading, Property 14: API 参数校验
# **Validates: Requirements 11.5**
@settings(max_examples=100, deadline=None)
@given(data=st.data())
def test_search_without_keyword_returns_422(data):
    """Property 14: API 参数校验 — GET /api/stocks/search 缺少 keyword 参数返回 HTTP 422。

    搜索端点要求 keyword 为必填参数，缺失时应返回 HTTP 422。
    """
    app = _create_test_app()
    client = TestClient(app)

    # No keyword parameter at all
    response = client.get("/api/stocks/search")
    assert response.status_code == 422, (
        f"缺少 keyword 参数时应返回 422，实际返回 {response.status_code}"
    )
