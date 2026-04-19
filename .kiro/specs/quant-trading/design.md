# 技术设计文档：个人A股量化交易系统

## 概述

本系统是一个面向股票新手的A股量化交易学习与回测平台。系统采用前后端分离架构，后端使用 FastAPI 提供 RESTful API，前端使用 Vue 3 + Element Plus 构建 Web 界面，ECharts 渲染 K 线图和收益曲线。数据源通过可插拔适配器模式接入，当前默认使用 AKShare。回测引擎为自研轻量实现，代码透明易学。

### 技术栈

| 层级 | 技术选型 | 说明 |
|------|---------|------|
| 后端框架 | FastAPI | 异步高性能，自动生成 Swagger 文档 |
| 前端框架 | Vue 3 + Element Plus | 组件化开发，统一 UI 风格 |
| 图表库 | ECharts | K 线图、收益曲线渲染 |
| 数据源 | AKShare（可插拔） | 免费 A 股数据，适配器模式支持切换 |
| 数据库 | SQLite | 轻量本地存储，零配置 |
| 回测引擎 | 自研 Python 模块 | 透明易学，支持手续费和 A 股交易规则 |

## 架构

### 系统架构图

```mermaid
graph TB
    subgraph Frontend["前端 (Vue 3 + Element Plus)"]
        UI[Web 界面]
        Charts[ECharts 图表]
    end

    subgraph Backend["后端 (FastAPI)"]
        API[API 路由层]
        DM[Data_Manager<br/>数据管理器]
        BE[Backtest_Engine<br/>回测引擎]
        SR[Strategy Registry<br/>策略注册表]
    end

    subgraph Strategies["策略模块"]
        MA[MA_Cross_Strategy]
        MACD[MACD_Strategy]
        KDJ[KDJ_Strategy]
    end

    subgraph DataLayer["数据层"]
        DB[(SQLite)]
        DA[Data_Adapter<br/>抽象接口]
        AK[AKShare_Adapter]
    end

    UI -->|HTTP| API
    Charts -->|数据绑定| UI
    API --> DM
    API --> BE
    API --> SR
    SR --> MA
    SR --> MACD
    SR --> KDJ
    BE --> DM
    BE --> SR
    DM --> DB
    DM --> DA
    DA --> AK
    AK -->|网络请求| ExtAPI[AKShare API]
```

### 分层说明

1. **前端层**：Vue 3 SPA，通过 HTTP 调用后端 API，ECharts 渲染图表
2. **API 路由层**：FastAPI 路由，负责请求校验、参数解析、响应序列化
3. **业务逻辑层**：Data_Manager 管理数据获取与存储，Backtest_Engine 执行回测，Strategy Registry 管理策略
4. **数据层**：SQLite 本地存储，Data_Adapter 抽象接口隔离外部数据源

### 目录结构

```
quant-trading/
├── backend/
│   ├── main.py                  # FastAPI 应用入口
│   ├── api/
│   │   ├── stocks.py            # 股票搜索、K线数据 API
│   │   └── backtest.py          # 回测、策略列表 API
│   ├── core/
│   │   ├── data_manager.py      # 数据管理器
│   │   ├── backtest_engine.py   # 回测引擎
│   │   └── strategy_registry.py # 策略注册表
│   ├── adapters/
│   │   ├── base.py              # Data_Adapter 抽象基类
│   │   └── akshare_adapter.py   # AKShare 实现
│   ├── strategies/
│   │   ├── base.py              # Strategy 抽象基类
│   │   ├── ma_cross.py          # 均线交叉策略
│   │   ├── macd.py              # MACD 策略
│   │   └── kdj.py               # KDJ 策略
│   ├── models/
│   │   └── schemas.py           # Pydantic 数据模型
│   ├── db/
│   │   └── database.py          # SQLite 连接与表定义
│   └── config.py                # 配置文件（数据源选择等）
├── frontend/
│   ├── src/
│   │   ├── App.vue
│   │   ├── main.ts
│   │   ├── router/
│   │   │   └── index.ts
│   │   ├── views/
│   │   │   ├── HomeView.vue     # 首页：股票搜索 + K线图
│   │   │   └── BacktestView.vue # 回测页：策略配置 + 结果展示
│   │   ├── components/
│   │   │   ├── StockSearch.vue       # 股票搜索组件
│   │   │   ├── CandlestickChart.vue  # K线图组件
│   │   │   ├── StrategyConfig.vue    # 策略选择与参数配置
│   │   │   ├── BacktestMetrics.vue   # 回测指标卡片
│   │   │   ├── EquityCurve.vue       # 资金曲线图
│   │   │   └── TradeTable.vue        # 交易记录表格
│   │   └── api/
│   │       └── index.ts         # Axios API 封装
│   └── package.json
└── README.md
```


