<template>
  <el-table :data="tradeRecords" stripe border style="width: 100%">
    <el-table-column prop="buy_date" label="买入日期" width="120" />
    <el-table-column prop="sell_date" label="卖出日期" width="120" />
    <el-table-column prop="buy_price" label="买入价格" width="110">
      <template #default="{ row }">
        {{ row.buy_price.toFixed(2) }}
      </template>
    </el-table-column>
    <el-table-column prop="sell_price" label="卖出价格" width="110">
      <template #default="{ row }">
        {{ row.sell_price.toFixed(2) }}
      </template>
    </el-table-column>
    <el-table-column prop="shares" label="交易股数" width="100" />
    <el-table-column label="收益率" width="110">
      <template #default="{ row }">
        <span :style="{ color: row.return_rate >= 0 ? '#ef5350' : '#26a69a' }">
          {{ (row.return_rate * 100).toFixed(2) }}%
        </span>
      </template>
    </el-table-column>
  </el-table>
</template>

<script setup lang="ts">
interface TradeRecord {
  buy_date: string
  buy_price: number
  sell_date: string
  sell_price: number
  shares: number
  return_rate: number
}

defineProps<{
  tradeRecords: TradeRecord[]
}>()
</script>
