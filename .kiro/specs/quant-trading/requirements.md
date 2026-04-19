# 需求文档：个人A股量化交易系统

## 简介

本系统是一个面向股票新手的个人A股量化交易学习与回测平台。系统帮助用户获取A股历史数据、理解经典交易策略原理、通过回测验证策略效果，并通过友好的Web界面展示K线图和回测结果。系统采用 FastAPI + Vue 3 + ECharts 技术栈，使用 AKShare 作为免费数据源，SQLite 作为本地数据库，自研轻量回测引擎保证代码透明易学。

## 术语表

- **量化交易系统（Quant_System）**：本项目的完整应用系统，包含后端API服务、前端Web界面、数据层和回测引擎
- **数据管理器（Data_Manager）**：负责股票数据获取、存储和更新的后端模块
- **数据源适配器（Data_Adapter）**：连接外部数据提供方的抽象接口层，当前实现为 AKShare 适配器
- **回测引擎（Backtest_Engine）**：根据用户选择的策略和参数，在历史数据上模拟交易并计算绩效指标的模块
- **策略（Strategy）**：定义买入和卖出信号生成规则的Python模块，存放在 strategies/ 目录下
- **K线图（Candlestick_Chart）**：以蜡烛图形式展示股票开盘价、收盘价、最高价、最低价的图表
- **日K线数据（Daily_OHLCV）**：包含日期、开盘价、收盘价、最高价、最低价、成交量的每日行情数据
- **买卖信号（Trade_Signal）**：策略生成的买入或卖出指令，包含信号类型（买入/卖出）和触发日期
- **回测结果（Backtest_Result）**：回测引擎输出的绩效数据，包含收益率、最大回撤、胜率等指标
- **Web界面（Web_UI）**：基于 Vue 3 + Element Plus 构建的前端用户界面
- **均线交叉策略（MA_Cross_Strategy）**：当短期均线上穿长期均线时产生买入信号，下穿时产生卖出信号的策略
- **MACD策略（MACD_Strategy）**：基于MACD快线、慢线交叉和柱状图变化产生买卖信号的策略
- **KDJ策略（KDJ_Strategy）**：基于KDJ指标判断超买超卖状态产生买卖信号的策略

## 需求

### 需求 1：股票搜索

**用户故事：** 作为一名股票新手，我想通过股票代码或名称搜索A股股票，以便快速找到我关注的股票。

#### 验收标准

1. WHEN 用户输入股票代码（如"600519"）, THE Data_Manager SHALL 返回匹配的股票信息（股票代码、股票名称）
2. WHEN 用户输入股票名称关键字（如"茅台"）, THE Data_Manager SHALL 返回名称中包含该关键字的所有匹配股票列表
3. WHEN 用户输入的关键字无匹配结果, THE Data_Manager SHALL 返回空列表和"未找到匹配股票"的提示信息
4. THE Data_Manager SHALL 将搜索结果限制为最多 50 条记录

### 需求 2：历史日K线数据获取

**用户故事：** 作为一名股票新手，我想获取指定股票的历史日K线数据，以便用于策略回测和图表展示。

#### 验收标准

1. WHEN 用户指定一只股票代码, THE Data_Manager SHALL 通过 Data_Adapter 获取该股票的 Daily_OHLCV 数据
2. THE Data_Manager SHALL 将获取到的 Daily_OHLCV 数据存储到本地 SQLite 数据库中
3. WHEN 本地数据库已存在该股票的历史数据, THE Data_Manager SHALL 仅获取最后存储日期之后的增量数据并追加存储
4. WHEN Data_Adapter 获取数据失败, THE Data_Manager SHALL 返回包含失败原因的错误信息
5. THE Data_Manager SHALL 为每条 Daily_OHLCV 记录存储以下字段：日期、开盘价、收盘价、最高价、最低价、成交量

### 需求 3：可插拔数据源架构

**用户故事：** 作为一名开发者，我想让数据获取层支持可插拔设计，以便后续切换到其他数据源（如Tushare、QMT）时无需修改业务代码。

#### 验收标准

