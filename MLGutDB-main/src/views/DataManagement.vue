<!-- src/views/DataManagement.vue -->
<template>
  <div class="data-management-page">
    <AdminLayout>
      <template #header>
        <h1>数据管理</h1>
        <div class="header-actions">
          <el-button @click="refreshData">
            <i class="mdi mdi-refresh"></i>
            刷新
          </el-button>
          <el-button type="primary" @click="showImportDialog">
            <i class="mdi mdi-database-import"></i>
            批量导入
          </el-button>
          <el-button type="success" @click="showAddDialog">
            <i class="mdi mdi-plus"></i>
            添加记录
          </el-button>
        </div>
      </template>

      <!-- 数据筛选和搜索 -->
      <el-card class="filter-card">
        <el-form :model="filterForm" inline>
          <el-form-item label="关键词">
            <el-input
                v-model="filterForm.keyword"
                placeholder="搜索微生物名称、ID或代谢通路"
                clearable
                style="width: 320px"
                @keyup.enter="searchData"
            >
              <template #prefix>
                <i class="el-icon-search"></i>
              </template>
            </el-input>
          </el-form-item>

          <el-form-item label="丰度变化">
            <el-select
                v-model="filterForm.abundanceChange"
                placeholder="全部"
                clearable
                style="width: 140px"
            >
              <el-option label="增加" value="increased"></el-option>
              <el-option label="减少" value="decreased"></el-option>
            </el-select>
          </el-form-item>

          <el-form-item label="显著性">
            <el-select
                v-model="filterForm.significance"
                placeholder="全部"
                clearable
                style="width: 140px"
            >
              <el-option label="显著" value="significant"></el-option>
              <el-option label="不明确" value="unclear"></el-option>
              <el-option label="未知" value="unknown"></el-option>
            </el-select>
          </el-form-item>

          <el-form-item label="实验依据">
            <el-select
                v-model="filterForm.experimentalEvidence"
                placeholder="全部"
                clearable
                style="width: 160px"
            >
              <el-option label="有实验支持" value="yes"></el-option>
              <el-option label="无实验支持" value="no"></el-option>
            </el-select>
          </el-form-item>

          <el-form-item>
            <el-button type="primary" @click="searchData">搜索</el-button>
            <el-button @click="resetFilter">重置</el-button>
          </el-form-item>
        </el-form>
      </el-card>

      <!-- 数据表格 -->
      <el-card>
        <template #header>
          <div class="table-header">
            <h3>微生物数据</h3>
            <div class="table-actions">
              <el-button
                  type="danger"
                  :disabled="selectedIds.length === 0"
                  @click="batchDelete"
              >
                <i class="mdi mdi-delete"></i>
                批量删除
              </el-button>
              <el-button @click="exportData">
                <i class="mdi mdi-file-export"></i>
                导出数据
              </el-button>
            </div>
          </div>
        </template>

        <el-table
            :data="microorganisms"
            style="width: 100%"
            v-loading="loading"
            @selection-change="handleSelectionChange"
            stripe
            border
        >
          <el-table-column type="selection" width="55"></el-table-column>

          <el-table-column prop="id" label="ID" width="80" sortable></el-table-column>
          <el-table-column prop="microorganism" label="微生物名称" width="180" sortable>
            <template #default="scope">
              <div class="microorganism-name">
                <span class="name">{{ scope.row.microorganism }}</span>
                <br>
                <span class="id">ID: {{ scope.row.microorganism_id || 'N/A' }}</span>
              </div>
            </template>
          </el-table-column>

          <el-table-column prop="relative_abundance_change" label="丰度变化" width="100">
            <template #default="scope">
              <el-tag
                  :type="scope.row.relative_abundance_change === 'increased' ? 'success' : 'danger'"
                  size="small"
              >
                <i :class="scope.row.relative_abundance_change === 'increased' ? 'mdi mdi-arrow-up' : 'mdi mdi-arrow-down'"></i>
                {{ scope.row.relative_abundance_change === 'increased' ? '增加' : '减少' }}
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column prop="relevance_score" label="相关性评分" width="120" sortable>
            <template #default="scope">
              <el-progress
                  :percentage="scope.row.relevance_score"
                  :color="getScoreColor(scope.row.relevance_score)"
                  :show-text="false"
                  style="width: 80px"
              ></el-progress>
              <span style="margin-left: 8px">{{ scope.row.relevance_score }}</span>
            </template>
          </el-table-column>

          <el-table-column prop="main_pathway" label="主要代谢通路"></el-table-column>
          <el-table-column prop="main_metabolite" label="主要代谢产物" width="120"></el-table-column>

          <el-table-column prop="significance_level" label="显著性" width="100">
            <template #default="scope">
              <el-tag
                  :type="getSignificanceType(scope.row.significance_level)"
                  size="small"
              >
                {{ getSignificanceText(scope.row.significance_level) }}
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column prop="created_at" label="创建时间" width="150" sortable>
            <template #default="scope">
              {{ formatDate(scope.row.created_at) }}
            </template>
          </el-table-column>

          <el-table-column label="操作" width="180" fixed="right">
            <template #default="scope">
              <el-button-group>
                <el-button
                    size="mini"
                    type="primary"
                    @click="viewDetail(scope.row)"
                >
                  查看
                </el-button>
                <el-button
                    size="mini"
                    type="warning"
                    @click="editRecord(scope.row)"
                >
                  编辑
                </el-button>
                <el-button
                    size="mini"
                    type="danger"
                    @click="deleteRecord(scope.row.id)"
                >
                  删除
                </el-button>
              </el-button-group>
            </template>
          </el-table-column>
        </el-table>

        <!-- 分页 -->
        <div class="pagination">
          <el-pagination
              v-model:current-page="pagination.page"
              v-model:page-size="pagination.pageSize"
              :total="pagination.total"
              :page-sizes="[10, 20, 50, 100]"
              layout="total, sizes, prev, pager, next, jumper"
              @size-change="handleSizeChange"
              @current-change="handlePageChange"
          ></el-pagination>
        </div>
      </el-card>

      <!-- 添加/编辑对话框 -->
      <el-dialog
          :visible.sync="recordDialog.visible"
          :title="recordDialog.isEdit ? '编辑记录' : '添加新记录'"
          width="700px"
          @close="resetRecordForm"
      >
        <el-form
            ref="recordFormRef"
            :model="recordForm"
            :rules="recordRules"
            label-width="120px"
            :key="recordDialog.isEdit ? 'edit-form' : 'add-form'"
        >
          <el-tabs v-model="recordDialog.activeTab">
            <!-- 基本信息 -->
            <el-tab-pane label="基本信息" name="basic">
              <el-form-item label="微生物名称" prop="microorganism">
                <el-input
                    v-model="recordForm.microorganism"
                    placeholder="请输入微生物名称"
                ></el-input>
              </el-form-item>

              <el-form-item label="微生物ID" prop="microorganism_id">
                <el-input
                    v-model="recordForm.microorganism_id"
                    placeholder="NCBI ID或其他标准ID"
                ></el-input>
              </el-form-item>

              <el-form-item label="丰度变化" prop="relative_abundance_change">
                <el-radio-group v-model="recordForm.relative_abundance_change">
                  <el-radio label="increased">增加</el-radio>
                  <el-radio label="decreased">减少</el-radio>
                </el-radio-group>
              </el-form-item>

              <el-form-item label="PubMed ID">
                <el-input
                    v-model="recordForm.pubmed_id"
                    placeholder="PMID: 12345678"
                ></el-input>
              </el-form-item>
            </el-tab-pane>

            <!-- 评分和显著性 -->
            <el-tab-pane label="评分和显著性" name="score">
              <el-form-item label="相关性评分" prop="relevance_score">
                <el-slider
                    v-model="recordForm.relevance_score"
                    :min="0}
                    :max="100"
                :step="1"
                show-input
                ></el-slider>
              </el-form-item>

              <el-row :gutter="20">
                <el-col :span="12">
                  <el-form-item label="显著性水平" prop="significance_level">
                    <el-select
                        v-model="recordForm.significance_level"
                        placeholder="请选择"
                        style="width: 100%"
                    >
                      <el-option label="显著" value="significant"></el-option>
                      <el-option label="不明确" value="unclear"></el-option>
                      <el-option label="未知" value="unknown"></el-option>
                    </el-select>
                  </el-form-item>
                </el-col>
                <el-col :span="12">
                  <el-form-item label="实验依据" prop="experimental_evidence">
                    <el-select
                        v-model="recordForm.experimental_evidence"
                        placeholder="请选择"
                        style="width: 100%"
                    >
                      <el-option label="有实验支持" value="yes"></el-option>
                      <el-option label="无实验支持" value="no"></el-option>
                    </el-select>
                  </el-form-item>
                </el-col>
              </el-row>

              <el-row :gutter="20">
                <el-col :span="12">
                  <el-form-item label="倍数变化">
                    <el-input-number
                        v-model="recordForm.fold_change"
                        :min="0"
                        :step="0.1"
                        style="width: 100%"
                    ></el-input-number>
                  </el-form-item>
                </el-col>
                <el-col :span="12">
                  <el-form-item label="P值">
                    <el-input-number
                        v-model="recordForm.p_value"
                        :min="0"
                        :max="1"
                        :step="0.001"
                        style="width: 100%"
                    ></el-input-number>
                  </el-form-item>
                </el-col>
              </el-row>
            </el-tab-pane>

            <!-- 代谢信息 -->
            <el-tab-pane label="代谢信息" name="metabolism">
              <el-form-item label="主要代谢通路">
                <el-input
                    v-model="recordForm.main_pathway"
                    placeholder="如：丁酸盐代谢"
                ></el-input>
              </el-form-item>

              <el-form-item label="主要代谢产物">
                <el-input
                    v-model="recordForm.main_metabolite"
                    placeholder="如：丁酸盐"
                ></el-input>
              </el-form-item>

              <el-form-item label="备注">
                <el-input
                    v-model="recordForm.notes"
                    type="textarea"
                    :rows="3"
                    placeholder="可在此添加其他备注信息"
                ></el-input>
              </el-form-item>
            </el-tab-pane>
          </el-tabs>
        </el-form>

        <template #footer>
          <el-button @click="recordDialog.visible = false">取消</el-button>
          <el-button
              type="primary"
              @click="submitRecordForm"
              :loading="recordDialog.loading"
          >
            {{ recordDialog.isEdit ? '更新' : '创建' }}
          </el-button>
        </template>
      </el-dialog>

      <!-- 批量导入对话框 -->
      <el-dialog
          :visible.sync="importDialog.visible"
          title="批量导入数据"
          width="600px"
      >
        <div class="import-guide">
          <h4>导入说明：</h4>
          <p>1. 请使用标准格式的CSV或Excel文件</p>
          <p>2. 确保包含以下字段：微生物名称、丰度变化、相关性评分</p>
          <p>3. 文件大小不超过10MB</p>
        </div>

        <el-upload
            class="import-upload"
            drag
            :action="importUrl"
            :before-upload="beforeImport"
            :on-success="handleImportSuccess"
            :on-error="handleImportError"
            :show-file-list="false"
            accept=".csv,.xlsx,.xls"
        >
          <i class="el-icon-upload"></i>
          <div class="el-upload__text">
            将文件拖到此处，或<em>点击上传</em>
          </div>
          <div class="el-upload__tip" slot="tip">
            支持 CSV, Excel 格式
          </div>
        </el-upload>

        <div v-if="importResult" class="import-result">
          <h4>导入结果：</h4>
          <p>成功：{{ importResult.successCount }} 条</p>
          <p>失败：{{ importResult.errorCount }} 条</p>
          <div v-if="importResult.errors.length > 0">
            <p>错误详情：</p>
            <ul>
              <li v-for="(error, index) in importResult.errors" :key="index">
                {{ error }}
              </li>
            </ul>
          </div>
        </div>

        <template #footer>
          <el-button @click="importDialog.visible = false">关闭</el-button>
          <el-button
              type="primary"
              :disabled="!importResult"
              @click="confirmImport"
          >
            确认导入
          </el-button>
        </template>
      </el-dialog>
    </AdminLayout>
  </div>
