<template>
  <div class="backtest-metrics">
    <el-row :gutter="16">
      <el-col :span="4" v-for="m in metrics" :key="m.label">
        <el-card shadow="hover" class="metric-card">
          <div class="metric-label">{{ m.label }}</div>
          <div class="metric-value" :style="{ color: m.color }">
            {{ m.value }}
          </div>
        </el-card>
      </el-col>
    </el-row>
    <div v-if="result.message" class="backtest-message">
      <el-alert :title="result.message" type="info" show-icon :closable="false" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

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

interface TradeSignal {
  date: string
  signal_type: 'buy' | 'sell'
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

const props = defineProps<{
  result: BacktestResult
}>()

function fmt(val: number): string {
  return (val * 100).toFixed(2) + '%'
}

function ratioFmt(val: number): string {
  return val.toFixed(2)
}

function color(val: number): string {
  if (val > 0) return '#ef5350'
  if (val < 0) return '#26a69a'
  return '#606266'
}

const metrics = computed(() => [
  { label: '总收益率', value: fmt(props.result.total_return), color: color(props.result.total_return) },
  { label: '年化收益率', value: fmt(props.result.annual_return), color: color(props.result.annual_return) },
  { label: '最大回撤', value: fmt(props.result.max_drawdown), color: '#ef5350' },
  { label: '胜率', value: fmt(props.result.win_rate), color: '#409eff' },
  { label: '盈亏比', value: ratioFmt(props.result.profit_loss_ratio), color: '#409eff' },
])
</script>

<style scoped>
.backtest-metrics {
  margin: 16px 0;
}

.metric-card {
  text-align: center;
}

.metric-label {
  font-size: 13px;
  color: #909399;
  margin-bottom: 8px;
}

.metric-value {
  font-size: 22px;
  font-weight: 600;
}

.backtest-message {
  margin-top: 12px;
}
</style>
