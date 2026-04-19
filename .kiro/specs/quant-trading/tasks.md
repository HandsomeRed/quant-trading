# 实现计划：个人A股量化交易系统

## 概述

按照分层架构自底向上实现：先搭建项目结构和数据模型，再实现数据层（适配器 + 数据库 + 数据管理器），然后实现策略模块和回测引擎，接着构建后端 API，最后实现前端界面。每个阶段包含对应的测试任务。

## 任务

- [x] 1. 搭建项目结构与基础数据模型
  - [x] 1.1 创建后端项目结构和依赖配置
    - 创建 `backend/` 目录结构（api/、core/、adapters/、strategies/、models/、db/）
    - 创建 `requirements.txt`，包含 fastapi、uvicorn、akshare、pydantic、aiosqlite、httpx、pytest、hypothesis 等依赖
    - 创建 `backend/config.py` 配置文件，定义数据源选择等配置项
    - _需求: 3.3, 11.6_

  - [x] 1.2 实现 Pydantic 数据模型（schemas.py）
    - 创建 `backend/models/schemas.py`
    - 实现所有数据模型：StockInfo、DailyOHLCV、SignalType、TradeSignal、StrategyParam、StrategyInfo、BacktestRequest、TradeRecord、EquityPoint、BacktestResult、SearchResult
    - _需求: 2.5, 7.3, 7.4, 7.5, 10.2_

  - [x] 1.3 实现 SQLite 数据库连接与表定义（database.py）
    - 创建 `backend/db/database.py`
    - 实现 Database 类，包含 stocks 表和 daily_ohlcv 表的创建
    - 实现 CRUD 方法：插入/查询股票信息、插入/查询日K线数据、查询最后存储日期
    - 设置 `UNIQUE(stock_code, date)` 约束防止重复插入
    - _需求: 2.2, 2.3, 2.5_

  - [x] 1.4 实现异常类定义
    - 创建 `backend/core/exceptions.py`
    - 实现 DataFetchError、StrategyValidationError、NoDataError 异常类
    - _需求: 2.4, 4.5, 5.5, 6.5, 7.7_

- [x] 2. 实现数据层（适配器 + 数据管理器）
  - [x] 2.1 实现 Data_Adapter 抽象基类
    - 创建 `backend/adapters/base.py`
    - 定义 DataAdapter 抽象类，包含 search_stocks 和 get_daily_ohlcv 两个抽象方法
    - _需求: 3.1_

  - [x] 2.2 实现 AKShare 数据源适配器
    - 创建 `backend/adapters/akshare_adapter.py`
    - 实现 AKShareAdapter 类，继承 DataAdapter
    - 实现 search_stocks 方法：调用 AKShare 获取 A 股股票列表并按关键字过滤
    - 实现 get_daily_ohlcv 方法：调用 AKShare 获取日K线数据并转换为 DailyOHLCV 模型
    - 处理 AKShare 调用异常，抛出 DataFetchError
    - _需求: 3.2, 2.1, 2.4_

  - [x] 2.3 实现 Data_Manager 数据管理器
    - 创建 `backend/core/data_manager.py`
    - 实现 DataManager 类，依赖注入 DataAdapter 和 Database
    - 实现 search_stocks 方法：调用适配器搜索，限制结果最多 50 条，无结果返回提示信息
    - 实现 get_daily_data 方法：查询本地数据库，若无数据则从适配器获取全量数据并存储；若有数据则仅获取增量数据并追加
    - 实现 get_daily_data_range 方法：按日期范围查询本地数据
    - _需求: 1.1, 1.2, 1.3, 1.4, 2.1, 2.2, 2.3, 2.4_

  - [x] 2.4 编写数据层属性测试
    - **Property 1: 搜索结果相关性** — 返回的每只股票的代码或名称都包含搜索关键字
    - **验证需求: 1.1, 1.2**

  - [x] 2.5 编写数据层属性测试
    - **Property 2: 搜索结果数量上限** — 返回的股票列表长度不超过 50 条
    - **验证需求: 1.4**

  - [x] 2.6 编写数据层属性测试
    - **Property 3: OHLCV 数据存储往返一致性** — 数据存储后再读取应与原始数据等价
    - **验证需求: 2.2, 2.5**

  - [x] 2.7 编写数据层属性测试
    - **Property 4: 增量数据更新** — 更新时仅请求最后存储日期之后的数据，最早日期不变
    - **验证需求: 2.3**

  - [x] 2.8 编写数据层单元测试
    - 测试按代码搜索、按名称搜索、无结果场景
    - 测试数据获取、增量更新、数据源失败处理
    - _需求: 1.1, 1.2, 1.3, 2.1, 2.2, 2.3, 2.4_

