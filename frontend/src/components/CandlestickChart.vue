<template>
  <v-chart
    v-if="data.length > 0"
    class="candlestick-chart"
    :option="chartOption"
    autoresize
  />
  <div v-else class="chart-empty">
    <el-empty description="暂无K线数据" />
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { CandlestickChart, BarChart, LineChart } from 'echarts/charts'
import {
  GridComponent,
  TooltipComponent,
  DataZoomComponent,
  MarkPointComponent,
  LegendComponent,
} from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

use([
  CandlestickChart,
  BarChart,
  LineChart,
  GridComponent,
  TooltipComponent,
  DataZoomComponent,
  MarkPointComponent,
  LegendComponent,
  CanvasRenderer,
])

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

const props = defineProps<{
  data: DailyOHLCV[]
  signals?: TradeSignal[]
}>()

const chartOption = computed(() => {
  const dates = props.data.map((d) => d.date)
  // ECharts candlestick: [open, close, low, high]
  const ohlc = props.data.map((d) => [d.open, d.close, d.low, d.high])
  const volumes = props.data.map((d) => d.volume)

  // 买卖信号标注
  const markPointData: Array<{
    name: string
    coord: [string, number]
    itemStyle: { color: string }
    symbol: string
    symbolSize: number
  }> = []

  if (props.signals) {
    for (const sig of props.signals) {
      const idx = dates.indexOf(sig.date)
      if (idx === -1) continue
      const item = props.data[idx]
      if (sig.signal_type === 'buy') {
        markPointData.push({
          name: '买入',
          coord: [sig.date, item.low],
          itemStyle: { color: '#ef5350' },
          symbol: 'arrow',
          symbolSize: 12,
        })
      } else {
        markPointData.push({
          name: '卖出',
          coord: [sig.date, item.high],
          itemStyle: { color: '#26a69a' },
          symbol: 'pin',
          symbolSize: 14,
        })
      }
    }
  }

  return {
    tooltip: {
      trigger: 'axis' as const,
      axisPointer: { type: 'cross' as const },
      formatter(params: Array<{ seriesName: string; data: number[] | number; axisValue: string }>) {
        if (!params || params.length === 0) return ''
        const date = params[0].axisValue
        const kline = params.find((p) => p.seriesName === 'K线')
        const vol = params.find((p) => p.seriesName === '成交量')
        if (!kline || !Array.isArray(kline.data)) return ''
        const [open, close, low, high] = kline.data
        let html = `<div style="font-weight:bold">${date}</div>`
        html += `开盘: ${open.toFixed(2)}<br/>`
        html += `收盘: ${close.toFixed(2)}<br/>`
        html += `最高: ${high.toFixed(2)}<br/>`
        html += `最低: ${low.toFixed(2)}<br/>`
        if (vol) {
          const v = typeof vol.data === 'number' ? vol.data : 0
          html += `成交量: ${v.toLocaleString()}`
        }
        return html
      },
    },
    grid: [
      { left: '8%', right: '3%', top: '5%', height: '60%' },
      { left: '8%', right: '3%', top: '72%', height: '18%' },
    ],
    xAxis: [
      {
        type: 'category' as const,
        data: dates,
        gridIndex: 0,
        axisLine: { lineStyle: { color: '#8392A5' } },
        axisLabel: { show: false },
      },
      {
        type: 'category' as const,
        data: dates,
        gridIndex: 1,
        axisLine: { lineStyle: { color: '#8392A5' } },
      },
    ],
    yAxis: [
      {
        scale: true,
        gridIndex: 0,
        splitLine: { lineStyle: { color: '#f0f0f0' } },
      },
      {
        scale: true,
        gridIndex: 1,
        splitLine: { lineStyle: { color: '#f0f0f0' } },
      },
    ],
    dataZoom: [
      {
        type: 'inside' as const,
        xAxisIndex: [0, 1],
        start: 60,
        end: 100,
      },
      {
        type: 'slider' as const,
        xAxisIndex: [0, 1],
        bottom: '2%',
        start: 60,
        end: 100,
      },
    ],
    series: [
      {
        name: 'K线',
        type: 'candlestick' as const,
        data: ohlc,
        xAxisIndex: 0,
        yAxisIndex: 0,
        itemStyle: {
          color: '#ef5350',
          color0: '#26a69a',
          borderColor: '#ef5350',
          borderColor0: '#26a69a',
        },
        markPoint:
          markPointData.length > 0
            ? { data: markPointData }
            : undefined,
      },
      {
        name: '成交量',
        type: 'bar' as const,
        data: volumes,
        xAxisIndex: 1,
        yAxisIndex: 1,
        itemStyle: { color: '#7fbe9e', opacity: 0.6 },
      },
    ],
  }
})
</script>

<style scoped>
.candlestick-chart {
  width: 100%;
  height: 500px;
}

.chart-empty {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 400px;
}
</style>