1. THE Quant_System SHALL 定义统一的 Data_Adapter 抽象接口，包含获取股票列表和获取日K线数据两个方法
2. THE Quant_System SHALL 提供基于 AKShare 的 Data_Adapter 默认实现
3. WHEN 开发者新增一个 Data_Adapter 实现类, THE Quant_System SHALL 允许通过配置切换数据源，无需修改 Data_Manager 代码


### 需求 4：均线交叉策略

**用户故事：** 作为一名股票新手，我想使用均线交叉策略进行回测，以便学习最经典的技术分析入门方法。

#### 验收标准

1. THE MA_Cross_Strategy SHALL 接受两个可配置参数：短期均线天数（默认5日）和长期均线天数（默认20日）
2. WHEN 短期均线从下方上穿长期均线, THE MA_Cross_Strategy SHALL 生成买入类型的 Trade_Signal
3. WHEN 短期均线从上方下穿长期均线, THE MA_Cross_Strategy SHALL 生成卖出类型的 Trade_Signal
4. THE MA_Cross_Strategy SHALL 在代码中包含中文注释，解释均线计算方法和金叉死叉的含义
5. IF 用户设置的短期均线天数大于或等于长期均线天数, THEN THE MA_Cross_Strategy SHALL 返回参数校验错误信息

### 需求 5：MACD策略

**用户故事：** 作为一名股票新手，我想使用MACD策略进行回测，以便学习趋势跟踪类指标的用法。

#### 验收标准

1. THE MACD_Strategy SHALL 接受三个可配置参数：快线周期（默认12）、慢线周期（默认26）、信号线周期（默认9）
2. WHEN MACD快线从下方上穿信号线（金叉）, THE MACD_Strategy SHALL 生成买入类型的 Trade_Signal
3. WHEN MACD快线从上方下穿信号线（死叉）, THE MACD_Strategy SHALL 生成卖出类型的 Trade_Signal
4. THE MACD_Strategy SHALL 在代码中包含中文注释，解释DIF、DEA、MACD柱状图的计算过程和交易含义
5. IF 用户设置的快线周期大于或等于慢线周期, THEN THE MACD_Strategy SHALL 返回参数校验错误信息

### 需求 6：KDJ策略

**用户故事：** 作为一名股票新手，我想使用KDJ策略进行回测，以便学习超买超卖类指标的用法。

#### 验收标准

1. THE KDJ_Strategy SHALL 接受一个可配置参数：计算周期（默认9日）
2. WHEN K线从下方上穿D线且K值小于20（超卖区金叉）, THE KDJ_Strategy SHALL 生成买入类型的 Trade_Signal
3. WHEN K线从上方下穿D线且K值大于80（超买区死叉）, THE KDJ_Strategy SHALL 生成卖出类型的 Trade_Signal
4. THE KDJ_Strategy SHALL 在代码中包含中文注释，解释K值、D值、J值的计算方法和超买超卖的判断逻辑
5. IF 用户设置的计算周期小于2, THEN THE KDJ_Strategy SHALL 返回参数校验错误信息

### 需求 7：回测引擎

**用户故事：** 作为一名股票新手，我想对选定的策略进行历史数据回测，以便了解策略在过去的表现。

#### 验收标准

1. WHEN 用户指定股票代码、策略名称、起止日期和初始资金, THE Backtest_Engine SHALL 在对应的历史 Daily_OHLCV 数据上模拟执行该策略
2. THE Backtest_Engine SHALL 支持用户设置交易手续费比例（默认万分之五）
3. THE Backtest_Engine SHALL 在 Backtest_Result 中输出以下指标：总收益率、年化收益率、最大回撤、胜率、盈亏比
4. THE Backtest_Engine SHALL 在 Backtest_Result 中输出每笔交易的详细记录，包含买入日期、买入价格、卖出日期、卖出价格、单笔收益率
5. THE Backtest_Engine SHALL 在 Backtest_Result 中输出每日资金曲线数据，用于绘制收益曲线图
6. WHEN 指定时间范围内无任何 Trade_Signal 产生, THE Backtest_Engine SHALL 返回 Backtest_Result 并标注"该时间段内策略未产生交易信号"
7. IF 指定的股票代码在本地数据库中无数据, THEN THE Backtest_Engine SHALL 返回错误信息提示用户先获取数据
8. THE Backtest_Engine SHALL 按照每笔交易至少买入100股（1手）的A股交易规则执行模拟交易


