<!-- src/views/SubmissionReview.vue -->
<template>
  <div class="submission-review-page">
    <AdminLayout>
      <template #header>
        <h1>数据审核</h1>
        <div class="header-actions">
          <el-button @click="refreshData">
            <i class="mdi mdi-refresh"></i>
            刷新
          </el-button>
          <el-button type="primary" @click="batchApprove" :disabled="selectedIds.length === 0">
            <i class="mdi mdi-check-all"></i>
            批量通过
          </el-button>
        </div>
      </template>

      <!-- 筛选条件 -->
      <el-card class="filter-card">
        <el-form :model="filterForm" inline>
          <el-form-item label="状态">
            <el-select v-model="filterForm.status" placeholder="全部状态" clearable>
              <el-option label="待审核" value="pending"></el-option>
              <el-option label="已通过" value="approved"></el-option>
              <el-option label="已拒绝" value="rejected"></el-option>
            </el-select>
          </el-form-item>

          <el-form-item label="提交时间">
            <el-date-picker
                v-model="filterForm.dateRange"
                type="daterange"
                range-separator="至"
                start-placeholder="开始日期"
                end-placeholder="结束日期"
                value-format="yyyy-MM-dd"
                format="yyyy-MM-dd"
            ></el-date-picker>
          </el-form-item>

          <el-form-item>
            <el-button type="primary" @click="search">搜索</el-button>
            <el-button @click="resetFilter">重置</el-button>
          </el-form-item>
        </el-form>
      </el-card>

      <!-- 提交列表 -->
      <el-card>
        <div slot="header">
          <div class="table-header">
            <h3>提交列表</h3>
            <span class="total-count">共 {{ pagination.total }} 条记录</span>
          </div>
        </div>


        <el-table
            :data="submissions"
            style="width: 100%"
            v-loading="loading"
            @selection-change="handleSelectionChange"
        >
          <el-table-column type="selection" width="55"></el-table-column>

          <el-table-column prop="id" label="ID" width="80" sortable></el-table-column>
          <el-table-column prop="submitter_name" label="提交者" width="120"></el-table-column>
          <el-table-column prop="submitter_email" label="邮箱" width="180"></el-table-column>
          <el-table-column prop="institution" label="机构"></el-table-column>
          <el-table-column prop="data_source" label="数据来源"></el-table-column>
          <el-table-column prop="submit_time" label="提交时间" width="180" sortable>
            <template slot-scope="scope">
              {{ formatDateTime(scope.row.submit_time) }}
            </template>
          </el-table-column>

          <el-table-column prop="status" label="状态" width="100">
            <template slot-scope="scope">
              <el-tag :type="getStatusType(scope.row.status)" size="small">
                {{ getStatusText(scope.row.status) }}
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column label="操作" width="200">
            <template slot-scope="scope">
              <el-button size="mini" @click="viewDetail(scope.row)">查看</el-button>
              <el-button size="mini" type="success" @click="approveSubmission(scope.row)" :disabled="scope.row.status !== 'pending'">
                通过
              </el-button>
              <el-button size="mini" type="danger" @click="rejectSubmission(scope.row)" :disabled="scope.row.status !== 'pending'">
                拒绝
              </el-button>
            </template>
          </el-table-column>

        </el-table>

        <!-- 分页 -->
        <div class="pagination">
          <el-pagination
              :current-page.sync="pagination.page"
              :page-size.sync="pagination.pageSize"
              :total="pagination.total"
              :page-sizes="[10, 20, 50, 100]"
              layout="total, sizes, prev, pager, next, jumper"
              @size-change="handleSizeChange"
              @current-change="handlePageChange"
          ></el-pagination>

        </div>
      </el-card>

      <!-- 查看详情对话框 -->
      <el-dialog :visible.sync="detailDialog.visible" :title="`提交详情 #${(detailDialog.data && detailDialog.data.id) || ''}`" width="800px">

      <div v-if="detailDialog.data" class="submission-detail">
          <div class="detail-section">
            <h4>提交者信息</h4>
            <div class="detail-grid">
              <div class="detail-item">
                <label>姓名：</label>
                <span>{{ detailDialog.data.submitter_name }}</span>
              </div>
              <div class="detail-item">
                <label>邮箱：</label>
                <span>{{ detailDialog.data.submitter_email }}</span>
              </div>
              <div class="detail-item">
                <label>机构：</label>
                <span>{{ detailDialog.data.institution }}</span>
              </div>
              <div class="detail-item">
                <label>提交时间：</label>
                <span>{{ formatDateTime(detailDialog.data.submit_time) }}</span>
              </div>
            </div>
          </div>

          <div class="detail-section">
            <h4>数据信息</h4>
            <div class="detail-item">
              <label>数据来源：</label>
              <span>{{ detailDialog.data.data_source }}</span>
            </div>
            <div class="detail-section">
              <h4>上传文件</h4>

              <div class="detail-item">
                <label>文件名：</label>
                <span>{{ filePreview.filename || detailDialog.data?.data_file_path || '无' }}</span>
              </div>

              <div style="margin-top: 10px;">
                <el-button
                    size="small"
                    type="primary"
                    :disabled="!detailDialog.data?.id"
                    @click="downloadFile(detailDialog.data.id)"
                >
                  下载原文件
                </el-button>
              </div>

              <div style="margin-top: 16px;">
                <div style="margin-bottom: 8px; color: #666;">
                  预览前 {{ filePreview.rows.length }} 行 / 共 {{ filePreview.totalRows }} 行
                </div>

                <el-table
                    v-loading="filePreview.loading"
                    :data="filePreview.rows"
                    style="width: 100%;"
                    height="260"
                    size="small"
                    v-if="filePreview.headers.length"
                >
                  <el-table-column
                      v-for="h in filePreview.headers"
                      :key="h"
                      :prop="h"
                      :label="h"
                      show-overflow-tooltip
                  />
                </el-table>

                <el-empty v-else description="无可预览数据（可能为空文件或解析失败）"></el-empty>
              </div>
            </div>

            <div class="detail-item">
              <label>备注：</label>
              <span>{{ detailDialog.data.notes || '无' }}</span>
            </div>
          </div>

          <div v-if="detailDialog.data.review_notes" class="detail-section">
            <h4>审核信息</h4>
            <div class="detail-item">
              <label>审核时间：</label>
              <span>{{ formatDateTime(detailDialog.data.review_time) }}</span>
            </div>
            <div class="detail-item">
              <label>审核备注：</label>
              <span>{{ detailDialog.data.review_notes }}</span>
            </div>
          </div>
        </div>

        <span slot="footer" class="dialog-footer">
  <el-button @click="detailDialog.visible = false">关闭</el-button>
  <span v-if="detailDialog.data && detailDialog.data.status === 'pending'" class="dialog-actions">
    <el-button type="success" @click="quickApprove(detailDialog.data.id)">通过</el-button>
    <el-button type="danger" @click="quickReject(detailDialog.data.id)">拒绝</el-button>
  </span>
