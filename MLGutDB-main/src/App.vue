<template>
  <div id="app">
    <!-- 维护模式：显示全屏维护页面 -->
    <div v-if="maintenanceMode && !isAdminRoute" class="maintenance-container">
      <!-- 主要维护内容区域 -->
      <div class="maintenance-content">
        <div class="maintenance-card">
          <!-- 装饰性背景元素 -->
          <div class="decorative-circle circle-1"></div>
          <div class="decorative-circle circle-2"></div>
          <div class="decorative-circle circle-3"></div>

          <!-- 维护图标 -->
          <div class="maintenance-icon-wrapper">
            <div class="icon-circle">
              <i class="mdi mdi-tools"></i>
            </div>
            <div class="icon-pulse"></div>
          </div>

          <!-- 标题和信息 -->
          <div class="maintenance-header">
            <h1><span class="gradient-text">系统维护中</span></h1>

          </div>

          <!-- 维护消息 -->
          <div class="maintenance-message">
            <div class="description-box">
              <p>我们正在进行系统升级和维护，以提供更好的服务体验。</p>
              <p>在此期间，部分功能可能暂时无法正常使用，给您带来的不便敬请谅解。</p>
            </div>
          </div>

          <!-- 操作按钮 -->
          <div class="maintenance-actions">
            <el-button
                type="primary"
                @click="checkMaintenanceStatus"
                size="large"
                class="refresh-btn"
            >
              <i class="mdi mdi-refresh"></i>
              <span>刷新状态</span>

            </el-button>


          <!-- 温馨提示 -->
          <div class="tips-box">
            <div class="tip-content">
              <p><strong>温馨提示：</strong> 维护期间，您可以通过邮件与我们联系：admin@mlgutdb.com</p>
            </div>
          </div>
        </div>
      </div>
      </div>

      <!-- 底部信息 -->
      <footer class="maintenance-footer">
        <div class="footer-info">
          <span class="copyright">&copy; 2025北京科技大学化生112实验室</span>
          <span class="divider">|</span>
          <span class="copyright">联系邮箱：admin@mlgutdb.com</span>
          <span class="divider">|</span>
          <span class="contact">contact@cncb.ac.cn本页网址</span>
          <span class="divider">|</span>
          <span class="address">北京·海淀</span>
          <span class="divider admin-divider">|</span>
          <router-link class="admin-entry" to="/admin/login" aria-label="Admin Login">
            管理员
          </router-link>
        </div>
      </footer>
    </div>

    <!-- 正常模式：显示应用内容 -->
    <div v-else>
      <Header v-if="!isAdminRoute" />
      <main class="main-content">
        <router-view/>
      </main>
      <Footer v-if="!isAdminRoute" />
    </div>
  </div>
</template>

<script>
import Header from './components/Header.vue'
import Footer from './components/Footer.vue'
import axios from 'axios'

const isDevelopment = process.env.NODE_ENV === 'development'

export default {
  name: 'App',
  components: {
    Header,
    Footer
  },
  data() {
    return {
      maintenanceMode: true, // 默认显示维护页面，直到检测到服务正常
      isAdminRoute: false,
      checkInterval: null
    }
  },
  created() {
    this.checkAdminRoute()

    // 初次检查维护状态
    this.checkMaintenanceStatus()

    // 监听路由变化
    this.$router.afterEach(() => {
      this.checkAdminRoute()
    })
  },
  mounted() {
    // 每30秒检查一次维护状态
    this.checkInterval = setInterval(() => {
      if (!this.isAdminRoute) {
        this.checkMaintenanceStatus()
      }
    }, 30000)
  },
  beforeDestroy() {
    // 清除定时器
    if (this.checkInterval) {
      clearInterval(this.checkInterval)
    }
  },
  methods: {
    async checkMaintenanceStatus() {
      try {
        const response = await axios.get('/api/check-maintenance', {
          timeout: 5000 // 5秒超时
        })

        if (response.data.success) {
          // 如果API正常响应，检查维护模式
          this.maintenanceMode = response.data.maintenance_mode || false

          // 如果不再维护模式，可以刷新页面以恢复正常
          if (!this.maintenanceMode) {
            if (isDevelopment) {
              console.log('系统已恢复正常')
            }
          }
        } else {
          // API响应成功但返回错误
          this.maintenanceMode = true
        }
      } catch (error) {
        console.error('检查维护状态失败:', error)

        // 503错误或其他网络错误时，显示维护页面
        if (error.response && error.response.status === 503) {
          this.maintenanceMode = true
          if (isDevelopment) {
            console.log('检测到503错误，显示维护页面')
          }
        } else if (error.code === 'ECONNABORTED' || error.code === 'NETWORK_ERROR') {
          // 连接超时或网络错误
          this.maintenanceMode = true
          if (isDevelopment) {
            console.log('连接超时，显示维护页面')
          }
        } else {
          // 其他错误也显示维护页面
          this.maintenanceMode = true
        }
      }
    },
    checkAdminRoute() {
      // 检查当前路由是否为管理员路由
      const adminPaths = ['/admin', '/login', '/admin/login']
      this.isAdminRoute = adminPaths.some(path => this.$route.path.startsWith(path))

      // 如果是管理员路由，不显示维护页面
      if (this.isAdminRoute) {
        this.maintenanceMode = false
      }
    }
  }
}
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
  line-height: 1.6;
  color: #333;
  background: #f8f9fa;
}

