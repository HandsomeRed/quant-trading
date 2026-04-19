<template>
  <v-chart
    v-if="equityCurve.length > 0"
    class="equity-chart"
    :option="chartOption"
    autoresize
  />
  <div v-else class="chart-empty">
    <el-empty description="暂无资金曲线数据" />
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { LineChart } from 'echarts/charts'
import {
  GridComponent,
  TooltipComponent,
  DataZoomComponent,
} from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

use([LineChart, GridComponent, TooltipComponent, DataZoomComponent, CanvasRenderer])

interface EquityPoint {
  date: string
  equity: number
}

const props = defineProps<{
  equityCurve: EquityPoint[]
}>()

const chartOption = computed(() => {
  const dates = props.equityCurve.map((p) => p.date)
  const values = props.equityCurve.map((p) => p.equity)

  return {
    tooltip: {
      trigger: 'axis' as const,
      formatter(params: Array<{ axisValue: string; data: number }>) {
        if (!params || params.length === 0) return ''
        return `${params[0].axisValue}<br/>资产: ¥${params[0].data.toLocaleString()}`
      },
    },
    grid: { left: '8%', right: '3%', top: '8%', bottom: '15%' },
    xAxis: {
      type: 'category' as const,
      data: dates,
      axisLine: { lineStyle: { color: '#8392A5' } },
    },
    yAxis: {
      type: 'value' as const,
      scale: true,
      splitLine: { lineStyle: { color: '#f0f0f0' } },
    },
    dataZoom: [
      { type: 'inside' as const, start: 0, end: 100 },
      { type: 'slider' as const, bottom: '2%', start: 0, end: 100 },
    ],
    series: [
      {
        name: '资金曲线',
        type: 'line' as const,
        data: values,
        smooth: true,
        lineStyle: { color: '#409eff', width: 2 },
        areaStyle: { color: 'rgba(64,158,255,0.15)' },
        symbol: 'none',
      },
    ],
  }
})
</script>

<style scoped>
.equity-chart {
  width: 100%;
  height: 350px;
}

.chart-empty {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 300px;
}
</style>