- [x] 3. 检查点 — 确保数据层测试通过
  - 确保所有测试通过，如有问题请向用户确认。

- [x] 4. 实现策略模块
  - [x] 4.1 实现 Strategy 抽象基类
    - 创建 `backend/strategies/base.py`
    - 定义 Strategy 抽象类，包含 name、description、param_definitions、validate_params、generate_signals 方法
    - _需求: 4, 5, 6_

  - [x] 4.2 实现均线交叉策略（MA_Cross_Strategy）
    - 创建 `backend/strategies/ma_cross.py`
    - 实现 MACrossStrategy 类，接受短期均线天数（默认5）和长期均线天数（默认20）参数
    - 实现均线计算和金叉/死叉信号生成逻辑
    - 实现参数校验：短期 >= 长期时抛出 ValueError
    - 添加中文注释解释均线计算方法和金叉死叉含义
    - _需求: 4.1, 4.2, 4.3, 4.4, 4.5_

  - [x] 4.3 实现 MACD 策略（MACD_Strategy）
    - 创建 `backend/strategies/macd.py`
    - 实现 MACDStrategy 类，接受快线周期（默认12）、慢线周期（默认26）、信号线周期（默认9）参数
    - 实现 DIF、DEA 计算和金叉/死叉信号生成逻辑
    - 实现参数校验：快线 >= 慢线时抛出 ValueError
    - 添加中文注释解释 DIF、DEA、MACD 柱状图的计算过程和交易含义
    - _需求: 5.1, 5.2, 5.3, 5.4, 5.5_

  - [x] 4.4 实现 KDJ 策略（KDJ_Strategy）
    - 创建 `backend/strategies/kdj.py`
    - 实现 KDJStrategy 类，接受计算周期（默认9）参数
    - 实现 K、D、J 值计算和超买超卖信号生成逻辑（K<20 买入，K>80 卖出）
    - 实现参数校验：周期 < 2 时抛出 ValueError
    - 添加中文注释解释 K、D、J 值的计算方法和超买超卖判断逻辑
    - _需求: 6.1, 6.2, 6.3, 6.4, 6.5_

  - [x] 4.5 实现策略注册表（Strategy Registry）
    - 创建 `backend/core/strategy_registry.py`
    - 实现 StrategyRegistry 类，包含 register、get、list_all 方法
    - 注册三个内置策略：MACrossStrategy、MACDStrategy、KDJStrategy
    - _需求: 10.1, 11.4_

  - [x] 4.6 编写策略属性测试
    - **Property 5: 均线交叉信号正确性** — 买入信号对应短期均线上穿长期均线，卖出信号对应下穿
    - **验证需求: 4.2, 4.3**

  - [x] 4.7 编写策略属性测试
    - **Property 6: MACD 交叉信号正确性** — 买入信号对应快线上穿信号线，卖出信号对应下穿
    - **验证需求: 5.2, 5.3**

  - [x] 4.8 编写策略属性测试
    - **Property 7: KDJ 信号正确性** — 买入信号对应 K 上穿 D 且 K<20，卖出信号对应 K 下穿 D 且 K>80
    - **验证需求: 6.2, 6.3**

  - [x] 4.9 编写策略属性测试
    - **Property 8: 策略参数校验** — 不合法参数组合应抛出 ValueError
    - **验证需求: 4.5, 5.5, 6.5**

  - [x] 4.10 编写策略单元测试
    - 测试各策略的金叉/死叉具体示例、参数校验、数据不足场景
    - _需求: 4.1-4.5, 5.1-5.5, 6.1-6.5_

