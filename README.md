# A股量化交易学习与回测系统

面向股票新手的个人A股量化交易学习平台。通过获取A股历史数据、配置经典交易策略、运行回测来学习量化交易基础知识，并通过 Web 界面直观展示 K 线图和回测结果。

## 技术栈

| 层级 | 技术 | 说明 |
|------|------|------|
| 后端 | FastAPI + Python | 异步 API 服务，自动生成 Swagger 文档 |
| 前端 | Vue 3 + Element Plus + ECharts | 组件化 UI，K 线图与收益曲线渲染 |
| 数据源 | AKShare | 免费 A 股数据，可插拔适配器架构 |
| 数据库 | SQLite | 轻量本地存储，零配置 |
| 测试 | pytest + Hypothesis | 单元测试 + 属性测试 |

## 环境要求

- Python 3.10+
- Node.js 18+

## 安装

### 后端

```bash
pip install -r requirements.txt
```

### 前端

```bash
cd frontend
npm install
```

## 启动

### 启动后端服务

```bash
uvicorn backend.main:app --reload
```

后端默认运行在 `http://localhost:8000`。

### 启动前端开发服务器

```bash
cd frontend
npm run dev
```

前端默认运行在 `http://localhost:5173`。

## API 文档

启动后端服务后，访问 Swagger 交互式文档：

- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)

主要 API 端点：

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/stocks/search` | GET | 股票搜索（按代码或名称） |
| `/api/stocks/{code}/daily` | GET | 获取日 K 线数据 |
| `/api/strategies` | GET | 获取可用策略列表 |
| `/api/backtest/run` | POST | 运行回测 |

## 项目结构

```
quant-trading/
├── backend/
│   ├── main.py                  # FastAPI 应用入口
│   ├── config.py                # 配置文件
│   ├── api/
│   │   ├── stocks.py            # 股票搜索、K线数据 API
│   │   └── backtest.py          # 回测、策略列表 API
│   ├── core/
│   │   ├── data_manager.py      # 数据管理器
│   │   ├── backtest_engine.py   # 回测引擎
│   │   ├── strategy_registry.py # 策略注册表
│   │   └── exceptions.py        # 自定义异常
│   ├── adapters/
│   │   ├── base.py              # 数据源适配器抽象基类
│   │   └── akshare_adapter.py   # AKShare 适配器实现
│   ├── strategies/
│   │   ├── base.py              # 策略抽象基类
│   │   ├── ma_cross.py          # 均线交叉策略
│   │   ├── macd.py              # MACD 策略
│   │   └── kdj.py               # KDJ 策略
│   ├── models/
│   │   └── schemas.py           # Pydantic 数据模型
│   └── db/
│       └── database.py          # SQLite 数据库
├── frontend/
│   └── src/
│       ├── views/
│       │   ├── HomeView.vue     # 首页：股票搜索 + K线图
│       │   └── BacktestView.vue # 回测页
│       ├── components/
│       │   ├── StockSearch.vue       # 股票搜索
│       │   ├── CandlestickChart.vue  # K线图
│       │   ├── StrategyConfig.vue    # 策略配置
│       │   ├── BacktestMetrics.vue   # 回测指标
│       │   ├── EquityCurve.vue       # 资金曲线
│       │   └── TradeTable.vue        # 交易记录
│       └── api/
│           └── index.ts         # API 封装
├── tests/                       # 单元测试与属性测试
├── requirements.txt
└── README.md
```

## 可用策略

| 策略 | 说明 | 可配置参数 |
|------|------|-----------|
| **均线交叉（MA Cross）** | 短期均线上穿长期均线买入，下穿卖出 | 短期天数（默认5）、长期天数（默认20） |
| **MACD** | MACD 快线上穿信号线买入，下穿卖出 | 快线周期（默认12）、慢线周期（默认26）、信号线周期（默认9） |
| **KDJ** | 超卖区 K 上穿 D 买入，超买区 K 下穿 D 卖出 | 计算周期（默认9） |

## 运行测试

```bash
pytest
```
