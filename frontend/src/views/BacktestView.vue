<template>
  <div class="backtest-view">
    <div class="search-section">
      <h2>策略回测</h2>
      <StockSearch @select="onStockSelect" />
    </div>

    <div v-if="chartLoading" class="chart-loading">
      <el-icon class="is-loading" :size="24"><Loading /></el-icon>
      <span>加载K线数据中...</span>
    </div>

    <template v-if="selectedStock">
      <div class="chart-section">
        <h3>{{ selectedStock.code }} {{ selectedStock.name }}</h3>
        <CandlestickChart :data="dailyData" :signals="signals" />
      </div>

      <el-divider />

      <StrategyConfig
        ref="strategyConfigRef"
        :stock-code="selectedStock.code"
        @run="onRunBacktest"
      />
    </template>

    <template v-if="backtestResult">
      <el-divider />
      <h3>回测结果</h3>
      <BacktestMetrics :result="backtestResult" />

      <el-divider />
      <h3>资金曲线</h3>
      <EquityCurve :equity-curve="backtestResult.equity_curve" />

      <el-divider />
      <h3>交易记录</h3>
      <TradeTable :trade-records="backtestResult.trade_records" />
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { Loading } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import StockSearch from '@/components/StockSearch.vue'
import CandlestickChart from '@/components/CandlestickChart.vue'
import StrategyConfig from '@/components/StrategyConfig.vue'
import BacktestMetrics from '@/components/BacktestMetrics.vue'
import EquityCurve from '@/components/EquityCurve.vue'
import TradeTable from '@/components/TradeTable.vue'
import api from '@/api/index'

interface StockInfo {
  code: string
  name: string
}

interface DailyOHLCV {
  date: string
  open: number
  close: number
  high: number
  low: number
  volume: number
}

interface TradeSignal {
  date: string
  signal_type: 'buy' | 'sell'
}

interface TradeRecord {
  buy_date: string
  buy_price: number
  sell_date: string
  sell_price: number
  shares: number
  return_rate: number
}

interface EquityPoint {
  date: string
  equity: number
}

interface BacktestResult {
  total_return: number
  annual_return: number
  max_drawdown: number
  win_rate: number
  profit_loss_ratio: number
  trade_records: TradeRecord[]
  equity_curve: EquityPoint[]
  signals: TradeSignal[]
  message?: string
}

interface BacktestConfig {
  stock_code: string
  strategy_name: string
  strategy_params: Record<string, number>
  start_date: string
  end_date: string
  initial_capital: number
}

const selectedStock = ref<StockInfo | null>(null)
const dailyData = ref<DailyOHLCV[]>([])
const chartLoading = ref(false)
const signals = ref<TradeSignal[]>([])
const backtestResult = ref<BacktestResult | null>(null)
const strategyConfigRef = ref<InstanceType<typeof StrategyConfig> | null>(null)

async function onStockSelect(stock: StockInfo) {
  selectedStock.value = stock
  dailyData.value = []
  signals.value = []
  backtestResult.value = null
  chartLoading.value = true
  try {
    const { data } = await api.get(`/stocks/${stock.code}/daily`)
    dailyData.value = data
  } catch {
    dailyData.value = []
  } finally {
    chartLoading.value = false
  }
}

async function onRunBacktest(config: BacktestConfig) {
  strategyConfigRef.value?.setLoading(true)
  backtestResult.value = null
  signals.value = []
  try {
    const { data } = await api.post('/backtest/run', config)
    backtestResult.value = data
    signals.value = data.signals ?? []
  } catch (err: unknown) {
    const axiosErr = err as { response?: { data?: { detail?: string } } }
    const msg = axiosErr?.response?.data?.detail || '回测执行失败'
    ElMessage.error(msg)
  } finally {
    strategyConfigRef.value?.setLoading(false)
  }
}
</script>

<style scoped>
.backtest-view {
  padding: 20px;
}

.search-section {
  margin-bottom: 20px;
}

.search-section h2 {
  margin-bottom: 12px;
}

.chart-section h3 {
  margin-bottom: 12px;
  color: #303133;
}

.chart-loading {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 40px 0;
  color: #909399;
}
</style>