## 组件与接口

### 1. Data_Adapter 抽象接口

数据源适配器的抽象基类，定义统一的数据获取接口。通过配置文件切换具体实现，Data_Manager 仅依赖此抽象接口。

```python
from abc import ABC, abstractmethod
from typing import List
from models.schemas import StockInfo, DailyOHLCV

class DataAdapter(ABC):
    """数据源适配器抽象基类"""

    @abstractmethod
    async def search_stocks(self, keyword: str) -> List[StockInfo]:
        """搜索股票，返回匹配的股票信息列表"""
        ...

    @abstractmethod
    async def get_daily_ohlcv(self, stock_code: str, start_date: str, end_date: str) -> List[DailyOHLCV]:
        """获取指定股票的日K线数据"""
        ...
```

**满足需求**：需求 3（可插拔数据源架构）

### 2. Data_Manager

数据管理器，负责协调数据源适配器和本地数据库。处理增量更新逻辑，搜索结果限制。

```python
class DataManager:
    def __init__(self, adapter: DataAdapter, db: Database):
        self.adapter = adapter
        self.db = db

    async def search_stocks(self, keyword: str) -> SearchResult:
        """搜索股票，最多返回50条"""
        ...

    async def get_daily_data(self, stock_code: str) -> List[DailyOHLCV]:
        """获取日K线数据，支持增量更新"""
        ...

    async def get_daily_data_range(self, stock_code: str, start_date: str, end_date: str) -> List[DailyOHLCV]:
        """获取指定日期范围的日K线数据"""
        ...
```

**满足需求**：需求 1（股票搜索）、需求 2（历史数据获取）

### 3. Strategy 抽象基类

所有策略的基类，定义统一的策略接口。每个策略需声明自身的参数定义（名称、类型、默认值、说明）。

```python
from abc import ABC, abstractmethod
from typing import List, Dict, Any
from models.schemas import DailyOHLCV, TradeSignal, StrategyParam

class Strategy(ABC):
    """策略抽象基类"""

    @abstractmethod
    def name(self) -> str:
        """策略名称"""
        ...

    @abstractmethod
    def description(self) -> str:
        """策略描述"""
        ...

    @abstractmethod
    def param_definitions(self) -> List[StrategyParam]:
        """返回策略可配置参数定义列表"""
        ...

    @abstractmethod
    def validate_params(self, params: Dict[str, Any]) -> None:
        """校验参数合法性，不合法则抛出 ValueError"""
        ...

    @abstractmethod
    def generate_signals(self, data: List[DailyOHLCV], params: Dict[str, Any]) -> List[TradeSignal]:
        """根据历史数据和参数生成买卖信号"""
        ...
```

**满足需求**：需求 4、5、6（三种策略）

### 4. Backtest_Engine

回测引擎，接收策略信号和历史数据，模拟交易过程，计算绩效指标。

```python
class BacktestEngine:
    def run(
        self,
        data: List[DailyOHLCV],
        signals: List[TradeSignal],
        initial_capital: float,
        commission_rate: float = 0.0005
    ) -> BacktestResult:
        """
        执行回测模拟交易。
        - 按A股规则每笔至少买入100股（1手）
        - 扣除手续费
        - 计算每日资金曲线、每笔交易记录、绩效指标
        """
        ...
```

**满足需求**：需求 7（回测引擎）

### 5. Strategy Registry

