import Vue from 'vue'
import VueRouter from 'vue-router'
import axios from 'axios'
import { Message } from 'element-ui'
import { isAuthenticated } from './auth'
import Home from '../views/Home.vue'
import AbundanceAnalysis from '../components/analysis/AbundanceAnalysis.vue'
import CorrelationAnalysis from '../components/analysis/CorrelationAnalysis.vue'
import DataExplorer from '../views/DataExplorer.vue'
import AnalysisPage from '../views/AnalysisPage.vue'

// 导入 analysis 目录下的页面
import DifferentialAnalysis from '../components/analysis/DifferentialAnalysis.vue'
import EnrichmentAnalysis from '../components/analysis/EnrichmentAnalysis.vue'
import NetworkAnalysis from '../components/analysis/NetworkAnalysis.vue'
import PathwayAnalysis from '../components/analysis/PathwayAnalysis.vue'
import InteractiveVisualization from '../components/analysis/InteractiveVisualization.vue'
import CustomAnalysis from '../components/analysis/CustomAnalysis.vue'

// 导入机器学习相关页面
import ClassificationAnalysis from '../components/analysis/ClassificationAnalysis.vue'
import ClusteringAnalysis from '../components/analysis/ClusteringAnalysis.vue'
import PredictionAnalysis from '../components/analysis/PredictionAnalysis.vue'

// 引入页面组件
import AdminLogin from '../views/AdminLogin.vue'
import AdminDashboard from '../views/AdminDashboard.vue'
import DataManagement from '../views/DataManagement.vue'
import AdminSettings from '../views/AdminSettings.vue'
import SubmissionReview from '../views/SubmissionReview.vue'

Vue.use(VueRouter)

const routes = [
    {
        path: '/',
        name: 'Home',
        component: Home
    },
    {
        path: '/tools',
        name: 'Tools',
        component: () => import('../views/Tools.vue')
    },
    {
        path: '/standards',
        name: 'Standards',
        component: () => import('../views/Standards.vue')
    },
    {
        path: '/nodes',
        name: 'Nodes',
        component: () => import('../views/Nodes.vue')
    },
    {
        path: '/search-results',
        name: 'SearchResults',
        component: () => import('../views/SearchResults.vue')
    },
    {
        path: '/microorganisms',
        name: 'Microorganisms',
        component: () => import('../views/Microorganisms.vue')
    },
    {
        path: '/microorganisms/profile',
        name: 'MicroorganismProfile',
        component: () => import('../views/MicroorganismProfile.vue')
    },
    // 新添加的路由
    {
        path: '/abundance-analysis',
        name: 'AbundanceAnalysis',
        component: AbundanceAnalysis
    },
    {
        path: '/correlation-analysis',
        name: 'CorrelationAnalysis',
        component: CorrelationAnalysis
    },
    {
        path: '/data-explorer',
        name: 'DataExplorer',
        component: DataExplorer
    },
    {
        path: '/analysis-page',
        name: 'AnalysisPage',
        component: AnalysisPage
    },
    {
        path: '/pathway-analysis',
        name: 'PathwayAnalysis',
        component: PathwayAnalysis
    },
    // 分析页面的具体路由
    {
        path: '/differential-analysis',
        name: 'DifferentialAnalysis',
        component: DifferentialAnalysis
    },
    {
        path: '/data-submission',
        name: 'DataSubmission',
        component: () => import('../views/DataSubmission.vue')
    },
    {
        path: '/enrichment-analysis',
        name: 'EnrichmentAnalysis',
        component: EnrichmentAnalysis
    },
    {
        path: '/network-analysis',
        name: 'NetworkAnalysis',
        component: NetworkAnalysis
    },
    // 机器学习页面路由
    {
        path: '/classification-analysis',
        name: 'ClassificationAnalysis',
        component: ClassificationAnalysis
    },
    {
        path: '/clustering-analysis',
        name: 'ClusteringAnalysis',
        component: ClusteringAnalysis
    },
    {
        path: '/prediction-analysis',
        name: 'PredictionAnalysis',
        component: PredictionAnalysis
    },
    {
        path: '/interactive-visualization',
        name: 'InteractiveVisualization',
        component: InteractiveVisualization
    },
    {
        path: '/custom-analysis',
        name: 'CustomAnalysis',
        component: CustomAnalysis
    },
    // 管理员路由
    {
        path: '/admin/login',
        name: 'AdminLogin',
        component: AdminLogin,
        meta: { requiresAuth: false }
    },
    {
        path: '/admin/dashboard',
        name: 'AdminDashboard',
        component: AdminDashboard,
        meta: { requiresAuth: true }
    },
    {
        path: '/admin/data',
        name: 'DataManagement',
        component: DataManagement,
        meta: { requiresAuth: true }
    },
    {
        path: '/admin/settings',
        name: 'AdminSettings',
        component: AdminSettings,
        meta: { requiresAuth: true }
    },
    {
        path: '/admin/submissions',
        name: 'SubmissionReview',
        component: SubmissionReview,
        meta: { requiresAuth: true }
    },

    // 重定向
    {
        path: '/admin',
        redirect: '/admin/login'
    },

    // 404 页面 - 放在最后
    {
        path: '*',
        name: 'NotFound',
        component: () => import('../views/NotFound.vue')
    }
]

const router = new VueRouter({
    mode: 'history',
    base: process.env.BASE_URL,
    routes
})

// 需要保护的公共路由（当系统处于维护模式时限制访问）
const protectedRoutes = [
    '/data-submission',
    '/search-results',
    '/data-explorer',
    '/analysis-page',
    '/abundance-analysis',
    '/correlation-analysis',
    '/differential-analysis',
    '/enrichment-analysis',
    '/network-analysis',
    '/pathway-analysis',
    '/classification-analysis',
    '/clustering-analysis',
    '/prediction-analysis',
    '/interactive-visualization',
    '/custom-analysis'
]

// 全局路由守卫
router.beforeEach(async (to, from, next) => {
    const isProtectedRoute = protectedRoutes.some(route =>
        to.path.startsWith(route)
    )
    const isAdminRoute = to.path.startsWith('/admin')

    // 检查管理员路由的认证
    if (to.meta.requiresAuth) {
        if (!isAuthenticated()) {
            return next('/admin/login')
        }
    }

    // 如果是管理员路由，直接放行
    if (isAdminRoute) {
        return next()
    }

    // 检查非管理员路由是否受维护模式影响
    if (isProtectedRoute) {
        try {
            // 检查系统维护状态
            const response = await axios.get('/api/check-maintenance')

            if (response.data.success && response.data.maintenance_mode) {
                // 显示维护消息
                Message({
                    message: '系统正在维护中，请稍后再访问',
                    type: 'warning',
                    duration: 5000,
                    showClose: true
                })

                // 重定向到首页
                return next('/')
            }
        } catch (error) {
            console.error('检查维护模式失败:', error)
            // 如果检查失败，默认允许访问
        }
    }

    next()
})

export default router
