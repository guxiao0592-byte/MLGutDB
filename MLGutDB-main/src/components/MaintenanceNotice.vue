<!-- src/components/MaintenanceNotice.vue -->
<template>
  <div class="maintenance-page">
    <!-- 主要维护内容区域 -->
    <div class="maintenance-container">
      <div class="maintenance-content">
        <div class="maintenance-icon">
          <i class="mdi mdi-tools"></i>
        </div>
        <h1>系统维护中</h1>
        <p class="message">{{ message }}</p>
        <p class="description">
          我们正在进行系统升级和维护，以提供更好的服务。<br>
          在此期间，部分功能可能无法正常使用。
        </p>
        <div class="actions">
          <el-button type="primary" @click="checkStatus" size="large">
            <i class="mdi mdi-refresh"></i> 刷新状态
          </el-button>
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
</template>

<script>
import axios from 'axios'

export default {
  name: 'MaintenanceNotice',
  props: {
    message: {
      type: String,
      default: '系统正在维护中，请稍后再试'
    }
  },
  data() {
    return {
      maintenanceMode: true
    }
  },
  mounted() {
    this.checkMaintenance()
  },
  methods: {
    async checkMaintenance() {
      try {
        const response = await axios.get('/api/check-maintenance')
        if (response.data.success) {
          this.maintenanceMode = response.data.maintenance_mode
          if (!this.maintenanceMode) {
            // 如果维护已结束，返回正常页面
            this.$router.push('/')
          }
        }
      } catch (error) {
        console.error('检查维护状态失败:', error)
      }
    },
    async checkStatus() {
      try {
        const response = await axios.get('/api/check-maintenance')
        if (response.data.success && !response.data.maintenance_mode) {
          window.location.reload()
        } else {
          this.$message.info('系统仍在维护中')
        }
      } catch (error) {
        console.error('检查状态失败:', error)
        this.$message.error('无法检查系统状态')
      }
    }
  }
}
</script>

<style scoped>
/* 整个页面布局 */
.maintenance-page {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

/* 主要维护内容区域 */
.maintenance-container {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 2rem;
  position: relative;
  overflow: hidden;
}

/* 背景装饰 */
.maintenance-container::before {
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

.maintenance-content {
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

.message {
  color: #f56c6c;
  font-size: 1.2rem;
  margin: 0 0 1.5rem 0;
  font-weight: 600;
}

.description {
  color: #666;
  line-height: 1.8;
  margin-bottom: 2.5rem;
  font-size: 1.1rem;
}

.actions {
  display: flex;
  gap: 1rem;
  justify-content: center;
}

.actions .el-button {
  padding: 0.8rem 2rem;
  font-size: 1.1rem;
  border-radius: 12px;
}

.actions .el-button i {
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
  .maintenance-container {
    padding: 1rem;
  }

  .maintenance-content {
    padding: 2rem;
    margin: 1rem;
  }

  .maintenance-icon {
    font-size: 4rem;
  }

  .maintenance-content h1 {
    font-size: 2rem;
  }

  .message {
    font-size: 1.1rem;
  }

  .description {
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
  .maintenance-content {
    padding: 1.5rem;
  }

  .maintenance-content h1 {
    font-size: 1.8rem;
  }

  .actions .el-button {
    width: 100%;
  }

  .footer-info {
    font-size: 0.8rem;
  }
}
</style>
