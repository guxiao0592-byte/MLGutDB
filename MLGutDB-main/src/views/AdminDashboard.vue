<!-- src/views/AdminDashboard.vue -->
<template>
  <div class="admin-dashboard">
    <!-- 侧边栏 -->
    <div class="sidebar">
      <div class="sidebar-header">
        <div class="admin-info">
          <div class="admin-avatar">
            <i class="mdi mdi-account-circle"></i>
          </div>
          <div class="admin-details">
            <h3>{{ adminInfo.name }}</h3>
            <p>{{ adminInfo.email }}</p>
          </div>
        </div>
      </div>

      <div class="sidebar-menu">
        <router-link to="/admin/dashboard" class="menu-item" exact-active-class="active">
          <i class="mdi mdi-view-dashboard"></i>
          <span>仪表盘</span>
        </router-link>

        <router-link to="/admin/submissions" class="menu-item" active-class="active">
          <i class="mdi mdi-clipboard-check"></i>
          <span>数据审核</span>
        </router-link>

        <router-link to="/admin/data" class="menu-item" active-class="active">
          <i class="mdi mdi-database"></i>
          <span>数据管理</span>
        </router-link>

        <router-link to="/admin/settings" class="menu-item" active-class="active">
          <i class="mdi mdi-cog"></i>
          <span>系统设置</span>
        </router-link>

        <div class="menu-divider"></div>

        <router-link to="/" class="menu-item">
          <i class="mdi mdi-home"></i>
          <span>返回前台</span>
        </router-link>

        <a href="#" class="menu-item" @click.prevent="handleLogout">
          <i class="mdi mdi-logout"></i>
          <span>退出登录</span>
        </a>
      </div>
    </div>

    <!-- 主内容区 -->
    <div class="main-content">
      <!-- 顶部导航 -->
      <div class="topbar">
        <div class="breadcrumb">
          <h1>{{ pageTitle }}</h1>
        </div>
        <div class="topbar-actions">
          <el-button type="text" @click="refreshData">
            <i class="mdi mdi-refresh"></i>
            刷新
          </el-button>
          <el-button type="text" @click="showNotifications">
            <i class="mdi mdi-bell"></i>
            通知
          </el-button>
        </div>
      </div>

      <!-- 统计卡片 -->
      <div class="stats-cards">
        <div class="stat-card">
          <div class="stat-icon" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);">
            <i class="mdi mdi-clipboard-text"></i>
          </div>
          <div class="stat-content">
            <h3>{{ stats.pendingSubmissions }}</h3>
            <p>待审核提交</p>
          </div>
          <router-link to="/admin/submissions" class="stat-link">查看详情 →</router-link>
        </div>

        <div class="stat-card">
          <div class="stat-icon" style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);">
            <i class="mdi mdi-database"></i>
          </div>
          <div class="stat-content">
            <h3>{{ stats.totalRecords }}</h3>
            <p>总数据记录</p>
          </div>
          <router-link to="/admin/data" class="stat-link">管理数据 →</router-link>
        </div>

        <div class="stat-card">
          <div class="stat-icon" style="background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);">
            <i class="mdi mdi-chart-line"></i>
          </div>
          <div class="stat-content">
            <h3>{{ stats.todaySubmissions }}</h3>
            <p>今日提交</p>
          </div>
          <router-link to="/admin/statistics" class="stat-link">查看分析 →</router-link>
        </div>

        <div class="stat-card">
          <div class="stat-icon" style="background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);">
            <i class="mdi mdi-account-group"></i>
          </div>
          <div class="stat-content">
            <h3>{{ stats.totalSubmitters }}</h3>
            <p>总提交用户</p>
          </div>
        </div>
      </div>

      <!-- 最近提交表格 -->
      <el-card class="recent-submissions">
        <template #header>
          <div class="card-header">
            <h3>最近的数据提交</h3>
            <el-button type="primary" size="small" @click="$router.push('/admin/submissions')">
              查看全部
            </el-button>
          </div>
        </template>

        <el-table :data="recentSubmissions" style="width: 100%" v-loading="loading">
          <el-table-column prop="id" label="ID" width="80"></el-table-column>
          <el-table-column prop="submitter_name" label="提交者" width="120"></el-table-column>
          <el-table-column prop="submitter_email" label="邮箱" width="180"></el-table-column>
          <el-table-column prop="institution" label="机构"></el-table-column>
          <el-table-column prop="submit_time" label="提交时间" width="180">
            <template #default="scope">
              {{ formatDate(scope.row.submit_time) }}
            </template>
          </el-table-column>
          <el-table-column prop="status" label="状态" width="100">
            <template #default="scope">
              <el-tag :type="getStatusType(scope.row.status)" size="small">
                {{ scope.row.status }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="120">
            <template #default="scope">
              <el-button
                  size="mini"
                  type="primary"
                  @click="reviewSubmission(scope.row)"
                  :disabled="scope.row.status !== 'pending'"
              >
                审核
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-card>

      <!-- 快速审核对话框 -->
      <el-dialog
          :visible.sync="reviewDialog.visible"
          :title="`审核提交 #${reviewDialog.id}`"
          width="600px"
      >
        <div v-if="reviewDialog.data">
          <div class="submission-detail">
            <h4>提交信息</h4>
            <p><strong>提交者：</strong>{{ reviewDialog.data.submitter_name }}</p>
            <p><strong>邮箱：</strong>{{ reviewDialog.data.submitter_email }}</p>
            <p><strong>机构：</strong>{{ reviewDialog.data.institution }}</p>
            <p><strong>数据来源：</strong>{{ reviewDialog.data.data_source }}</p>
            <p><strong>备注：</strong>{{ reviewDialog.data.notes || '无' }}</p>
          </div>

          <el-form :model="reviewForm" label-width="80px">
            <el-form-item label="审核结果">
              <el-radio-group v-model="reviewForm.action">
                <el-radio label="approve">通过</el-radio>
                <el-radio label="reject">拒绝</el-radio>
              </el-radio-group>
            </el-form-item>
            <el-form-item label="审核备注">
              <el-input
                  v-model="reviewForm.notes"
                  type="textarea"
                  :rows="3"
                  placeholder="请输入审核备注（可选）"
              ></el-input>
            </el-form-item>
          </el-form>
        </div>

        <template #footer>
          <el-button @click="reviewDialog.visible = false">取消</el-button>
          <el-button
              type="primary"
              @click="submitReview"
              :loading="reviewDialog.loading"
          >
            确认审核
          </el-button>
        </template>
      </el-dialog>
    </div>
  </div>
</template>

<script>
import axios from 'axios'

export default {
  name: 'AdminDashboard',
  data() {
    return {
      adminInfo: {},
      stats: {
        pendingSubmissions: 0,
        totalRecords: 0,
        todaySubmissions: 0,
        totalSubmitters: 0
      },
      recentSubmissions: [],
      loading: false,
      reviewDialog: {
        visible: false,
        id: null,
        data: null,
        loading: false
      },
      reviewForm: {
        action: 'approve',
        notes: ''
      }
    }
  },
  computed: {
    pageTitle() {
      return '管理员仪表盘'
    },
    pendingCount() {
      return this.stats.pendingSubmissions
    }
  },
  created() {
    this.loadAdminInfo()
    this.loadData()
  },
  methods: {
    loadAdminInfo() {
      const adminStr = localStorage.getItem('admin_info')
      if (adminStr) {
        this.adminInfo = JSON.parse(adminStr)
      }
    },

    async loadData() {
      this.loading = true
      try {
        const token = localStorage.getItem('admin_token')

        // 加载统计数据
        const [statsRes, submissionsRes] = await Promise.all([
          axios.get('/api/admin/dashboard/stats', {
            headers: { 'Authorization': token }
          }),
          axios.get('/api/admin/submissions/pending', {
            headers: { 'Authorization': token }
          })
        ])

        if (statsRes.data.success) {
          this.stats = statsRes.data.data
        }

        if (submissionsRes.data.success) {
          this.recentSubmissions = submissionsRes.data.data.slice(0, 5)
        }
      } catch (error) {
        console.error('加载数据失败:', error)
        this.$message.error('加载数据失败')
      } finally {
        this.loading = false
      }
    },

    formatDate(dateStr) {
      if (!dateStr) return ''
      const date = new Date(dateStr)
      return date.toLocaleString('zh-CN')
    },

    getStatusType(status) {
      const types = {
        'pending': 'warning',
        'approved': 'success',
        'rejected': 'danger'
      }
      return types[status] || 'info'
    },

    reviewSubmission(submission) {
      this.reviewDialog.id = submission.id
      this.reviewDialog.data = submission
      this.reviewDialog.visible = true
      this.reviewForm.action = 'approve'
      this.reviewForm.notes = ''
    },

    async submitReview() {
      if (!this.reviewDialog.id) return

      this.reviewDialog.loading = true
      try {
        const token = localStorage.getItem('admin_token')
        const response = await axios.post(
            `/api/admin/submissions/${this.reviewDialog.id}/review`,
            this.reviewForm,
            {
              headers: { 'Authorization': token }
            }
        )

        if (response.data.success) {
          this.$message.success('审核完成')
          this.reviewDialog.visible = false
          this.loadData() // 重新加载数据
        } else {
          this.$message.error(response.data.error)
        }
      } catch (error) {
        console.error('审核失败:', error)
        this.$message.error('审核失败')
      } finally {
        this.reviewDialog.loading = false
      }
    },

    refreshData() {
      this.loadData()
      this.$message.success('数据已刷新')
    },

    showNotifications() {
      this.$message.info('通知功能开发中')
    },

    handleLogout() {
      localStorage.removeItem('admin_token')
      localStorage.removeItem('admin_info')
      this.$router.push('/admin/login')
      this.$message.success('已退出登录')
    }
  }
}
</script>

<style scoped>
.admin-dashboard {
  display: flex;
  min-height: 100vh;
  background: #f5f7fa;
}

/* 侧边栏样式 */
.sidebar {
  width: 260px;
  background: white;
  box-shadow: 2px 0 10px rgba(0, 0, 0, 0.1);
  display: flex;
  flex-direction: column;
}

.sidebar-header {
  padding: 2rem;
  border-bottom: 1px solid #e9ecef;
}

.admin-info {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.admin-avatar i {
  font-size: 3rem;
  color: #667eea;
}

.admin-details h3 {
  margin: 0;
  font-size: 1.1rem;
  color: #2c3e50;
}

.admin-details p {
  margin: 0.25rem 0 0 0;
  color: #6c757d;
  font-size: 0.9rem;
}

.sidebar-menu {
  flex: 1;
  padding: 1.5rem 0;
}

.menu-item {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 1rem 2rem;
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

.menu-divider {
  height: 1px;
  background: #e9ecef;
  margin: 1rem 2rem;
}

/* 主内容区 */
.main-content {
  flex: 1;
  padding: 2rem;
  overflow-y: auto;
}

/* 顶部导航 */
.topbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 2rem;
  padding-bottom: 1.5rem;
  border-bottom: 1px solid #e9ecef;
}

.breadcrumb h1 {
  margin: 0;
  font-size: 1.8rem;
  font-weight: 700;
  color: #2c3e50;
}

.topbar-actions {
  display: flex;
  gap: 1rem;
}

/* 统计卡片 */
.stats-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 1.5rem;
  margin-bottom: 2rem;
}

.stat-card {
  background: white;
  border-radius: 12px;
  padding: 1.5rem;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
  display: flex;
  align-items: center;
  gap: 1.5rem;
  transition: transform 0.3s ease;
}

.stat-card:hover {
  transform: translateY(-5px);
}

.stat-icon {
  width: 60px;
  height: 60px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.stat-icon i {
  font-size: 2rem;
  color: white;
}

.stat-content h3 {
  margin: 0;
  font-size: 2rem;
  font-weight: 700;
  color: #2c3e50;
}

.stat-content p {
  margin: 0.25rem 0 0 0;
  color: #6c757d;
  font-size: 0.9rem;
}

.stat-link {
  margin-left: auto;
  color: #667eea;
  text-decoration: none;
  font-weight: 500;
  font-size: 0.9rem;
  transition: all 0.3s ease;
}

.stat-link:hover {
  color: #764ba2;
}

/* 最近提交表格 */
.recent-submissions {
  margin-top: 2rem;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.submission-detail {
  background: #f8f9fa;
  padding: 1rem;
  border-radius: 8px;
  margin-bottom: 1.5rem;
}

.submission-detail h4 {
  margin: 0 0 1rem 0;
  color: #2c3e50;
}

.submission-detail p {
  margin: 0.5rem 0;
  color: #495057;
}

/* 响应式设计 */
@media (max-width: 1024px) {
  .stats-cards {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 768px) {
  .admin-dashboard {
    flex-direction: column;
  }

  .sidebar {
    width: 100%;
    height: auto;
  }

  .sidebar-menu {
    display: flex;
    overflow-x: auto;
    padding: 1rem;
  }

  .menu-item {
    flex-direction: column;
    padding: 0.75rem;
    min-width: 80px;
    text-align: center;
  }

  .menu-item span {
    font-size: 0.8rem;
  }

  .menu-divider {
    display: none;
  }

  .stats-cards {
    grid-template-columns: 1fr;
  }
}
</style>
