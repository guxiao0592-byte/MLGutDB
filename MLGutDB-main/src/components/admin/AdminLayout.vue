<!-- src/components/admin/AdminLayout.vue -->
<template>
  <div class="admin-layout">
    <!-- 侧边栏 -->
    <div class="sidebar" :class="{ collapsed: sidebarCollapsed }">
      <div class="sidebar-header">
        <div class="logo">
          <i class="mdi mdi-shield-account"></i>
          <span v-if="!sidebarCollapsed">MLGutDB</span>
        </div>
        <el-button
            type="text"
            class="collapse-btn"
            @click="toggleSidebar"
        >
          <i :class="sidebarCollapsed ? 'mdi mdi-menu' : 'mdi mdi-chevron-left'"></i>
        </el-button>
      </div>

      <div class="admin-info" v-if="!sidebarCollapsed">
        <div class="admin-avatar">
          <i class="mdi mdi-account-circle"></i>
        </div>
        <div class="admin-details">
          <h3>{{ adminInfo.name }}</h3>
          <p>{{ adminInfo.email }}</p>
        </div>
      </div>

      <div class="sidebar-menu">
        <router-link
            v-for="item in menuItems"
            :key="item.path"
            :to="item.path"
            class="menu-item"
            active-class="active"
            exact-active-class="exact-active"
        >
          <i :class="item.icon"></i>
          <span v-if="!sidebarCollapsed">{{ item.title }}</span>
          <el-tooltip
              v-else
              :content="item.title"
              placement="right"
          >
            <span></span>
          </el-tooltip>
          <span v-if="!sidebarCollapsed && item.badge" class="badge">
            {{ item.badge }}
          </span>
        </router-link>
      </div>

      <div class="sidebar-footer" v-if="!sidebarCollapsed">
        <el-button
            type="text"
            class="logout-btn"
            @click="handleLogout"
        >
          <i class="mdi mdi-logout"></i>
          <span>退出登录</span>
        </el-button>
      </div>
    </div>

    <!-- 主内容区 -->
    <div class="main-content" :class="{ 'sidebar-collapsed': sidebarCollapsed }">
      <!-- 顶部栏 -->
      <div class="topbar">
        <div class="breadcrumb">
          <slot name="header">
            <h1>{{ pageTitle }}</h1>
          </slot>
        </div>
        <div class="topbar-actions">
          <el-button type="text" @click="goToFrontend">
            <i class="mdi mdi-home"></i>
            返回前台
          </el-button>
          <el-button type="text" @click="refreshPage">
            <i class="mdi mdi-refresh"></i>
            刷新
          </el-button>
        </div>
      </div>

      <!-- 内容 -->
      <div class="content-wrapper">
        <slot></slot>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'AdminLayout',
  props: {
    pageTitle: {
      type: String,
      default: '管理后台'
    }
  },
  data() {
    return {
      sidebarCollapsed: false,
      adminInfo: {},
      menuItems: [
        { path: '/admin/dashboard', icon: 'mdi mdi-view-dashboard', title: '仪表盘' },
        { path: '/admin/submissions', icon: 'mdi mdi-clipboard-check', title: '数据审核' },
        { path: '/admin/data', icon: 'mdi mdi-database', title: '数据管理' },
        { path: '/admin/settings', icon: 'mdi mdi-cog', title: '系统设置' }
      ]
    }
  },
  created() {
    this.loadAdminInfo()
  },
  methods: {
    loadAdminInfo() {
      const adminStr = localStorage.getItem('admin_info')
      if (adminStr) {
        this.adminInfo = JSON.parse(adminStr)
      }
    },

    toggleSidebar() {
      this.sidebarCollapsed = !this.sidebarCollapsed
    },

    handleLogout() {
      localStorage.removeItem('admin_token')
      localStorage.removeItem('admin_info')
      this.$router.push('/admin/login')
      this.$message.success('已退出登录')
    },

    goToFrontend() {
      this.$router.push('/')
    },

    refreshPage() {
      window.location.reload()
    }
  }
}
</script>

<style scoped>
.admin-layout {
  display: flex;
  min-height: 100vh;
}

/* 侧边栏样式 - 已更新为AdminDashboard的样式 */
.sidebar {
  width: 260px;
  background: white;
  box-shadow: 2px 0 10px rgba(0, 0, 0, 0.1);
  display: flex;
  flex-direction: column;
  transition: width 0.3s ease;
  position: fixed;
  height: 100vh;
  z-index: 1000;
}

.sidebar.collapsed {
  width: 80px;
}

.sidebar-header {
  padding: 1.5rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid #e9ecef;
}

.logo {
  display: flex;
  align-items: center;
  gap: 1rem;
  font-size: 1.2rem;
  font-weight: 600;
  color: #2c3e50;
}

.logo i {
  font-size: 1.8rem;
  color: #667eea;
}

.collapse-btn {
  color: #6c757d;
  font-size: 1.2rem;
}

.collapse-btn:hover {
  color: #667eea;
}

.admin-info {
  padding: 1.5rem;
  display: flex;
  align-items: center;
  gap: 1rem;
  border-bottom: 1px solid #e9ecef;
}

.admin-avatar i {
  font-size: 2.5rem;
  color: #667eea;
}

.admin-details h3 {
  margin: 0;
  font-size: 1rem;
  color: #2c3e50;
}

.admin-details p {
  margin: 0.25rem 0 0 0;
  color: #6c757d;
  font-size: 0.85rem;
}

.sidebar-menu {
  flex: 1;
  padding: 1rem 0;
  overflow-y: auto;
}

.menu-item {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 1rem 1.5rem;
  color: #6c757d;
  text-decoration: none;
  transition: all 0.3s ease;
  position: relative;
}

.menu-item:hover {
  background: #f8f9fa;
  color: #667eea;
}

.menu-item.active {
  background: rgba(102, 126, 234, 0.1);
  color: #667eea;
  border-right: 3px solid #667eea;
}

.menu-item i {
  font-size: 1.2rem;
  width: 24px;
  text-align: center;
}

.menu-item span {
  flex: 1;
  font-weight: 500;
}

.badge {
  background: #f56c6c;
  color: white;
  border-radius: 10px;
  padding: 0.25rem 0.5rem;
  font-size: 0.75rem;
  font-weight: 600;
}

.sidebar-footer {
  padding: 1.5rem;
  border-top: 1px solid #e9ecef;
}

.logout-btn {
  width: 100%;
  color: #6c757d;
  text-align: left;
  padding: 0.75rem;
}

.logout-btn:hover {
  color: #667eea;
  background: #f8f9fa;
}

.logout-btn i {
  margin-right: 0.5rem;
}

/* 主内容区 */
.main-content {
  flex: 1;
  margin-left: 260px;
  transition: margin-left 0.3s ease;
  min-height: 100vh;
  background: #f5f7fa;
}

.main-content.sidebar-collapsed {
  margin-left: 80px;
}

.topbar {
  background: white;
  padding: 1rem 2rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
  position: sticky;
  top: 0;
  z-index: 100;
}

.breadcrumb h1 {
  margin: 0;
  font-size: 1.5rem;
  font-weight: 600;
  color: #2c3e50;
}

.topbar-actions {
  display: flex;
  gap: 1rem;
}

.content-wrapper {
  padding: 2rem;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .sidebar {
    width: 0;
  }

  .sidebar.collapsed {
    width: 80px;
  }

  .main-content {
    margin-left: 0;
  }

  .main-content.sidebar-collapsed {
    margin-left: 80px;
  }

  .content-wrapper {
    padding: 1rem;
  }
}
</style>