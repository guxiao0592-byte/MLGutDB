<!-- src/views/AdminLogin.vue -->
<template>
  <div class="admin-login-page">
    <div class="login-container" >
      <div class="login-card">
        <div class="login-header">
          <div class="logo">
            <i class="mdi mdi-shield-account"></i>
            <h1>MLGutDB 管理后台</h1>
          </div>
          <p class="login-subtitle">阿尔茨海默病微生物数据库管理系统</p>
        </div>

        <el-form
            ref="loginFormRef"
            :model="loginForm"
            :rules="loginRules"
            class="login-form"
            @submit.native.prevent="handleLogin"
        >
          <el-form-item prop="username">
            <el-input
                v-model="loginForm.username"
                placeholder="管理员用户名"
                size="large"
                prefix-icon="el-icon-user"
            ></el-input>
          </el-form-item>

          <el-form-item prop="password">
            <el-input
                v-model="loginForm.password"
                type="password"
                placeholder="密码"
                size="large"
                prefix-icon="el-icon-lock"
                show-password
                @keyup.enter="handleLogin"
            ></el-input>
          </el-form-item>

          <el-form-item>
            <el-button
                type="primary"
                size="large"
                :loading="loading"
                @click="handleLogin"
                class="login-btn"
            >
              登录
            </el-button>
          </el-form-item>


        </el-form>

        <!-- 底部返回主页 -->
        <div class="login-footer">
          <!-- Element UI 常见写法 -->
          <el-button type="text" class="back-home-btn" @click="goHome">
            返回主页
          </el-button>

          <!-- 如果你是 Element Plus，更推荐这一行（可二选一） -->
          <!-- <el-button text class="back-home-btn" @click="goHome">返回主页</el-button> -->
        </div>
      </div>

    </div>
  </div>
</template>

<script>
import { mapActions } from 'vuex'
import axios from 'axios'
import { setTokenTimestamp } from '@/router/auth'
export default {
  name: 'AdminLogin',
  data() {
    return {
      loginForm: {
        username: '',
        password: ''
      },
      loginRules: {
        username: [
          { required: true, message: '请输入用户名', trigger: 'blur' }
        ],
        password: [
          { required: true, message: '请输入密码', trigger: 'blur' }
        ]
      },
      loading: false
    }
  },
  methods: {
    async handleLogin() {
      try {
        // 验证表单
        const valid = await this.$refs.loginFormRef.validate()
        if (!valid) return

        this.loading = true

        // 调用登录API
        const response = await axios.post('/api/admin/login', this.loginForm)

        if (response.data.success) {
          // 保存token和用户信息到localStorage
          localStorage.setItem('admin_token', response.data.data.token)
          localStorage.setItem('admin_info', JSON.stringify(response.data.data.admin))
          // 设置token时间戳
          setTokenTimestamp()
          this.$message.success('登录成功！')

          // 跳转到管理员后台
          this.$router.push('/admin/dashboard')
        } else {
          this.$message.error(response.data.error || '登录失败')
        }
      } catch (error) {
        console.error('登录错误:', error)
        this.$message.error(error.response?.data?.error || '登录失败，请检查网络连接')
      } finally {
        this.loading = false
      }
    },
    goHome() {
      this.$router.push('/') // 如果你主页路由不是 /，这里改成你的主页路径
    }
  },
  mounted() {
    if (isAuthenticated()) {
      this.$router.push('/admin/dashboard')
      return
    }
    // token 存在但无效/过期：清除，留在登录页
    if (localStorage.getItem('admin_token')) {
      clearAuthInfo()
    }
  }
}
</script>

<style scoped>
.admin-login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 2rem;
}

.login-container {
  display: flex;
  grid-template-columns: 400px 300px;
  gap: 3rem;
  align-items: center;
}

.login-card {
  background: white;
  border-radius: 20px;
  padding: 3rem;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
}

.login-header {
  text-align: center;
  margin-bottom: 2.5rem;
}

.logo {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 1rem;
  margin-bottom: 1rem;
}

.logo i {
  font-size: 2.5rem;
  color: #667eea;
}

.logo h1 {
  font-size: 1.8rem;
  font-weight: 700;
  color: #2c3e50;
  margin: 0;
}

.login-subtitle {
  color: #6c757d;
  font-size: 1rem;
  margin: 0;
}

.login-form {
  margin-top: 2rem;
}

:deep(.el-input__inner) {
  height: 50px;
  border-radius: 10px;
  border: 2px solid #e9ecef;
  transition: all 0.3s ease;
}

:deep(.el-input__inner:focus) {
  border-color: #667eea;
  box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
}

:deep(.el-input__prefix) {
  left: 15px;
}

.login-btn {
  width: 100%;
  height: 50px;
  font-size: 1.1rem;
  font-weight: 600;
  border-radius: 10px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  transition: all 0.3s ease;
}

.login-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 10px 20px rgba(102, 126, 234, 0.3);
}

.login-footer {
  margin-top: 1.5rem;
  text-align: center;
}

.demo-account {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  color: #6c757d;
  font-size: 0.9rem;
  padding: 0.75rem;
  background: #f8f9fa;
  border-radius: 8px;
}

.demo-account i {
  color: #667eea;
}

.back-home-btn {
  padding: 0;
  font-size: 0.95rem;
}

.info-card h3 {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  color: white;
  margin: 0 0 0.5rem 0;
  font-size: 1.2rem;
}

.info-card p {
  color: rgba(255, 255, 255, 0.8);
  margin: 0;
  font-size: 0.9rem;
}

/* 为每个卡片设置不同的背景 */
.info-card:nth-child(1) {
  background: linear-gradient(135deg, #ff9a9e 0%, #fad0c4 100%);
}

.info-card:nth-child(2) {
  background: linear-gradient(135deg, #a1c4fd 0%, #c2e9fb 100%);
}

.info-card:nth-child(3) {
  background: linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%);
}

/* 响应式设计 */
@media (max-width: 768px) {
  .login-container {
    grid-template-columns: 1fr;
    gap: 2rem;
  }

  .login-card {
    padding: 2rem;
  }

  .admin-login-page {
    padding: 1rem;
  }
}

@media (max-width: 480px) {
  .login-card {
    padding: 1.5rem;
  }

  .logo h1 {
    font-size: 1.5rem;
  }
}
</style>