- [x] 5. 实现回测引擎
  - [x] 5.1 实现 Backtest_Engine 核心逻辑
    - 创建 `backend/core/backtest_engine.py`
    - 实现 BacktestEngine 类的 run 方法
    - 实现交易模拟逻辑：按信号顺序执行买卖，每笔至少 100 股，扣除手续费
    - 计算绩效指标：总收益率、年化收益率、最大回撤、胜率、盈亏比
    - 生成每笔交易记录（TradeRecord）和每日资金曲线（EquityPoint）
    - 处理无信号场景：返回 BacktestResult 并标注提示信息
    - 处理无数据场景：抛出 NoDataError
    - _需求: 7.1, 7.2, 7.3, 7.4, 7.5, 7.6, 7.7, 7.8_

  - [x] 5.2 编写回测引擎属性测试
    - **Property 9: 回测指标计算正确性** — 总收益率 = (最终资产 - 初始资金) / 初始资金
    - **验证需求: 7.3**

  - [x] 5.3 编写回测引擎属性测试
    - **Property 10: 回测交易记录完整性** — 每笔交易记录的价格与历史数据对应日期收盘价一致
    - **验证需求: 7.4**

  - [x] 5.4 编写回测引擎属性测试
    - **Property 11: 资金曲线一致性** — 首点等于初始资金，末点等于最终资产
    - **验证需求: 7.5**

  - [x] 5.5 编写回测引擎属性测试
    - **Property 12: 手续费扣除正确性** — 更高手续费率的总收益率不大于更低手续费率的结果
    - **验证需求: 7.2**

  - [x] 5.6 编写回测引擎属性测试
    - **Property 13: A股最小交易单位** — 交易股数为 100 的正整数倍
    - **验证需求: 7.8**

  - [x] 5.7 编写回测引擎单元测试
    - 测试单笔交易计算、无信号场景、手续费计算、100 股规则
    - _需求: 7.1-7.8_

- [x] 6. 检查点 — 确保策略和回测引擎测试通过
  - 确保所有测试通过，如有问题请向用户确认。

- [x] 7. 实现后端 API 服务
  - [x] 7.1 创建 FastAPI 应用入口
    - 创建 `backend/main.py`
    - 初始化 FastAPI 应用，配置 CORS 中间件
    - 初始化 Database、DataAdapter、DataManager、StrategyRegistry、BacktestEngine 实例
    - 注册 API 路由
    - _需求: 11.6_

  - [x] 7.2 实现股票相关 API 端点
    - 创建 `backend/api/stocks.py`
    - 实现 `GET /api/stocks/search` — 股票搜索，接受 keyword 参数
    - 实现 `GET /api/stocks/{code}/daily` — 获取K线数据，接受 code、start_date、end_date 参数
    - 实现参数校验和错误处理
    - _需求: 11.1, 11.2, 11.5_

  - [x] 7.3 实现回测相关 API 端点
    - 创建 `backend/api/backtest.py`
    - 实现 `GET /api/strategies` — 获取可用策略列表
    - 实现 `POST /api/backtest/run` — 运行回测，接受 BacktestRequest 参数
    - 实现参数校验和错误处理（422、404、502 等状态码）
    - _需求: 11.3, 11.4, 11.5_

  - [x] 7.4 编写 API 属性测试
    - **Property 14: API 参数校验** — 缺失必填字段或格式错误的请求返回 HTTP 422
    - **验证需求: 11.5**

  - [x] 7.5 编写 API 集成测试
    - 使用 FastAPI TestClient 测试各端点正常响应、参数校验、错误响应
    - _需求: 11.1-11.6_

- [x] 8. 检查点 — 确保后端所有测试通过
  - 确保所有测试通过，如有问题请向用户确认。

- [x] 9. 搭建前端项目结构
  - [x] 9.1 初始化 Vue 3 项目和依赖配置
    - 创建 `frontend/` 项目，配置 Vue 3 + TypeScript + Vite
    - 安装依赖：element-plus、echarts、vue-echarts、axios、vue-router
    - 配置 Element Plus 全局引入
    - 创建 `frontend/src/api/index.ts` — Axios 实例封装，配置统一错误拦截器
    - _需求: 12.1, 12.5_

  - [x] 9.2 配置路由和页面布局
    - 创建 `frontend/src/router/index.ts` — 配置首页和回测页路由
    - 创建 `frontend/src/App.vue` — 顶部导航栏（首页、回测），响应式布局
    - _需求: 12.2, 12.4_