策略注册表，管理所有可用策略的注册与查找。

```python
class StrategyRegistry:
    def __init__(self):
        self._strategies: Dict[str, Strategy] = {}

    def register(self, strategy: Strategy) -> None:
        """注册策略"""
        ...

    def get(self, name: str) -> Strategy:
        """按名称获取策略"""
        ...

    def list_all(self) -> List[StrategyInfo]:
        """列出所有已注册策略的信息"""
        ...
```

**满足需求**：需求 10（策略选择）、需求 11（策略列表 API）

### 6. API 路由

#### 股票相关 API

| 端点 | 方法 | 参数 | 返回 | 说明 |
|------|------|------|------|------|
| `/api/stocks/search` | GET | `keyword: str` | `List[StockInfo]` | 股票搜索 |
| `/api/stocks/{code}/daily` | GET | `code: str, start_date?: str, end_date?: str` | `List[DailyOHLCV]` | 获取K线数据 |

#### 回测相关 API

| 端点 | 方法 | 参数 | 返回 | 说明 |
|------|------|------|------|------|
| `/api/strategies` | GET | 无 | `List[StrategyInfo]` | 获取策略列表 |
| `/api/backtest/run` | POST | `BacktestRequest` | `BacktestResult` | 运行回测 |

**满足需求**：需求 11（后端 API 服务）

### 7. 前端组件

| 组件 | 职责 | 所在页面 |
|------|------|---------|
| `StockSearch.vue` | 股票搜索输入框，支持代码/名称搜索 | 首页、回测页 |
| `CandlestickChart.vue` | ECharts K线图，支持缩放、悬停详情、买卖信号标注 | 首页、回测页 |
| `StrategyConfig.vue` | 策略下拉选择 + 动态参数表单 + 中文说明 | 回测页 |
| `BacktestMetrics.vue` | 回测指标卡片展示（收益率、回撤、胜率等） | 回测页 |
| `EquityCurve.vue` | ECharts 资金收益曲线图 | 回测页 |
| `TradeTable.vue` | Element Plus 表格展示交易记录 | 回测页 |

**满足需求**：需求 8、9、10、12


## 数据模型

### SQLite 表结构

#### stocks 表（股票基本信息）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| code | TEXT | PRIMARY KEY | 股票代码（如 "600519"） |
| name | TEXT | NOT NULL | 股票名称（如 "贵州茅台"） |

#### daily_ohlcv 表（日K线数据）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | 自增主键 |
| stock_code | TEXT | NOT NULL, FK → stocks.code | 股票代码 |
| date | TEXT | NOT NULL | 日期（YYYY-MM-DD） |
| open | REAL | NOT NULL | 开盘价 |
| close | REAL | NOT NULL | 收盘价 |
| high | REAL | NOT NULL | 最高价 |
| low | REAL | NOT NULL | 最低价 |
| volume | REAL | NOT NULL | 成交量 |

**唯一约束**：`UNIQUE(stock_code, date)`，防止重复插入

### Pydantic 数据模型（schemas.py）

