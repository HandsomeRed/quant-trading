<template>
  <div class="stock-search">
    <el-input
      v-model="keyword"
      placeholder="输入股票代码或名称搜索"
      clearable
      @input="onInput"
      @clear="onClear"
    >
      <template #prefix>
        <el-icon><Search /></el-icon>
      </template>
    </el-input>

    <div v-if="showResults" class="search-results">
      <div v-if="loading" class="search-loading">
        <el-icon class="is-loading"><Loading /></el-icon>
        <span>搜索中...</span>
      </div>
      <template v-else>
        <div
          v-if="stocks.length === 0 && searched"
          class="no-results"
        >
          未找到匹配股票
        </div>
        <div
          v-for="stock in stocks"
          :key="stock.code"
          class="search-item"
          @click="onSelect(stock)"
        >
          <span class="stock-code">{{ stock.code }}</span>
          <span class="stock-name">{{ stock.name }}</span>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { Search, Loading } from '@element-plus/icons-vue'
import api from '@/api/index'

interface StockInfo {
  code: string
  name: string
}

const emit = defineEmits<{
  (e: 'select', stock: StockInfo): void
}>()

const keyword = ref('')
const stocks = ref<StockInfo[]>([])
const loading = ref(false)
const searched = ref(false)
const showResults = ref(false)

let debounceTimer: ReturnType<typeof setTimeout> | null = null

function onInput() {
  if (debounceTimer) clearTimeout(debounceTimer)
  if (!keyword.value.trim()) {
    showResults.value = false
    stocks.value = []
    searched.value = false
    return
  }
  debounceTimer = setTimeout(() => {
    doSearch()
  }, 300)
}

function onClear() {
  stocks.value = []
  searched.value = false
  showResults.value = false
}

async function doSearch() {
  const kw = keyword.value.trim()
  if (!kw) return
  loading.value = true
  showResults.value = true
  searched.value = false
  try {
    const { data } = await api.get('/stocks/search', { params: { keyword: kw } })
    stocks.value = data.stocks ?? []
    searched.value = true
  } catch {
    stocks.value = []
    searched.value = true
  } finally {
    loading.value = false
  }
}

function onSelect(stock: StockInfo) {
  keyword.value = `${stock.code} ${stock.name}`
  showResults.value = false
  emit('select', stock)
}
</script>

<style scoped>
.stock-search {
  position: relative;
  width: 400px;
}

.search-results {
  position: absolute;
  top: 100%;
  left: 0;
  right: 0;
  z-index: 10;
  background: #fff;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
  max-height: 300px;
  overflow-y: auto;
  margin-top: 4px;
}

.search-item {
  padding: 8px 12px;
  cursor: pointer;
  display: flex;
  gap: 12px;
  align-items: center;
}

.search-item:hover {
  background: #f5f7fa;
}

.stock-code {
  color: #409eff;
  font-weight: 500;
  min-width: 70px;
}

.stock-name {
  color: #606266;
}

.no-results {
  padding: 12px;
  text-align: center;
  color: #909399;
}

.search-loading {
  padding: 12px;
  text-align: center;
  color: #909399;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}
</style>