- [x] 10. 实现首页功能（股票搜索 + K线图）
  - [x] 10.1 实现股票搜索组件
    - 创建 `frontend/src/components/StockSearch.vue`
    - 实现搜索输入框，支持代码/名称搜索
    - 展示搜索结果列表，支持选择股票
    - 无结果时显示提示信息
    - _需求: 12.3, 1.1, 1.2, 1.3_

  - [x] 10.2 实现 K 线图组件
    - 创建 `frontend/src/components/CandlestickChart.vue`
    - 使用 ECharts 渲染蜡烛图，展示开盘价、收盘价、最高价、最低价
    - 底部展示成交量柱状图
    - 支持鼠标拖拽和滚轮缩放（dataZoom）
    - 悬停显示详细行情数据（tooltip）
    - 支持买卖信号标注（markPoint），供回测页复用
    - _需求: 8.1, 8.2, 8.3, 8.4, 9.2_

  - [x] 10.3 实现首页视图
    - 创建 `frontend/src/views/HomeView.vue`
    - 组合 StockSearch 和 CandlestickChart 组件
    - 用户搜索选择股票后，调用 API 获取K线数据并渲染图表
    - _需求: 12.3, 8.1_

- [x] 11. 实现回测页功能
  - [x] 11.1 实现策略选择与参数配置组件
    - 创建 `frontend/src/components/StrategyConfig.vue`
    - 实现策略下拉选择菜单，调用 API 获取策略列表
    - 选择策略后动态渲染参数表单，显示默认值和中文说明
    - 包含起止日期选择器、初始资金输入框
    - 包含"开始回测"按钮，回测执行中显示加载状态
    - _需求: 10.1, 10.2, 10.3, 10.4, 10.5_

  - [x] 11.2 实现回测指标卡片组件
    - 创建 `frontend/src/components/BacktestMetrics.vue`
    - 以卡片形式展示：总收益率、年化收益率、最大回撤、胜率、盈亏比
    - _需求: 9.1_

  - [x] 11.3 实现资金收益曲线组件
    - 创建 `frontend/src/components/EquityCurve.vue`
    - 使用 ECharts 渲染资金曲线折线图
    - _需求: 9.3_

  - [x] 11.4 实现交易记录表格组件
    - 创建 `frontend/src/components/TradeTable.vue`
    - 使用 Element Plus Table 展示交易记录：买入日期、卖出日期、买入价格、卖出价格、单笔收益率
    - _需求: 9.4_

  - [x] 11.5 实现回测页视图
    - 创建 `frontend/src/views/BacktestView.vue`
    - 组合 StockSearch、CandlestickChart、StrategyConfig、BacktestMetrics、EquityCurve、TradeTable 组件
    - 用户选择股票、配置策略参数后点击回测，调用 API 并展示结果
    - 在 K 线图上标注买卖信号位置
    - _需求: 9.1, 9.2, 9.3, 9.4, 10.4_

- [x] 12. 检查点 — 确保前端功能完整
  - 确保前端所有组件正常渲染，API 调用正确，如有问题请向用户确认。

- [x] 13. 集成联调与最终验证
  - [x] 13.1 前后端联调
    - 配置前端 API 代理（Vite proxy）指向后端服务
    - 验证所有 API 端点的前后端数据交互正常
    - 验证错误处理流程：网络错误、参数错误、数据源不可用等场景的中文提示
    - _需求: 11.1-11.6, 12.5_

  - [x] 13.2 创建 README.md
    - 编写项目说明、技术栈、安装步骤、启动方式
    - _需求: 全部_

- [x] 14. 最终检查点 — 确保所有测试通过
  - 确保所有测试通过，如有问题请向用户确认。

## 备注

- 标记 `*` 的任务为可选任务，可跳过以加速 MVP 开发
- 每个任务引用了对应的需求编号，确保需求可追溯
- 检查点任务用于阶段性验证，确保增量开发的正确性
- 属性测试验证系统的通用正确性属性，单元测试验证具体示例和边界情况