```python
from pydantic import BaseModel
from typing import List, Optional
from enum import Enum

# --- 基础模型 ---

class StockInfo(BaseModel):
    """股票基本信息"""
    code: str          # 股票代码
    name: str          # 股票名称

class DailyOHLCV(BaseModel):
    """日K线数据"""
    date: str          # 日期 YYYY-MM-DD
    open: float        # 开盘价
    close: float       # 收盘价
    high: float        # 最高价
    low: float         # 最低价
    volume: float      # 成交量

# --- 策略相关 ---

class SignalType(str, Enum):
    BUY = "buy"
    SELL = "sell"

class TradeSignal(BaseModel):
    """买卖信号"""
    date: str          # 信号日期
    signal_type: SignalType  # 买入/卖出

class StrategyParam(BaseModel):
    """策略参数定义"""
    name: str          # 参数名
    label: str         # 中文显示名
    type: str          # 参数类型（int/float）
    default: float     # 默认值
    description: str   # 中文说明

class StrategyInfo(BaseModel):
    """策略信息（用于前端展示）"""
    name: str          # 策略标识名
    display_name: str  # 中文显示名
    description: str   # 策略描述
    params: List[StrategyParam]  # 可配置参数列表

# --- 回测相关 ---

class BacktestRequest(BaseModel):
    """回测请求参数"""
    stock_code: str           # 股票代码
    strategy_name: str        # 策略名称
    strategy_params: dict     # 策略参数
    start_date: str           # 起始日期
    end_date: str             # 结束日期
    initial_capital: float    # 初始资金
    commission_rate: float = 0.0005  # 手续费率，默认万五

class TradeRecord(BaseModel):
    """单笔交易记录"""
    buy_date: str       # 买入日期
    buy_price: float    # 买入价格
    sell_date: str      # 卖出日期
    sell_price: float   # 卖出价格
    shares: int         # 交易股数
    return_rate: float  # 单笔收益率

class EquityPoint(BaseModel):
    """资金曲线数据点"""
    date: str           # 日期
    equity: float       # 当日总资产

class BacktestResult(BaseModel):
    """回测结果"""
    total_return: float          # 总收益率
    annual_return: float         # 年化收益率
    max_drawdown: float          # 最大回撤
    win_rate: float              # 胜率
    profit_loss_ratio: float     # 盈亏比
    trade_records: List[TradeRecord]  # 交易记录列表
    equity_curve: List[EquityPoint]   # 每日资金曲线
    signals: List[TradeSignal]        # 买卖信号列表
    message: Optional[str] = None     # 提示信息（如无信号提示）

class SearchResult(BaseModel):
    """股票搜索结果"""
    stocks: List[StockInfo]     # 匹配的股票列表
    message: Optional[str] = None  # 提示信息（如无匹配提示）
```

### 数据流

```mermaid
sequenceDiagram
    participant User as 用户
    participant UI as Web_UI
    participant API as FastAPI
    participant DM as Data_Manager
    participant BE as Backtest_Engine
    participant SR as Strategy_Registry
    participant DB as SQLite
    participant AK as AKShare

    Note over User,AK: 股票搜索与K线查看流程
    User->>UI: 输入股票关键字
    UI->>API: GET /api/stocks/search?keyword=xxx
    API->>DM: search_stocks(keyword)
    DM->>AK: search_stocks(keyword)
    AK-->>DM: 股票列表
    DM-->>API: SearchResult
    API-->>UI: JSON 响应
    UI-->>User: 展示搜索结果

    User->>UI: 选择股票
    UI->>API: GET /api/stocks/{code}/daily
    API->>DM: get_daily_data(code)
    DM->>DB: 查询本地数据
    DM->>AK: 获取增量数据
    DM->>DB: 存储增量数据
    DM-->>API: List[DailyOHLCV]
    API-->>UI: JSON 响应
    UI-->>User: 渲染K线图

    Note over User,AK: 回测流程
    User->>UI: 选择策略、设置参数、点击回测
    UI->>API: POST /api/backtest/run
    API->>SR: get(strategy_name)
    SR-->>API: Strategy 实例
    API->>DM: get_daily_data_range(code, start, end)
    DM->>DB: 查询数据
    DM-->>API: List[DailyOHLCV]
    API->>BE: run(data, signals, capital, commission)
    BE-->>API: BacktestResult
    API-->>UI: JSON 响应
    UI-->>User: 展示回测结果
```


## 正确性属性

*正确性属性是指在系统所有合法执行路径中都应成立的特征或行为——本质上是对系统应做什么的形式化陈述。属性是连接人类可读规格说明与机器可验证正确性保证之间的桥梁。*

### Property 1: 搜索结果相关性

*For any* 搜索关键字和股票数据集，Data_Manager 返回的所有股票信息中，每只股票的代码或名称都应包含该关键字。

**Validates: Requirements 1.1, 1.2**

### Property 2: 搜索结果数量上限

*For any* 搜索关键字，Data_Manager 返回的股票列表长度不应超过 50 条。

**Validates: Requirements 1.4**

### Property 3: OHLCV 数据存储往返一致性

