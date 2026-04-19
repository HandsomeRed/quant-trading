import axios from 'axios'
import { ElMessage } from 'element-plus'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

// 响应拦截器 — 统一错误处理
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (!error.response) {
      // 网络错误（无响应）
      ElMessage.error('网络请求失败，请检查网络连接')
      return Promise.reject(error)
    }

    const { status } = error.response

    if (status === 422) {
      // 参数校验错误，透传给表单处理
      return Promise.reject(error)
    }

    if (status === 502) {
      ElMessage.error('数据源暂时不可用，请稍后重试')
      return Promise.reject(error)
    }

    // 其他错误
    const message =
      error.response.data?.detail || '请求失败，请稍后重试'
    ElMessage.error(message)
    return Promise.reject(error)
  }
)

export default api
