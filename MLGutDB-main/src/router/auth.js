// src/router/auth.js
const isDevelopment = process.env.NODE_ENV === 'development'

/**
 * 路由守卫 - 管理员权限验证
 */
const authGuard = (to, from, next) => {
    // 获取 token 和用户信息
    const token = localStorage.getItem('admin_token')
    const adminInfo = localStorage.getItem('admin_info')

    // 判断是否需要登录
    if (to.matched.some(record => record.meta.requiresAuth)) {
        if (!token) {
            // 没有token，重定向到登录页
            if (isDevelopment) {
                console.warn('访问需要授权的页面，但未登录，重定向到登录页')
            }
            next({
                path: '/admin/login',
                query: {
                    redirect: to.fullPath,
                    reason: '未登录'
                }
            })
        } else {
            // 有token，验证是否有效
            if (adminInfo) {
                try {
                    const admin = JSON.parse(adminInfo)
                    if (isDevelopment) {
                        console.log('当前管理员:', admin.username)
                    }
                } catch (e) {
                    console.error('解析管理员信息失败:', e)
                    // 清除无效的token和信息
                    localStorage.removeItem('admin_token')
                    localStorage.removeItem('admin_info')
                    next({
                        path: '/admin/login',
                        query: {
                            redirect: to.fullPath,
                            reason: '登录信息无效'
                        }
                    })
                    return
                }
            }

            // 检查token是否过期（简单验证）
            // 注意：这里只是前端验证，实际有效期应该在后端验证
            const tokenAge = localStorage.getItem('token_timestamp')
            if (tokenAge) {
                const age = Date.now() - parseInt(tokenAge)
                const maxAge = 12 * 60 * 60 * 1000 // 12小时

                if (age > maxAge) {
                    if (isDevelopment) {
                        console.warn('token已过期，重新登录')
                    }
                    // 清除过期token
                    localStorage.removeItem('admin_token')
                    localStorage.removeItem('admin_info')
                    localStorage.removeItem('token_timestamp')

                    next({
                        path: '/admin/login',
                        query: {
                            redirect: to.fullPath,
                            reason: '登录已过期'
                        }
                    })
                    return
                }
            }

            // 验证通过，允许访问
            next()
        }
    } else {
        // 不需要登录的页面，直接放行
        next()
    }
}

/**
 * 登录页守卫 - 如果已经登录，直接跳转到仪表盘
 */

const loginGuard = (to, from, next) => {
    if (to.path !== '/admin/login') return next()

    // ✅ 只有真的处于登录态才跳转
    if (isAuthenticated()) {
        if (isDevelopment) {
            console.log('已登录且未过期，重定向到仪表盘')
        }
        next('/admin/dashboard')
    } else {
        // 可选：顺便清理残留脏数据，避免 token 存在但 timestamp 丢了造成误判
        clearAuthInfo()
        next()
    }
}



/**
 * 角色权限检查（如果需要）
 */
const checkPermission = (to, from, next, requiredRole = 'admin') => {
    const adminInfo = localStorage.getItem('admin_info')

    if (adminInfo) {
        try {
            const admin = JSON.parse(adminInfo)

            // 检查角色权限
            if (admin.role && admin.role !== requiredRole) {
                if (isDevelopment) {
                    console.warn(`权限不足: 需要 ${requiredRole} 角色，当前为 ${admin.role}`)
                }
                next({
                    path: '/admin/403',
                    query: {
                        required: requiredRole,
                        current: admin.role
                    }
                })
                return
            }

            next()
        } catch (e) {
            console.error('检查权限时出错:', e)
            next({
                path: '/admin/login',
                query: { reason: '权限检查失败' }
            })
        }
    } else {
        next({
            path: '/admin/login',
            query: { reason: '需要重新登录' }
        })
    }
}

/**
 * 添加路由元信息处理
 */
const processMeta = (to, from, next) => {
    // 处理路由的meta信息
    if (to.meta) {
        // 设置页面标题
        if (to.meta.title) {
            document.title = `${to.meta.title} - MLGutDB 管理后台`
        } else {
            document.title = 'MLGutDB 管理后台'
        }

        // 检查是否需要特殊权限
        if (to.meta.requiredRole) {
            checkPermission(to, from, next, to.meta.requiredRole)
            return
        }
    }

    next()
}

/**
 * 保存token时间戳
 */
export const setTokenTimestamp = () => {
    localStorage.setItem('token_timestamp', Date.now().toString())
}

/**
 * 清除所有登录信息
 */
export const clearAuthInfo = () => {
    localStorage.removeItem('admin_token')
    localStorage.removeItem('admin_info')
    localStorage.removeItem('token_timestamp')
    if (isDevelopment) {
        console.log('已清除所有登录信息')
    }
}

/**
 * 检查是否已登录
 */
export const isAuthenticated = () => {
    const token = localStorage.getItem('admin_token')
    const timestamp = localStorage.getItem('token_timestamp')

    if (!token || !timestamp) {
        return false
    }

    // 检查token是否过期（前端简单检查）
    const age = Date.now() - parseInt(timestamp)
    const maxAge = 12 * 60 * 60 * 1000 // 12小时

    return age <= maxAge
}

/**
 * 获取当前管理员信息
 */
export const getAdminInfo = () => {
    const adminStr = localStorage.getItem('admin_info')
    if (adminStr) {
        try {
            return JSON.parse(adminStr)
        } catch (e) {
            return null
        }
    }
    return null
}

/**
 * 完整的路由守卫
 */
const setupGuard = (router) => {
    // 在所有路由之前执行
    router.beforeEach((to, from, next) => {
        if (isDevelopment) {
            console.log(`路由跳转: ${from.path} -> ${to.path}`)
        }

        // 首先处理登录页的特殊情况
        if (to.path === '/admin/login') {
            loginGuard(to, from, next)
            return
        }

        // 然后处理meta信息
        processMeta(to, from, next)
    })

    // 然后进行权限检查
    router.beforeEach(authGuard)

    // 路由完成后
    router.afterEach((to, from) => {
        // 记录页面访问
        if (isDevelopment) {
            console.log(`成功访问: ${to.path}`)
        }

        // 滚动到顶部
        window.scrollTo(0, 0)
    })

    // 错误处理
    router.onError((error) => {
        console.error('路由错误:', error)

        // 处理加载组件失败的情况
        const pattern = /Loading chunk (\d)+ failed/g
        const isChunkLoadFailed = error.message.match(pattern)

        if (isChunkLoadFailed) {
            window.location.reload()
        }
    })
}

export default setupGuard