</template>

<script>
import axios from 'axios'
import AdminLayout from '../components/admin/AdminLayout.vue'
import { buildApiUrl } from '@/utils/runtimeConfig'

export default {
  name: 'DataManagement',
  components: {
    AdminLayout
  },
  data() {
    return {
      microorganisms: [],
      loading: false,
      selectedIds: [],
      filterForm: {
        keyword: '',
        abundanceChange: '',
        significance: '',
        experimentalEvidence: ''
      },
      pagination: {
        page: 1,
        pageSize: 20,
        total: 0
      },
      recordDialog: {
        visible: false,
        isEdit: false,
        loading: false,
        activeTab: 'basic'
      },
      recordForm: {
        microorganism: '',
        microorganism_id: '',
        relative_abundance_change: 'increased',
        pubmed_id: '',
        relevance_score: 50,
        main_pathway: '',
        main_metabolite: '',
        experimental_evidence: 'yes',
        significance_level: 'significant',
        fold_change: null,
        p_value: null,
        notes: ''
      },
      recordRules: {
        microorganism: [
          { required: true, message: '请输入微生物名称', trigger: 'blur' }
        ],
        microorganism_id: [
          { required: true, message: '请输入微生物ID', trigger: 'blur' }
        ],
        relative_abundance_change: [
          { required: true, message: '请选择丰度变化', trigger: 'change' }
        ],
        relevance_score: [
          { required: true, message: '请输入相关性评分', trigger: 'blur' }
        ]
      },
      importDialog: {
        visible: false
      },
      importResult: null,
      importUrl: buildApiUrl('/api/microorganisms/batch')
    }
  },
  created() {
    this.loadMicroorganisms()
  },
  methods: {
    async loadMicroorganisms() {
      this.loading = true;
      try {
        // 构建查询参数 - 使用后端期望的参数名
        const params = {
          page: this.pagination.page,
          page_size: this.pagination.pageSize
        };

        // 添加筛选条件 - 参数名映射
        if (this.filterForm.keyword && this.filterForm.keyword.trim()) {
          params.microorganism = this.filterForm.keyword.trim();
        }

        if (this.filterForm.abundanceChange) {
          params.relative_abundance_change = this.filterForm.abundanceChange;
        }

        if (this.filterForm.significance) {
          params.significance_level = this.filterForm.significance;
        }

        if (this.filterForm.experimentalEvidence) {
          params.experimental_evidence = this.filterForm.experimentalEvidence;
        }

        console.log('发送到后端的参数:', params);

        const response = await axios.get('/api/microorganisms', { params });

        console.log('后端响应:', response.data);

        if (response.data.success) {
          this.microorganisms = response.data.data;
          this.pagination.total = response.data.pagination?.total || 0;
        } else {
          this.$message.error(response.data.error || '请求失败');
        }
      } catch (error) {
        console.error('加载数据失败:', error);
        console.error('错误详情:', error.response?.data);
        this.$message.error(error.response?.data?.error || '加载数据失败');
      } finally {
        this.loading = false;
      }
    },

    formatDate(dateStr) {
      if (!dateStr) return ''
      const date = new Date(dateStr)
      return date.toLocaleDateString('zh-CN')
    },

    getScoreColor(score) {
      if (score >= 80) return '#67c23a'
      if (score >= 60) return '#e6a23c'
      if (score >= 40) return '#f56c6c'
      return '#909399'
    },

    getSignificanceType(significance) {
      const types = {
        'significant': 'success',
        'unclear': 'warning',
        'unknown': 'info'
      }
      return types[significance] || 'info'
    },

    getSignificanceText(significance) {
      const texts = {
        'significant': '显著',
        'unclear': '不明确',
        'unknown': '未知'
      }
      return texts[significance] || significance
    },

    handleSelectionChange(selection) {
      this.selectedIds = selection.map(item => item.id)
    },

    searchData() {
      console.log('执行搜索，当前筛选条件:', this.filterForm);
      this.pagination.page = 1;
      this.loadMicroorganisms();
    },

    resetFilter() {
      this.filterForm = {
        keyword: '',
        abundanceChange: '',
        significance: '',
        experimentalEvidence: ''
      };
      this.pagination.page = 1;
      this.loadMicroorganisms();
    },

    handleSizeChange(size) {
      this.pagination.pageSize = size;
      this.loadMicroorganisms();
    },

    handlePageChange(page) {
      this.pagination.page = page;
      this.loadMicroorganisms();
    },

    viewDetail(record) {
      this.$router.push(`/microorganisms/${record.id}`)
    },

    showAddDialog() {
      this.recordDialog.isEdit = false
      this.recordDialog.visible = true
      this.recordDialog.activeTab = 'basic'
    },

    editRecord(record) {
      this.recordDialog.isEdit = true
      this.recordDialog.visible = true
      this.recordDialog.activeTab = 'basic'

      // 填充表单数据
      this.recordForm = {
        ...record,
        // 确保数值类型正确
        relevance_score: parseInt(record.relevance_score) || 50,
        fold_change: parseFloat(record.fold_change) || null,
        p_value: parseFloat(record.p_value) || null
      }
    },

    resetRecordForm() {
      // 清空表单数据
      this.recordForm = {
        microorganism: '',
        microorganism_id: '',
        relative_abundance_change: 'increased',
        pubmed_id: '',
        relevance_score: 50,
        main_pathway: '',
        main_metabolite: '',
        experimental_evidence: 'yes',
        significance_level: 'significant',
        fold_change: null,
        p_value: null,
        notes: ''
      };

      // 安全地重置表单验证
      this.$nextTick(() => {
        const form = this.$refs.recordFormRef;
        if (form && typeof form.resetFields === 'function') {
          form.resetFields();
        } else if (form && typeof form.clearValidate === 'function') {
          form.clearValidate();
        }
      });
    },

    async submitRecordForm() {
      try {
        const valid = await this.$refs.recordFormRef.validate()
        if (!valid) return

        this.recordDialog.loading = true

        if (this.recordDialog.isEdit) {
          // 更新记录
          const recordId = this.recordForm.id
          const updateData = { ...this.recordForm }
          delete updateData.id
          delete updateData.created_at

          await axios.put(
              `/api/microorganisms/${recordId}`,
              updateData
          )

          this.$message.success('记录更新成功')
        } else {
          // 创建新记录
          await axios.post(
              '/api/microorganisms',
              this.recordForm
          )

          this.$message.success('记录创建成功')
        }

        this.recordDialog.visible = false
        this.loadMicroorganisms()

      } catch (error) {
        console.error('保存记录失败:', error)
        this.$message.error(error.response?.data?.error || '保存失败')
      } finally {
        this.recordDialog.loading = false
      }
    },

    async deleteRecord(id) {
      try {
        await this.$confirm('确定要删除这条记录吗？', '确认删除', {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          type: 'warning'
        })

        await axios.delete(`/api/microorganisms/${id}`)

        this.$message.success('记录删除成功')
        this.loadMicroorganisms()

      } catch (error) {
        if (error !== 'cancel') {
          console.error('删除记录失败:', error)
          this.$message.error('删除失败')
        }
      }
    },

    async batchDelete() {
      if (this.selectedIds.length === 0) return

      try {
        await this.$confirm(`确定要删除选中的 ${this.selectedIds.length} 条记录吗？`, '批量删除确认', {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          type: 'warning'
        })

        await axios.delete('/api/microorganisms/batch', {
          data: { ids: this.selectedIds }
        })

        this.$message.success(`成功删除 ${this.selectedIds.length} 条记录`)
        this.selectedIds = []
        this.loadMicroorganisms()

      } catch (error) {
        if (error !== 'cancel') {
          console.error('批量删除失败:', error)
          this.$message.error('批量删除失败')
        }
      }
    },

    showImportDialog() {
      this.importDialog.visible = true
      this.importResult = null
    },

    beforeImport(file) {
      const isLt10M = file.size / 1024 / 1024 < 10
      const isAcceptFormat = ['.csv', '.xlsx', '.xls'].some(ext =>
          file.name.toLowerCase().endsWith(ext)
      )

      if (!isAcceptFormat) {
        this.$message.error('只支持 CSV, Excel 格式文件')
        return false
      }
      if (!isLt10M) {
        this.$message.error('文件大小不能超过 10MB')
        return false
      }
      return true
    },

    handleImportSuccess(response) {
      if (response.success) {
        this.importResult = response.data
        this.$message.success('文件解析成功')
      } else {
        this.$message.error('文件解析失败: ' + response.error)
      }
    },

    handleImportError(error) {
      this.$message.error('上传失败: ' + error.message)
    },

    async confirmImport() {
      if (!this.importResult) return

      try {
        this.$message.success('导入功能开发中，请使用批量创建API')
        this.importDialog.visible = false
      } catch (error) {
        this.$message.error('导入失败: ' + error.message)
      }
    },

    exportData() {
      this.$message.info('导出功能开发中')
    },

    refreshData() {
      this.loadMicroorganisms()
      this.$message.success('数据已刷新')
    }
  }
}
</script>