### 需求 8：K线图展示

**用户故事：** 作为一名股票新手，我想在Web界面上查看股票的K线图，以便直观了解股票的历史走势。

#### 验收标准

1. WHEN 用户选择一只股票, THE Web_UI SHALL 使用 ECharts 渲染该股票的 Candlestick_Chart
2. THE Candlestick_Chart SHALL 展示开盘价、收盘价、最高价、最低价和成交量
3. THE Web_UI SHALL 支持用户通过鼠标拖拽和滚轮缩放查看不同时间段的K线数据
4. WHEN 用户将鼠标悬停在某根K线上, THE Web_UI SHALL 显示该日的详细行情数据（日期、开盘价、收盘价、最高价、最低价、成交量）

### 需求 9：回测结果展示

**用户故事：** 作为一名股票新手，我想在Web界面上查看回测结果，以便直观理解策略的历史表现。

#### 验收标准

1. WHEN 回测完成, THE Web_UI SHALL 以卡片形式展示关键指标：总收益率、年化收益率、最大回撤、胜率、盈亏比
2. WHEN 回测完成, THE Web_UI SHALL 在 Candlestick_Chart 上用标记标注买入信号和卖出信号的位置
3. WHEN 回测完成, THE Web_UI SHALL 展示资金收益曲线图
4. WHEN 回测完成, THE Web_UI SHALL 展示每笔交易的详细记录列表，包含买入日期、卖出日期、买入价格、卖出价格、单笔收益率

### 需求 10：策略选择与参数配置

**用户故事：** 作为一名股票新手，我想在Web界面上选择策略并调整参数，以便探索不同参数对策略效果的影响。

#### 验收标准

1. THE Web_UI SHALL 提供策略选择下拉菜单，列出所有可用的 Strategy（MA_Cross_Strategy、MACD_Strategy、KDJ_Strategy）
2. WHEN 用户选择一个 Strategy, THE Web_UI SHALL 展示该策略的所有可配置参数及其默认值
3. THE Web_UI SHALL 在每个参数输入框旁显示中文说明文字，解释该参数的含义
4. WHEN 用户修改参数值并点击"开始回测"按钮, THE Web_UI SHALL 将参数传递给 Backtest_Engine 并触发回测
5. WHILE 回测正在执行, THE Web_UI SHALL 显示加载状态指示器，防止用户重复提交

### 需求 11：后端API服务

**用户故事：** 作为一名开发者，我想通过RESTful API访问系统功能，以便前端界面和后端逻辑解耦。

#### 验收标准

1. THE Quant_System SHALL 提供股票搜索API端点，接受关键字参数并返回匹配的股票列表
2. THE Quant_System SHALL 提供获取K线数据API端点，接受股票代码和日期范围参数并返回 Daily_OHLCV 数据
3. THE Quant_System SHALL 提供运行回测API端点，接受股票代码、策略名称、策略参数、起止日期和初始资金参数并返回 Backtest_Result
4. THE Quant_System SHALL 提供获取可用策略列表API端点，返回所有 Strategy 的名称、描述和可配置参数信息
5. IF API请求参数缺失或格式错误, THEN THE Quant_System SHALL 返回HTTP 422状态码和包含具体错误字段的错误信息
6. THE Quant_System SHALL 通过 FastAPI 自动生成的 Swagger 文档页面展示所有API端点的使用说明

### 需求 12：界面整体设计

**用户故事：** 作为一名股票新手，我想使用一个简洁友好的Web界面，以便降低学习门槛、专注于策略学习。

#### 验收标准

1. THE Web_UI SHALL 采用 Element Plus 组件库构建，保持视觉风格统一
2. THE Web_UI SHALL 提供顶部导航栏，包含"首页"和"回测"两个页面入口
3. THE Web_UI SHALL 在首页提供股票搜索输入框，支持用户输入代码或名称进行搜索
4. THE Web_UI SHALL 采用响应式布局，在 1280px 及以上宽度的屏幕上正常显示所有功能
5. WHEN 系统发生错误（如网络请求失败）, THE Web_UI SHALL 以 Element Plus 消息提示组件展示用户可理解的中文错误信息