</span>

      </el-dialog>
    </AdminLayout>
  </div>
</template>

<script>
import axios from 'axios'
import AdminLayout from '../components/admin/AdminLayout.vue'

export default {
  name: 'SubmissionReview',
  components: {
    AdminLayout
  },
  data() {
    return {
      submissions: [],
      loading: false,
      selectedIds: [],
      filterForm: {
        status: '',
        dateRange: []
      },
      pagination: {
        page: 1,
        pageSize: 20,
        total: 0
      },
      filePreview: {
        loading: false,
        filename: '',
        headers: [],
        rows: [],
        totalRows: 0,
      },
      detailDialog: {
        visible: false,
        data: null
      }
    }
  },
  created() {
    this.loadSubmissions()
  },
  methods: {
    async loadFilePreview(id) {
      this.filePreview.loading = true
      try {
        const token = localStorage.getItem('admin_token')
        const res = await axios.get(`/api/admin/submissions/${id}/file-preview`, {
          headers: { Authorization: token },
          params: { limit: 20 },
        })
        if (res.data.success) {
          const d = res.data.data
          this.filePreview.filename = d.filename
          this.filePreview.headers = d.headers || []
          this.filePreview.rows = d.preview || []
          this.filePreview.totalRows = d.total_rows || 0
        } else {
          this.$message.error(res.data.error || '预览加载失败')
        }
      } catch (e) {
        console.error(e)
        this.$message.error('预览加载失败')
      } finally {
        this.filePreview.loading = false
      }
    },

    async downloadFile(id) {
      try {
        const token = localStorage.getItem('admin_token')
        const res = await axios.get(`/api/admin/submissions/${id}/download`, {
          headers: { Authorization: token },
          responseType: 'blob',
        })

        const blob = new Blob([res.data])
        const url = window.URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url

        // 尝试用后端返回的 filename（没有就用默认名）
        a.download = this.filePreview.filename || `submission_${id}`
        a.click()
        window.URL.revokeObjectURL(url)
      } catch (e) {
        console.error(e)
        this.$message.error('下载失败')
      }
    },

    async loadSubmissions() {
      this.loading = true
      try {
        const token = localStorage.getItem('admin_token')
        const params = {
          page: this.pagination.page,
          page_size: this.pagination.pageSize,
          ...this.filterForm
        }

        // 如果有日期范围，单独处理
        if (this.filterForm.dateRange && this.filterForm.dateRange.length === 2) {
          params.start_date = this.filterForm.dateRange[0]
          params.end_date = this.filterForm.dateRange[1]
        }

        const response = await axios.get('/api/admin/submissions/all', {
          headers: { 'Authorization': token },
          params
        })

        if (response.data.success) {
          this.submissions = response.data.data
          this.pagination.total = response.data.pagination?.total || response.data.data.length
        }
      } catch (error) {
        console.error('加载提交列表失败:', error)
        this.$message.error('加载失败')
      } finally {
        this.loading = false
      }
    },

    formatDateTime(dateStr) {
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

    getStatusText(status) {
      const texts = {
        'pending': '待审核',
        'approved': '已通过',
        'rejected': '已拒绝'
      }
      return texts[status] || status
    },

    handleSelectionChange(selection) {
      this.selectedIds = selection.map(item => item.id)
    },

    async viewDetail(submission) {
      this.detailDialog.data = submission
      this.detailDialog.visible = true
      await this.loadFilePreview(submission.id)
    },


    async approveSubmission(submission) {
      try {
        const res = await this.reviewSubmission(submission.id, 'approve')
        if (res?.data?.success) {
          this.$message.success(`已通过提交 #${submission.id}`)
          this.loadSubmissions()
        } else {
          this.$message.error(res?.data?.error || '通过失败（后端未返回原因）')
        }
      } catch (error) {
        const msg =
            error?.response?.data?.error ||
            error?.response?.data?.message ||
            error?.message ||
            '通过失败'
        this.$message.error(msg)
        console.error('approveSubmission error:', error?.response?.data || error)
      }
    },


    async rejectSubmission(submission) {
      try {
        const res = await this.reviewSubmission(submission.id, 'reject')
        if (res?.data?.success) {
          this.$message.success(`已拒绝提交 #${submission.id}`)
          this.loadSubmissions()
        } else {
          this.$message.error(res?.data?.error || '拒绝失败（后端未返回原因）')
        }
      } catch (error) {
        const msg =
            error?.response?.data?.error ||
            error?.response?.data?.message ||
            error?.message ||
            '拒绝失败'
        this.$message.error(msg)
        console.error('rejectSubmission error:', error?.response?.data || error)
      }
    },


    async reviewSubmission(id, action) {
      const token = localStorage.getItem('admin_token')
      return axios.post(
          `/api/admin/submissions/${id}/review`,
          { action },
          { headers: { 'Authorization': token } }
      )
    },

    async batchApprove() {
      try {
        const token = localStorage.getItem('admin_token')
        const promises = this.selectedIds.map(id =>
            axios.post(
                `/api/admin/submissions/${id}/review`,
                { action: 'approve' },
                { headers: { 'Authorization': token } }
            )
        )

        await Promise.all(promises)
        this.$message.success(`已批量通过 ${this.selectedIds.length} 条提交`)
        this.selectedIds = []
        this.loadSubmissions()
      } catch (error) {
        this.$message.error('批量操作失败')
      }
    },

    quickApprove(id) {
      this.approveSubmission({ id })
      this.detailDialog.visible = false
    },

    quickReject(id) {
      this.rejectSubmission({ id })
      this.detailDialog.visible = false
    },

    search() {
      this.pagination.page = 1
      this.loadSubmissions()
    },

    resetFilter() {
      this.filterForm = {
        status: '',
        dateRange: []
      }
      this.search()
    },

    handleSizeChange(size) {
      this.pagination.pageSize = size
      this.loadSubmissions()
    },

    handlePageChange(page) {
      this.pagination.page = page
      this.loadSubmissions()
    },

    refreshData() {
      this.loadSubmissions()
      this.$message.success('数据已刷新')
    }
  }
}
</script>

<style scoped>
.submission-review-page {
  min-height: 100vh;
}

.header-actions {
  display: flex;
  gap: 1rem;
  align-items: center;
}

.filter-card {
  margin-bottom: 1.5rem;
}

.table-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.total-count {
  color: #6c757d;
  font-size: 0.9rem;
}

.pagination {
  margin-top: 2rem;
  text-align: right;
}

/* 详情对话框样式 */
.submission-detail {
  max-height: 60vh;
  overflow-y: auto;
}

.detail-section {
  margin-bottom: 2rem;
  padding-bottom: 1rem;
  border-bottom: 1px solid #e9ecef;
}

.detail-section:last-child {
  border-bottom: none;
}

.detail-section h4 {
  color: #2c3e50;
  margin-bottom: 1rem;
  padding-left: 0.5rem;
  border-left: 3px solid #667eea;
}

.detail-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1rem;
}

.detail-item {
  display: flex;
  flex-direction: column;
}

.detail-item label {
  font-weight: 600;
  color: #495057;
  margin-bottom: 0.25rem;
  font-size: 0.9rem;
}

.detail-item span {
  color: #6c757d;
  word-break: break-all;
}

.dialog-actions {
  display: flex;
  gap: 1rem;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .detail-grid {
    grid-template-columns: 1fr;
  }

  .header-actions {
    flex-direction: column;
    align-items: flex-start;
    gap: 0.5rem;
  }
}
</style>