*For any* 合法的 DailyOHLCV 数据列表，将其存储到 SQLite 数据库后再读取出来，应得到与原始数据等价的记录（包含日期、开盘价、收盘价、最高价、最低价、成交量全部六个字段）。

**Validates: Requirements 2.2, 2.5**

### Property 4: 增量数据更新

*For any* 已存在本地数据的股票，当触发数据更新时，Data_Manager 应仅请求本地最后存储日期之后的数据，且更新后本地数据的最早日期不变。

**Validates: Requirements 2.3**

### Property 5: 均线交叉信号正确性

*For any* 价格序列和合法的短期/长期均线参数，MA_Cross_Strategy 生成的每个买入信号应对应短期均线上穿长期均线的时刻，每个卖出信号应对应短期均线下穿长期均线的时刻。

**Validates: Requirements 4.2, 4.3**

### Property 6: MACD 交叉信号正确性

*For any* 价格序列和合法的快线/慢线/信号线参数，MACD_Strategy 生成的每个买入信号应对应 MACD 快线上穿信号线的时刻，每个卖出信号应对应快线下穿信号线的时刻。

**Validates: Requirements 5.2, 5.3**

### Property 7: KDJ 信号正确性

*For any* 价格序列和合法的计算周期参数，KDJ_Strategy 生成的每个买入信号应对应 K 线上穿 D 线且 K 值小于 20 的时刻，每个卖出信号应对应 K 线下穿 D 线且 K 值大于 80 的时刻。

**Validates: Requirements 6.2, 6.3**

### Property 8: 策略参数校验

*For any* 策略和不合法的参数组合（MA 策略短期 >= 长期、MACD 策略快线 >= 慢线、KDJ 策略周期 < 2），validate_params 应抛出 ValueError。

**Validates: Requirements 4.5, 5.5, 6.5**

### Property 9: 回测指标计算正确性

*For any* 包含至少一笔完整交易的回测结果，总收益率应等于 (最终资产 - 初始资金) / 初始资金，胜率应等于盈利交易数 / 总交易数，最大回撤应等于资金曲线中从峰值到谷值的最大跌幅百分比。

**Validates: Requirements 7.3**

### Property 10: 回测交易记录完整性

*For any* 回测执行过程中产生的买卖信号对，BacktestResult 中应包含对应的 TradeRecord，且每条记录的买入价格、卖出价格与历史数据中对应日期的收盘价一致。

**Validates: Requirements 7.4**

### Property 11: 资金曲线一致性

*For any* 回测结果，资金曲线的第一个数据点应等于初始资金，最后一个数据点应等于最终资产，且曲线中每个数据点的变化应与对应日期的持仓和价格变动一致。

**Validates: Requirements 7.5**

### Property 12: 手续费扣除正确性

*For any* 相同的交易信号序列和历史数据，使用更高手续费率的回测结果的总收益率应不大于使用更低手续费率的结果。

**Validates: Requirements 7.2**

### Property 13: A股最小交易单位

*For any* 回测产生的交易记录，交易股数应为 100 的正整数倍（即至少 1 手）。

**Validates: Requirements 7.8**

### Property 14: API 参数校验

*For any* 缺失必填字段或格式错误的 API 请求，系统应返回 HTTP 422 状态码。

**Validates: Requirements 11.5**


## 错误处理

### 后端错误处理策略

| 错误场景 | 处理方式 | HTTP 状态码 |
|---------|---------|------------|
| API 请求参数缺失/格式错误 | FastAPI 自动校验，返回详细字段错误 | 422 |
| 股票搜索无结果 | 返回空列表 + 提示信息 "未找到匹配股票" | 200 |
| 数据源获取失败（网络/AKShare 异常） | 捕获异常，返回包含失败原因的错误信息 | 502 |
| 本地数据库无该股票数据（回测时） | 返回错误信息提示用户先获取数据 | 404 |
| 策略参数校验失败 | 返回具体的参数校验错误信息 | 422 |
| 回测期间无交易信号 | 正常返回 BacktestResult，message 字段标注提示 | 200 |
| 数据库读写异常 | 捕获异常，记录日志，返回内部错误信息 | 500 |

