<template>
  <nav class="simple-header">
    <div class="nav-container">
      <router-link to="/" class="logo">
        <div class="logo-wrapper">
          <div class="logo-icon">
            <img src="/img/MLGutLogo.png" alt="MLGutLogo" class="logo-image">
          </div>
          <span class="logo-text">MLGutDB</span>
        </div>
      </router-link>
      <div class="nav-links">
        <router-link to="/" class="nav-link" exact-active-class="active">
          <i class="mdi mdi-home"></i>
          <span>首页</span>
        </router-link>
        <router-link to="/microorganisms" class="nav-link" active-class="active">
          <i class="mdi mdi-bacteria"></i>
          <span>微生物数据</span>
        </router-link>
        <router-link to="/standards" class="nav-link" active-class="active">
          <i class="mdi mdi-shield-check"></i>
          <span>标准审查</span>
        </router-link>
        <router-link to="/tools" class="nav-link" active-class="active">
          <i class="mdi mdi-chart-pie"></i>
          <span>计算分析</span>
        </router-link>
        <router-link to="/data-submission" class="nav-link" active-class="active">
          <i class="mdi mdi-database-plus"></i>
          <span>数据提交</span>
        </router-link>
      </div>
    </div>
  </nav>
</template>

<script>

export default {
  name: 'SimpleHeader',
  computed: {

  }
}
</script>

<style scoped>
.simple-header {
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(20px);
  padding: 1rem 0;
  box-shadow: 0 2px 20px rgba(0,0,0,0.1);
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  z-index: 1000;
  border-bottom: 1px solid rgba(0,0,0,0.05);
}

.nav-container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 2rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.logo {
  text-decoration: none;
}

.logo-wrapper {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.logo-icon {
  width: 40px;
  height: 40px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}

.logo-image {
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.logo-text {
  font-size: 1.5rem;
  font-weight: 800;
  color: #2c3e50;
  line-height: 1;
}

.nav-links {
  display: flex;
  gap: 1rem;
}

.nav-link {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  color: #6c757d;
  text-decoration: none;
  padding: 0.75rem 1.25rem;
  border-radius: 8px;
  transition: all 0.3s ease;
  font-weight: 500;
  position: relative;
}

.nav-link:hover {
  color: #667eea;
  background: rgba(102, 126, 234, 0.1);
  transform: translateY(-1px);
}

.nav-link.active {
  color: #667eea;
  background: rgba(102, 126, 234, 0.1);
}

.nav-link i {
  font-size: 1.2rem;
  transition: transform 0.3s ease;
}

.nav-link:hover i {
  transform: scale(1.1);
}

.nav-link.active::after {
  content: '';
  position: absolute;
  bottom: -1px;
  left: 50%;
  transform: translateX(-50%);
  width: 20px;
  height: 3px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 2px;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .nav-container {
    padding: 0 1rem;
  }

  .logo-text {
    display: none;
  }

  .nav-links {
    gap: 0.5rem;
  }

  .nav-link {
    padding: 0.5rem 0.75rem;
    font-size: 0.9rem;
  }

  .nav-link span {
    display: none;
  }

  .nav-link i {
    font-size: 1.4rem;
  }
}

@media (max-width: 480px) {
  .nav-links {
    gap: 0.25rem;
  }

  .nav-link {
    padding: 0.5rem;
  }
}
</style>
