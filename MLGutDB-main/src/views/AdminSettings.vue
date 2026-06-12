<!-- src/views/AdminSettings.vue -->
<template>
  <div class="admin-settings-page">
    <AdminLayout>
      <template #header>
        <h1>系统设置</h1>
        <div class="header-actions">
          <el-button @click="refreshSettings">
            <i class="mdi mdi-refresh"></i>
            刷新
          </el-button>
          <el-button type="primary" @click="saveAllSettings" :loading="saving">
            <i class="mdi mdi-content-save"></i>
            保存所有设置
          </el-button>
        </div>
      </template>

      <!-- 设置选项卡 -->
      <el-tabs v-model="activeTab" class="settings-tabs">
        <!-- 基本设置 -->
        <el-tab-pane label="基本设置" name="basic">
          <el-card class="settings-section">
            <template #header>
              <h3>网站设置</h3>
            </template>

            <el-form :model="settings.basic" label-width="150px">
              <el-form-item label="网站名称">
                <el-input
                    v-model="settings.basic.siteName"
                    placeholder="请输入网站名称"
                ></el-input>
              </el-form-item>

              <el-form-item label="网站描述">
                <el-input
                    v-model="settings.basic.siteDescription"
                    type="textarea"
                    :rows="3"
                    placeholder="请输入网站描述"
                ></el-input>
              </el-form-item>

              <el-form-item label="联系邮箱">
                <el-input
                    v-model="settings.basic.contactEmail"
                    placeholder="请输入联系邮箱"
                ></el-input>
              </el-form-item>

              <el-form-item label="维护模式">
                <el-switch
                    v-model="settings.basic.maintenanceMode"
                    active-text="开启"
                    inactive-text="关闭"
                ></el-switch>
                <span class="form-help">开启后普通用户无法访问网站（管理员不受影响）</span>
              </el-form-item>
            </el-form>
          </el-card>
        </el-tab-pane>

        <!-- 用户管理 -->
        <el-tab-pane label="用户管理" name="users">
          <el-card class="settings-section">
            <template #header>
              <h3>管理员用户</h3>
              <el-button type="primary" size="small" @click="showAddAdminDialog" v-if="isSuperAdmin">
                <i class="mdi mdi-plus"></i>
                添加管理员
              </el-button>
            </template>

            <el-table :data="adminUsers" style="width: 100%" v-loading="loadingUsers">
              <el-table-column prop="username" label="用户名" width="120"></el-table-column>
              <el-table-column prop="name" label="姓名" width="120"></el-table-column>
              <el-table-column prop="email" label="邮箱"></el-table-column>
              <el-table-column prop="role" label="角色" width="100">
                <template #default="scope">
                  <el-tag :type="scope.row.role === 'admin' ? 'success' : 'warning'" size="small">
                    {{ scope.row.role === 'admin' ? '管理员' : '审核员' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="is_active" label="状态" width="80">
                <template #default="scope">
                  <el-tag :type="scope.row.is_active ? 'success' : 'danger'" size="small">
                    {{ scope.row.is_active ? '启用' : '禁用' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="created_at" label="创建时间" width="150">
                <template #default="scope">
                  {{ formatDate(scope.row.created_at) }}
                </template>
              </el-table-column>
              <el-table-column label="操作" width="150" v-if="isSuperAdmin">
                <template #default="scope">
                  <el-button
                      size="mini"
                      type="warning"
                      @click="editAdminUser(scope.row)"
                      :disabled="scope.row.username === 'admin'"
                  >
                    编辑
                  </el-button>
                  <el-button
                      size="mini"
                      type="danger"
                      @click="deleteAdminUser(scope.row.id)"
                      :disabled="scope.row.username === 'admin'"
                  >
                    删除
                  </el-button>
                </template>
              </el-table-column>
            </el-table>
          </el-card>
        </el-tab-pane>

        <!-- 高级设置 -->
        <el-tab-pane label="高级设置" name="advanced">
          <el-card class="settings-section">
            <template #header>
              <h3>系统维护</h3>
            </template>

            <div class="maintenance-actions">
              <el-button type="warning" @click="clearCache">
                <i class="mdi mdi-cached"></i>
                清除缓存
              </el-button>

              <el-button type="info" @click="exportDatabase">
                <i class="mdi mdi-database-export"></i>
                备份数据库
              </el-button>

              <el-button type="danger" @click="showResetDialog">
                <i class="mdi mdi-alert-circle"></i>
                重置系统
              </el-button>
            </div>

            <el-divider>系统信息</el-divider>

            <div class="system-info">
              <div class="info-item">
                <label>数据库类型：</label>
                <span>SQLite</span>
              </div>
              <div class="info-item">
                <label>数据库大小：</label>
                <span>{{ systemInfo.databaseSize }}</span>
              </div>
              <div class="info-item">
                <label>数据记录数：</label>
                <span>{{ systemInfo.recordCount }}</span>
              </div>
              <div class="info-item">
                <label>提交记录数：</label>
                <span>{{ systemInfo.submissionCount }}</span>
              </div>
              <div class="info-item">
                <label>管理员数量：</label>
                <span>{{ systemInfo.adminCount }}</span>
              </div>
              <div class="info-item">
                <label>服务器时间：</label>
                <span>{{ systemInfo.serverTime }}</span>
              </div>
            </div>
          </el-card>
        </el-tab-pane>
      </el-tabs>

      <!-- 添加/编辑管理员对话框 -->
      <el-dialog
          :visible.sync="adminDialog.visible"
          :title="adminDialog.isEdit ? '编辑管理员' : '添加管理员'"
          width="500px"
      >
        <el-form
            ref="adminFormRef"
            :model="adminForm"
            :rules="adminRules"
            label-width="100px"
        >
          <el-form-item label="用户名" prop="username">
            <el-input
                v-model="adminForm.username"
                placeholder="请输入用户名"
                :disabled="adminDialog.isEdit"
            ></el-input>
          </el-form-item>

          <el-form-item label="密码" prop="password" v-if="!adminDialog.isEdit">
            <el-input
                v-model="adminForm.password"
                type="password"
                placeholder="请输入密码（至少8位）"
                show-password
            ></el-input>
          </el-form-item>

          <el-form-item label="确认密码" prop="confirmPassword" v-if="!adminDialog.isEdit">
            <el-input
                v-model="adminForm.confirmPassword"
                type="password"
                placeholder="请确认密码"
                show-password
            ></el-input>
          </el-form-item>

          <el-form-item label="姓名" prop="name">
            <el-input
                v-model="adminForm.name"
                placeholder="请输入真实姓名"
            ></el-input>
          </el-form-item>

          <el-form-item label="邮箱" prop="email">
            <el-input
                v-model="adminForm.email"
                placeholder="请输入邮箱"
            ></el-input>
          </el-form-item>

          <el-form-item label="角色" prop="role">
            <el-select v-model="adminForm.role" placeholder="请选择角色">
              <el-option label="管理员" value="admin"></el-option>
              <el-option label="审核员" value="reviewer"></el-option>
            </el-select>
          </el-form-item>

          <el-form-item label="状态" prop="is_active" v-if="adminDialog.isEdit">
            <el-switch
                v-model="adminForm.is_active"
                active-text="启用"
                inactive-text="禁用"
            ></el-switch>
          </el-form-item>
        </el-form>

        <template #footer>
          <el-button @click="adminDialog.visible = false">取消</el-button>
          <el-button
              type="primary"
              @click="submitAdminForm"
              :loading="adminDialog.loading"
          >
            {{ adminDialog.isEdit ? '更新' : '创建' }}
          </el-button>
        </template>
      </el-dialog>
    </AdminLayout>
  </div>
</template>

<script>
import axios from 'axios'
import AdminLayout from '../components/admin/AdminLayout.vue'

export default {
  name: 'AdminSettings',
  components: {
    AdminLayout
  },
  data() {
    // 密码验证规则
    const validatePassword = (rule, value, callback) => {
      if (!value) {
        callback(new Error('请输入密码'))
      } else if (value.length < 8) {
        callback(new Error('密码长度不能小于8位'))
      } else {
        callback()
      }
    }

    const validateConfirmPassword = (rule, value, callback) => {
      if (!value) {
        callback(new Error('请确认密码'))
      } else if (value !== this.adminForm.password) {
        callback(new Error('两次输入密码不一致'))
      } else {
        callback()
      }
    }

    return {
      activeTab: 'basic',
      saving: false,
      loadingUsers: false,
      isSuperAdmin: true,
      settings: {
        basic: {
          siteName: 'MLGutDB',
          siteDescription: '阿尔茨海默病相关肠道微生物数据库',
          contactEmail: 'admin@mlgutdb.com',
          icpNumber: '',
          maintenanceMode: false
        },
        data: {
          defaultPageSize: 20,
          autoReviewThreshold: 70,
          backupFrequency: 'weekly',
          allowedFileTypes: ['csv', 'xlsx'],
          maxFileSize: 10
        },
        notifications: {
          enableEmail: false,
          smtpHost: '',
          smtpPort: 465,
          smtpEncryption: 'ssl',
          smtpFrom: '',
          smtpUsername: '',
          smtpPassword: ''
        }
      },
      adminUsers: [],
      adminDialog: {
        visible: false,
        isEdit: false,
        loading: false
      },
      adminForm: {
        id: null,
        username: '',
        password: '',
        confirmPassword: '',
        name: '',
        email: '',
        role: 'reviewer',
        is_active: true
      },
      adminRules: {
        username: [
          { required: true, message: '请输入用户名', trigger: 'blur' },
          { min: 3, max: 20, message: '长度在 3 到 20 个字符', trigger: 'blur' }
        ],
        password: [
          { required: true, trigger: 'blur', validator: validatePassword }
        ],
        confirmPassword: [
          { required: true, trigger: 'blur', validator: validateConfirmPassword }
        ],
        name: [
          { required: true, message: '请输入姓名', trigger: 'blur' }
        ],
        email: [
          { required: true, message: '请输入邮箱', trigger: 'blur' },
          { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' }
        ],
        role: [
          { required: true, message: '请选择角色', trigger: 'change' }
        ]
      },
      systemInfo: {
        databaseSize: '0 MB',
        recordCount: 0,
        submissionCount: 0,
        adminCount: 0,
        serverTime: ''
      }
    }
  },
  created() {
    this.loadSettings()
    this.loadAdminUsers()
    this.loadSystemInfo()
    this.checkAdminRole()
  },
  methods: {
    async loadSettings() {
      try {
        const token = localStorage.getItem('admin_token')

        // 从后端API加载设置
        const response = await axios.get(
            '/api/admin/settings',
            {
              headers: { 'Authorization': token }
            }
        )

        if (response.data.success) {
          this.settings = response.data.data
        }
      } catch (error) {
        console.error('加载设置失败:', error)
        // 如果API调用失败，使用默认设置
        this.$message.error('加载设置失败，使用默认设置')

        // 保留原来的本地存储逻辑作为后备
        const savedSettings = localStorage.getItem('admin_settings')
        if (savedSettings) {
          const parsed = JSON.parse(savedSettings)
          this.settings = { ...this.settings, ...parsed }
        }
      }


    },

    async saveAllSettings() {
      this.saving = true
      try {
        const token = localStorage.getItem('admin_token')

        // 调用后端API保存设置
        const response = await axios.post(
            '/api/admin/settings',
            {
              basic: this.settings.basic,
              data: this.settings.data,
              notifications: this.settings.notifications
            },
            {
              headers: { 'Authorization': token }
            }
        )

        if (response.data.success) {
          this.$message.success('设置保存成功')

          // 同时保存到本地存储作为缓存
          localStorage.setItem('admin_settings', JSON.stringify(this.settings))

          // 如果开启了维护模式，通知用户
          if (this.settings.basic.maintenanceMode) {
            this.$message.warning('维护模式已开启，普通用户将无法访问受保护的功能')
          }
        } else {
          this.$message.error(response.data.error || '保存失败')
        }
      } catch (error) {
        console.error('保存设置失败:', error)
        this.$message.error('保存失败：' + (error.response?.data?.error || error.message))

        // API调用失败时，保存到本地存储作为临时方案
        localStorage.setItem('admin_settings', JSON.stringify(this.settings))
        this.$message.info('设置已保存到本地缓存')
      } finally {
        this.saving = false
      }
    },

    async loadAdminUsers() {
      this.loadingUsers = true
      try {
        const token = localStorage.getItem('admin_token')
        const response = await axios.get(
            '/api/admin/users',
            {
              headers: { 'Authorization': token }
            }
        )

        if (response.data.success) {
          this.adminUsers = response.data.data
        } else {
          this.$message.error(response.data.error || '加载失败')
        }
      } catch (error) {
        console.error('加载管理员列表失败:', error)
        this.$message.error('加载管理员列表失败')
      } finally {
        this.loadingUsers = false
      }
    },


    async loadSystemInfo() {
      try {
        const token = localStorage.getItem('admin_token')
        const response = await axios.get(
            '/api/admin/system-info',
            {
              headers: { 'Authorization': token }
            }
        )

        if (response.data.success) {
          this.systemInfo = response.data.data
        } else {
          this.$message.error(response.data.error || '加载失败')
        }
      } catch (error) {
        console.error('加载系统信息失败:', error)
        this.$message.error('加载系统信息失败')
      }
    },

    async checkAdminRole() {
      try {
        const token = localStorage.getItem('admin_token')
        const response = await axios.get(
            '/api/admin/me',
            {
              headers: { 'Authorization': token }
            }
        )

        if (response.data.success) {
          this.isSuperAdmin = response.data.data.role === 'super_admin'
        }
      } catch (error) {
        console.error('获取管理员信息失败:', error)
      }
    },

    formatDate(dateStr) {
      if (!dateStr) return ''
      const date = new Date(dateStr)
      return date.toLocaleString('zh-CN')
    },

    showAddAdminDialog() {
      this.adminDialog.isEdit = false
      this.adminDialog.visible = true
      this.resetAdminForm()
    },

    editAdminUser(admin) {
      this.adminDialog.isEdit = true
      this.adminDialog.visible = true
      this.adminForm = {
        id: admin.id,
        username: admin.username,
        password: '',
        confirmPassword: '',
        name: admin.name || '',
        email: admin.email,
        role: admin.role,
        is_active: !!admin.is_active
      }
    },

    resetAdminForm() {
      this.adminForm = {
        id: null,
        username: '',
        password: '',
        confirmPassword: '',
        name: '',
        email: '',
        role: 'reviewer',
        is_active: true
      }
      if (this.$refs.adminFormRef) {
        this.$refs.adminFormRef.clearValidate()
      }
    },

    async submitAdminForm() {
      try {
        const valid = await this.$refs.adminFormRef.validate()
        if (!valid) return

        this.adminDialog.loading = true
        const token = localStorage.getItem('admin_token')

        let response
        if (this.adminDialog.isEdit) {
          // 更新管理员
          const formData = {
            id: this.adminForm.id,
            email: this.adminForm.email,
            name: this.adminForm.name,
            role: this.adminForm.role,
            is_active: this.adminForm.is_active ? 1 : 0
          }

          // 如果有密码则更新密码
          if (this.adminForm.password) {
            formData.password = this.adminForm.password
          }

          response = await axios.put(
              '/api/admin/users',
              formData,
              {
                headers: { 'Authorization': token }
              }
          )
        } else {
          // 创建新管理员
          response = await axios.post(
              '/api/admin/users',
              {
                username: this.adminForm.username,
                password: this.adminForm.password,
                email: this.adminForm.email,
                name: this.adminForm.name,
                role: this.adminForm.role
              },
              {
                headers: { 'Authorization': token }
              }
          )
        }

        if (response.data.success) {
          this.$message.success(response.data.message || '操作成功')
          this.adminDialog.visible = false
          this.loadAdminUsers() // 刷新列表
        } else {
          this.$message.error(response.data.error || '操作失败')
        }
      } catch (error) {
        console.error('操作失败:', error)
        this.$message.error(error.response?.data?.error || '操作失败')
      } finally {
        this.adminDialog.loading = false
      }
    },

    async deleteAdminUser(id) {
      try {
        await this.$confirm('确定要删除这个管理员吗？', '确认删除', {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          type: 'warning'
        })

        const token = localStorage.getItem('admin_token')
        const response = await axios.delete(
            `/api/admin/users?id=${id}`,
            {
              headers: { 'Authorization': token }
            }
        )

        if (response.data.success) {
          this.$message.success(response.data.message || '删除成功')
          this.loadAdminUsers() // 刷新列表
        } else {
          this.$message.error(response.data.error || '删除失败')
        }

      } catch (error) {
        if (error !== 'cancel') {
          console.error('删除失败:', error)
          this.$message.error(error.response?.data?.error || '删除失败')
        }
      }
    },

    testEmailConnection() {
      this.$message.info('邮件测试功能开发中')
    },

    clearCache() {
      localStorage.removeItem('admin_settings')
      this.$message.success('缓存已清除')
      this.loadSettings()
    },

    exportDatabase() {
      this.$message.info('数据库备份功能开发中')
    },

    showResetDialog() {
      this.$confirm('确定要重置系统吗？这将清除所有设置，但不会删除数据。', '系统重置确认', {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }).then(() => {
        this.resetSystem()
      }).catch(() => {})
    },

    resetSystem() {
      // 重置所有设置
      localStorage.removeItem('admin_settings')
      this.settings = this.$options.data().settings
      this.$message.success('系统设置已重置为默认值')
    },

    refreshSettings() {
      this.loadSettings()
      this.loadAdminUsers()
      this.loadSystemInfo()
      this.$message.success('设置已刷新')
    }
  }
}
</script>

<style scoped>
.admin-settings-page {
  min-height: 100vh;
}

.header-actions {
  display: flex;
  gap: 1rem;
  align-items: center;
}

.settings-tabs {
  margin-top: 1rem;
}

.settings-section {
  margin-bottom: 1.5rem;
}

.settings-section h3 {
  margin: 0;
  color: #2c3e50;
}

.form-help {
  margin-left: 1rem;
  color: #6c757d;
  font-size: 0.85rem;
}

.maintenance-actions {
  display: flex;
  gap: 1rem;
  margin-bottom: 2rem;
}

.system-info {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 1rem;
}

.info-item {
  display: flex;
  justify-content: space-between;
  padding: 0.75rem;
  background: #f8f9fa;
  border-radius: 8px;
}

.info-item label {
  font-weight: 600;
  color: #495057;
}

.info-item span {
  color: #6c757d;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .header-actions {
    flex-direction: column;
    align-items: flex-start;
    gap: 0.5rem;
  }

  .maintenance-actions {
    flex-direction: column;
  }

  .system-info {
    grid-template-columns: 1fr;
  }
}
</style>