#app {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.main-content {
  flex: 1;
  margin-top: 80px; /* 为固定导航栏留出空间 */
}

/* 维护页面样式 */
.maintenance-container {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

/* 主要维护内容区域 */
.maintenance-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 2rem;
  position: relative;
  overflow: hidden;
}

/* 背景装饰 */
.maintenance-content::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background:
      radial-gradient(circle at 20% 80%, rgba(255, 255, 255, 0.15) 0%, transparent 50%),
      radial-gradient(circle at 80% 20%, rgba(255, 255, 255, 0.1) 0%, transparent 50%),
      radial-gradient(circle at 50% 50%, rgba(255, 255, 255, 0.05) 0%, transparent 70%);
  pointer-events: none;
  z-index: 1;
}

.maintenance-content > div {
  background: rgba(255, 255, 255, 0.95);
  border-radius: 20px;
  padding: 3rem 4rem;
  text-align: center;
  max-width: 600px;
  width: 100%;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.2);
  animation: slideUp 0.5s ease;
  position: relative;
  z-index: 2;
  backdrop-filter: blur(10px);
  border: 1px solid rgba(255, 255, 255, 0.3);
}

@keyframes slideUp {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.maintenance-icon {
  font-size: 5rem;
  color: #667eea;
  margin-bottom: 1.5rem;
  animation: pulse 2s infinite;
}

@keyframes pulse {
  0%, 100% {
    transform: scale(1);
  }
  50% {
    transform: scale(1.05);
  }
}

.maintenance-content h1 {
  margin: 0 0 1rem 0;
  color: #2c3e50;
  font-size: 2.5rem;
  font-weight: 700;
}

.maintenance-content .message {
  color: #f56c6c;
  font-size: 1.2rem;
  margin: 0 0 1.5rem 0;
  font-weight: 600;
}

.maintenance-content .description {
  color: #666;
  line-height: 1.8;
  margin-bottom: 2.5rem;
  font-size: 1.1rem;
}

.maintenance-content .actions {
  display: flex;
  gap: 1rem;
  justify-content: center;
}

.maintenance-content .actions .el-button {
  padding: 0.8rem 2rem;
  font-size: 1.1rem;
  border-radius: 12px;
}

.maintenance-content .actions .el-button i {
  margin-right: 0.5rem;
}

/* 底部信息样式 */
.maintenance-footer {
  background: rgba(0, 0, 0, 0.2);
  color: white;
  padding: 1.5rem 0;
  position: relative;
  backdrop-filter: blur(10px);
  border-top: 1px solid rgba(255, 255, 255, 0.1);
}

.footer-info {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 1rem;
  color: rgba(255, 255, 255, 0.7);
  font-size: 0.85rem;
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 2rem;
}

.divider {
  color: rgba(255, 255, 255, 0.4);
}

.contact, .address {
  transition: color 0.3s ease;
}

.contact:hover, .address:hover {
  color: white;
}

/* 管理员入口样式 */
.admin-entry {
  color: rgba(255, 255, 255, 0.35);
  text-decoration: none;
  font-size: 0.8rem;
  letter-spacing: 0.02em;
  padding: 0.1rem 0.25rem;
  border-radius: 6px;
  transition: all 0.2s ease;
  user-select: none;
}

.admin-entry:hover {
  color: rgba(255, 255, 255, 0.85);
  background: rgba(255, 255, 255, 0.10);
}

.admin-entry:active {
  transform: translateY(1px);
}

.admin-divider {
  color: rgba(255, 255, 255, 0.25);
}

/* 响应式设计 */
@media (max-width: 768px) {
  .maintenance-content > div {
    padding: 2rem;
    margin: 1rem;
  }

  .maintenance-icon {
    font-size: 4rem;
  }

  .maintenance-content h1 {
    font-size: 2rem;
  }

  .maintenance-content .message {
    font-size: 1.1rem;
  }

  .maintenance-content .description {
    font-size: 1rem;
  }

  .footer-info {
    flex-direction: column;
    gap: 0.5rem;
    text-align: center;
    padding: 0 1rem;
  }

  .divider, .admin-divider {
    display: none;
  }
}

@media (max-width: 480px) {
  .maintenance-content > div {
    padding: 1.5rem;
  }

  .maintenance-content h1 {
    font-size: 1.8rem;
  }

  .maintenance-content .actions .el-button {
    width: 100%;
  }

  .footer-info {
    font-size: 0.8rem;
  }
}

/* 全局滚动条样式 */
::-webkit-scrollbar {
  width: 8px;
}

::-webkit-scrollbar-track {
  background: #f1f1f1;
}

::-webkit-scrollbar-thumb {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 4px;
}

::-webkit-scrollbar-thumb:hover {
  background: linear-gradient(135deg, #5a6fd8 0%, #6a42a8 100%);
}

/* 全局链接样式 */
a {
  color: inherit;
  text-decoration: none;
}

/* 全局按钮样式 */
button {
  font-family: inherit;
}

/* 响应式图片 */
img {
  max-width: 100%;
  height: auto;
}
</style>