### 前端错误处理策略

- 所有 API 请求使用统一的 Axios 拦截器处理错误响应
- 网络错误、超时：显示 Element Plus 消息提示 "网络请求失败，请检查网络连接"
- 422 错误：解析字段错误信息，在对应表单项下方显示红色提示
- 502 错误：显示 "数据源暂时不可用，请稍后重试"
- 其他错误：显示通用中文错误提示

### 异常类定义

```python
class DataFetchError(Exception):
    """数据获取失败"""
    pass

class StrategyValidationError(ValueError):
    """策略参数校验失败"""
    pass

class NoDataError(Exception):
    """本地无数据"""
    pass
```

## 测试策略

### 测试框架

| 类型 | 工具 | 说明 |
|------|------|------|
| 后端单元测试 | pytest | 具体示例、边界情况、错误条件 |
| 后端属性测试 | Hypothesis | 基于属性的随机输入测试，每个属性至少 100 次迭代 |
| 前端单元测试 | Vitest | Vue 组件逻辑测试 |
| API 集成测试 | pytest + httpx | FastAPI TestClient 端到端测试 |

### 属性测试（Property-Based Testing）

使用 Python Hypothesis 库实现属性测试。每个测试对应设计文档中的一个正确性属性，最少运行 100 次迭代。

每个属性测试必须包含注释标签，格式为：
`# Feature: quant-trading, Property {number}: {property_text}`

#### 属性测试覆盖

| 属性编号 | 属性名称 | 测试文件 |
|---------|---------|---------|
| Property 1 | 搜索结果相关性 | `tests/test_properties_search.py` |
| Property 2 | 搜索结果数量上限 | `tests/test_properties_search.py` |
| Property 3 | OHLCV 数据存储往返一致性 | `tests/test_properties_data.py` |
| Property 4 | 增量数据更新 | `tests/test_properties_data.py` |
| Property 5 | 均线交叉信号正确性 | `tests/test_properties_strategies.py` |
| Property 6 | MACD 交叉信号正确性 | `tests/test_properties_strategies.py` |
| Property 7 | KDJ 信号正确性 | `tests/test_properties_strategies.py` |
| Property 8 | 策略参数校验 | `tests/test_properties_strategies.py` |
| Property 9 | 回测指标计算正确性 | `tests/test_properties_backtest.py` |
| Property 10 | 回测交易记录完整性 | `tests/test_properties_backtest.py` |
| Property 11 | 资金曲线一致性 | `tests/test_properties_backtest.py` |
| Property 12 | 手续费扣除正确性 | `tests/test_properties_backtest.py` |
| Property 13 | A股最小交易单位 | `tests/test_properties_backtest.py` |
| Property 14 | API 参数校验 | `tests/test_properties_api.py` |

### 单元测试覆盖

单元测试聚焦于具体示例、边界情况和集成点：

| 测试范围 | 测试文件 | 覆盖内容 |
|---------|---------|---------|
| 股票搜索 | `tests/test_search.py` | 按代码搜索、按名称搜索、无结果场景、空关键字 |
| 数据管理 | `tests/test_data_manager.py` | 数据获取、增量更新、数据源失败处理 |
| 均线策略 | `tests/test_ma_cross.py` | 金叉/死叉具体示例、参数校验、数据不足场景 |
| MACD策略 | `tests/test_macd.py` | 金叉/死叉具体示例、参数校验 |
| KDJ策略 | `tests/test_kdj.py` | 超买超卖信号示例、参数校验 |
| 回测引擎 | `tests/test_backtest.py` | 单笔交易计算、无信号场景、手续费计算、100股规则 |
| API端点 | `tests/test_api.py` | 各端点正常响应、参数校验、错误响应 |

### 测试数据策略

- 属性测试：使用 Hypothesis 的 `st.floats`、`st.integers`、`st.lists` 等策略生成随机价格序列和参数
- 单元测试：使用预定义的固定测试数据集，包含已知的金叉/死叉点位
- API 测试：使用 mock 数据源适配器，避免依赖外部 AKShare 服务
