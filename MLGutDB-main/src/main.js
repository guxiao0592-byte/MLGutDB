import Vue from 'vue'
import App from './App.vue'
import router from './router'
import { getStoredAuthToken, runtimeConfig } from './utils/runtimeConfig'

// 引入Element UI (Vue 2版本)
import ElementUI from 'element-ui'
import 'element-ui/lib/theme-chalk/index.css'

// 引入axios
import axios from 'axios'

// 引入Material Design Icons
import '@mdi/font/css/materialdesignicons.min.css'

// 原有样式引入
import 'semantic-ui-css/semantic.min.css'
import 'swiper/swiper-bundle.min.css'
import 'leaflet/dist/leaflet.css'
import 'animate.css/animate.min.css'

// 引入jQuery
import jQuery from 'jquery'
window.$ = window.jQuery = jQuery

axios.defaults.baseURL = runtimeConfig.axiosBaseURL

axios.defaults.timeout = 30000  // 30秒超时
axios.defaults.withCredentials = true  // 允许携带cookie
axios.defaults.headers.common['Content-Type'] = 'application/json'

// 请求拦截器 - 可以在这里添加token等
axios.interceptors.request.use(
    config => {
        // 从 localStorage 获取 token
        const token = getStoredAuthToken()
        if (token) {
            config.headers.Authorization = `Bearer ${token}`
        }

        if (runtimeConfig.isDevelopment) {
            console.log(`📡 [API Request] ${config.method.toUpperCase()} ${config.url}`)
        }

        return config
    },
    error => {
        console.error('❌ 请求拦截器错误:', error)
        return Promise.reject(error)
    }
)

// 响应拦截器
axios.interceptors.response.use(
    response => {
        if (runtimeConfig.isDevelopment) {
            console.log(`✅ [API Response] ${response.config.url}`, response.data)
        }
        return response
    },
    error => {
        // 统一错误处理
        if (error.response) {
            // 服务器返回了错误状态码
            const status = error.response.status
            const message = error.response.data?.error || error.response.data?.message || '服务器错误'

            console.error(`❌ API错误 [${status}]: ${message}`)

            // 根据状态码处理不同情况
            switch (status) {
                case 401:
                    console.warn('⚠️ 未授权，请重新登录')
                    // 如果是管理员页面，重定向到登录
                    if (window.location.pathname.includes('/admin')) {
                        localStorage.removeItem('admin_token')
                        localStorage.removeItem('admin_info')
                        localStorage.removeItem('token_timestamp')
                        localStorage.removeItem('adminToken')
                        window.location.href = '/admin/login'
                    }
                    break
                case 403:
                    console.warn('⚠️ 权限不足')
                    break
                case 404:
                    console.warn('⚠️ API不存在')
                    break
                case 500:
                    console.error('💥 服务器内部错误')
                    break
            }
        } else if (error.request) {
            // 请求已发送但没有收到响应
            console.error('❌ 网络错误: 无法连接到服务器')

            // 检查是否是后端服务未启动
            if (error.message.includes('Network Error')) {
                console.warn('💡 提示: 请确保后端服务已启动 (python app.py)')
            }
        } else {
            // 其他错误
            console.error('❌ 请求配置错误:', error.message)
        }

        // 显示错误提示
        if (Vue.prototype.$message) {
            Vue.prototype.$message.error('请求失败: ' + (error.response?.data?.error || error.message || '网络错误'))
        }

        return Promise.reject(error)
    }
)

// 将 axios 挂载到 Vue 原型上
Vue.prototype.$axios = axios
Vue.prototype.$http = axios  // 别名

// 全局配置提示
Vue.prototype.$showLoading = function(message = '加载中...') {
    return this.$loading({
        lock: true,
        text: message,
        spinner: 'el-icon-loading',
        background: 'rgba(0, 0, 0, 0.7)'
    })
}

Vue.prototype.$hideLoading = function(loadingInstance) {
    if (loadingInstance) {
        loadingInstance.close()
    }
}

// 使用Element UI
Vue.use(ElementUI)

if (runtimeConfig.isDevelopment) {
    Vue.config.errorHandler = function(err, vm, info) {
        console.error('🔥 Vue错误:', err)
        console.error('📝 组件:', vm?.$options?.name || '未知组件')
        console.error('ℹ️  信息:', info)

        // 显示错误提示
        if (Vue.prototype.$message) {
            Vue.prototype.$message.error(`组件错误: ${err.message}`)
        }
    }

    // 全局 API 测试函数
    window.testAPI = function() {
        console.log('🧪 开始测试API...')

        // 测试健康检查
        axios.get('/api/health')
            .then(res => console.log('✅ 健康检查:', res.data))
            .catch(err => console.error('❌ 健康检查失败:', err))

        // 测试地图API
        axios.get('/api/map/global-summary')
            .then(res => console.log('✅ 地图API:', res.data))
            .catch(err => console.error('❌ 地图API失败:', err))

        // 测试微生物API
        axios.get('/api/microorganisms?page_size=5')
            .then(res => console.log('✅ 微生物API:', res.data))
            .catch(err => console.error('❌ 微生物API失败:', err))
    }

    console.log('🚀 开发模式已启用')
    console.log('💡 提示: 使用 window.testAPI() 测试API连接')
    console.log('🌐 API基础地址:', axios.defaults.baseURL)
}

new Vue({
    router,
    render: h => h(App),

    // 全局混入，用于处理组件内的API错误
    mixins: [{
        methods: {
            $handleApiError(error, fallbackMessage = '操作失败') {
                // 这里可以统一处理组件内的API错误
                console.error('API操作失败:', error)

                const message = error.response?.data?.error ||
                    error.response?.data?.message ||
                    error.message ||
                    fallbackMessage

                if (this.$message) {
                    this.$message.error(message)
                }

                return message
            }
        }
    }]
}).$mount('#app')
