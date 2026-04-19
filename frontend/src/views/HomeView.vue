<template>
  <div class="home-view">
    <div class="search-section">
      <h2>股票搜索与K线图</h2>
      <StockSearch @select="onStockSelect" />
    </div>

    <div v-if="chartLoading" class="chart-loading">
      <el-icon class="is-loading" :size="24"><Loading /></el-icon>
      <span>加载K线数据中...</span>
    </div>

    <div v-if="selectedStock" class="chart-section">
      <h3>{{ selectedStock.code }} {{ selectedStock.name }}</h3>
      <CandlestickChart :data="dailyData" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { Loading } from '@element-plus/icons-vue'
import StockSearch from '@/components/StockSearch.vue'
import CandlestickChart from '@/components/CandlestickChart.vue'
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

const selectedStock = ref<StockInfo | null>(null)
const dailyData = ref<DailyOHLCV[]>([])
const chartLoading = ref(false)

async function onStockSelect(stock: StockInfo) {
  selectedStock.value = stock
  dailyData.value = []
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
</script>

<style scoped>
.home-view {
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
