<!-- src/views/errors/Forbidden.vue -->
<template>
  <div class="forbidden-page">
    <div class="error-container">
      <div class="error-code">
        <i class="mdi mdi-shield-lock"></i>
      </div>
      <h1>403</h1>
      <h2>禁止访问</h2>
      <p>抱歉，您没有权限访问此页面。</p>
      <div class="error-actions">
        <el-button type="primary" @click="goBack">
          返回上一页
        </el-button>
        <el-button @click="goToDashboard">
          返回仪表盘
        </el-button>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'Forbidden',
  methods: {
    goBack() {
      this.$router.go(-1)
    },
    goToDashboard() {
      this.$router.push('/admin/dashboard')
    }
  }
}
</script>

<style scoped>
.forbidden-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 2rem;
}

.error-container {
  text-align: center;
  background: white;
  padding: 3rem;
  border-radius: 20px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  max-width: 500px;
  width: 100%;
}

.error-code i {
  font-size: 5rem;
  color: #f56c6c;
  margin-bottom: 1rem;
}

.error-container h1 {
  font-size: 6rem;
  font-weight: 700;
  color: #2c3e50;
  margin: 0;
  line-height: 1;
}

.error-container h2 {
  font-size: 2rem;
  font-weight: 600;
  color: #495057;
  margin: 1rem 0;
}

.error-container p {
  color: #6c757d;
  font-size: 1.1rem;
  margin-bottom: 2rem;
}

.error-actions {
  display: flex;
  gap: 1rem;
  justify-content: center;
}

.error-actions .el-button {
  padding: 0.75rem 2rem;
}
</style>