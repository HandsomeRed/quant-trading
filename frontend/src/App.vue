<template>
  <div id="app">
    <el-menu
      :default-active="activeRoute"
      mode="horizontal"
      router
      class="top-nav"
    >
      <el-menu-item index="/">首页</el-menu-item>
      <el-menu-item index="/backtest">回测</el-menu-item>
    </el-menu>
    <div class="main-content">
      <router-view />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const activeRoute = computed(() => route.path)
</script>

<style>
#app {
  font-family: 'Helvetica Neue', Helvetica, 'PingFang SC', 'Hiragino Sans GB',
    'Microsoft YaHei', Arial, sans-serif;
  min-width: 1280px;
}

.top-nav {
  padding: 0 20px;
}

.main-content {
  padding: 20px;
}
</style>