<style scoped>
.data-management-page {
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

.table-actions {
  display: flex;
  gap: 1rem;
}

.pagination {
  margin-top: 2rem;
  text-align: right;
}

/* 微生物名称样式 */
.microorganism-name .name {
  font-weight: 600;
  color: #2c3e50;
}

.microorganism-name .id {
  font-size: 0.85rem;
  color: #6c757d;
}

/* 导入对话框样式 */
.import-guide {
  background: #f8f9fa;
  padding: 1rem;
  border-radius: 8px;
  margin-bottom: 1.5rem;
}

.import-guide h4 {
  margin: 0 0 0.5rem 0;
  color: #2c3e50;
}

.import-guide p {
  margin: 0.25rem 0;
  color: #6c757d;
  font-size: 0.9rem;
}

.import-upload {
  margin-bottom: 1.5rem;
}

.import-result {
  background: #f8f9fa;
  padding: 1rem;
  border-radius: 8px;
  margin-top: 1.5rem;
}

.import-result h4 {
  margin: 0 0 0.5rem 0;
  color: #2c3e50;
}

.import-result p {
  margin: 0.25rem 0;
  color: #6c757d;
}

.import-result ul {
  margin: 0.5rem 0 0 0;
  padding-left: 1.5rem;
  color: #f56c6c;
}

.import-result li {
  font-size: 0.85rem;
  margin-bottom: 0.25rem;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .header-actions {
    flex-direction: column;
    align-items: flex-start;
    gap: 0.5rem;
  }

  .table-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 1rem;
  }

  .table-actions {
    width: 100%;
    justify-content: flex-end;
  }

  .filter-card .el-form-item {
    margin-bottom: 1rem;
  }
}
</style>
