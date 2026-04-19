<template>
  <div class="strategy-config">
    <el-form label-width="100px" :disabled="loading">
      <el-form-item label="选择策略">
        <el-select
          v-model="selectedStrategy"
          placeholder="请选择策略"
          @change="onStrategyChange"
          style="width: 100%"
        >
          <el-option
            v-for="s in strategies"
            :key="s.name"
            :label="s.display_name"
            :value="s.name"
          />
        </el-select>
      </el-form-item>

      <template v-if="currentStrategy">
        <el-form-item class="strategy-desc">
          <el-text type="info">{{ currentStrategy.description }}</el-text>
        </el-form-item>

        <el-form-item
          v-for="p in currentStrategy.params"
          :key="p.name"
          :label="p.label"
        >
          <el-input-number
            v-model="paramValues[p.name]"
            :step="p.type === 'int' ? 1 : 0.01"
            :precision="p.type === 'int' ? 0 : 4"
            controls-position="right"
            style="width: 200px"
          />
          <span class="param-desc">{{ p.description }}</span>
        </el-form-item>
      </template>

      <el-form-item label="起始日期">
        <el-date-picker
          v-model="startDate"
          type="date"
          placeholder="选择起始日期"
          format="YYYY-MM-DD"
          value-format="YYYY-MM-DD"
        />
      </el-form-item>

      <el-form-item label="结束日期">
        <el-date-picker
          v-model="endDate"
          type="date"
          placeholder="选择结束日期"
          format="YYYY-MM-DD"
          value-format="YYYY-MM-DD"
        />
      </el-form-item>

      <el-form-item label="初始资金">
        <el-input-number
          v-model="initialCapital"
          :min="10000"
          :step="10000"
          :precision="0"
          controls-position="right"
          style="width: 200px"
        />
        <span class="param-desc">元</span>
      </el-form-item>

      <el-form-item>
        <el-button
          type="primary"
          :loading="loading"
          :disabled="!canRun"
          @click="onRun"
        >
          开始回测
        </el-button>
      </el-form-item>
    </el-form>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import api from '@/api/index'

interface StrategyParam {
  name: string
  label: string
  type: string
  default: number
  description: string
}

interface StrategyInfo {
  name: string
  display_name: string
  description: string
  params: StrategyParam[]
}

interface BacktestConfig {
  stock_code: string
  strategy_name: string
  strategy_params: Record<string, number>
  start_date: string
  end_date: string
  initial_capital: number
}

const props = defineProps<{
  stockCode: string
}>()

const emit = defineEmits<{
  (e: 'run', config: BacktestConfig): void
}>()

const strategies = ref<StrategyInfo[]>([])
const selectedStrategy = ref('')
const paramValues = ref<Record<string, number>>({})
const startDate = ref('')
const endDate = ref('')
const initialCapital = ref(100000)
const loading = ref(false)

const currentStrategy = computed(() =>
  strategies.value.find((s) => s.name === selectedStrategy.value)
)

const canRun = computed(() =>
  props.stockCode &&
  selectedStrategy.value &&
  startDate.value &&
  endDate.value &&
  initialCapital.value > 0
)

function onStrategyChange() {
  const s = currentStrategy.value
  if (!s) return
  const vals: Record<string, number> = {}
  for (const p of s.params) {
    vals[p.name] = p.default
  }
  paramValues.value = vals
}

function onRun() {
  emit('run', {
    stock_code: props.stockCode,
    strategy_name: selectedStrategy.value,
    strategy_params: { ...paramValues.value },
    start_date: startDate.value,
    end_date: endDate.value,
    initial_capital: initialCapital.value,
  })
}

function setLoading(val: boolean) {
  loading.value = val
}

defineExpose({ setLoading })

onMounted(async () => {
  try {
    const { data } = await api.get('/strategies')
    strategies.value = data
  } catch {
    strategies.value = []
  }
})
</script>

<style scoped>
.strategy-config {
  padding: 16px 0;
}

.param-desc {
  margin-left: 8px;
  color: #909399;
  font-size: 13px;
}

.strategy-desc {
  margin-bottom: 12px;
}
</style>
