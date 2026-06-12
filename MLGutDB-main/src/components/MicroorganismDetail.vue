<template>
  <div class="microorganisms-page">
    <SimpleHeader />

    <main class="main-content">
      <!-- 页面标题区域 -->
      <section class="page-header">
        <div class="container">
          <div class="header-content">
            <div class="title-section">
              <h1 class="page-title">阿尔茨海默病相关微生物数据库</h1>
              <p class="page-subtitle">探索肠道微生物与阿尔茨海默病的关联机制</p>
            </div>
            <div class="header-actions">
              <el-button type="primary" @click="showCreateDialog = true" icon="el-icon-plus">
                新增记录
              </el-button>
              <el-button @click="showBatchDialog = true" icon="el-icon-document-add">
                批量导入
              </el-button>
              <el-button @click="exportData" icon="el-icon-download">
                导出数据
              </el-button>
            </div>
          </div>
        </div>
      </section>

      <!-- 筛选和搜索区域 -->
      <section class="filters-section">
        <div class="container">
          <el-card class="filters-card">
            <el-form :inline="true" :model="filters" class="demo-form-inline">
              <el-form-item label="微生物名称">
                <el-input
                    v-model="filters.microorganism"
                    placeholder="输入微生物名称"
                    clearable
                    @keyup.enter="loadData"
                ></el-input>
              </el-form-item>

              <el-form-item label="丰度变化">
                <el-select v-model="filters.relative_abundance_change" placeholder="选择变化方向" clearable>
                  <el-option label="增加" value="increased"></el-option>
                  <el-option label="减少" value="decreased"></el-option>
                </el-select>
              </el-form-item>

              <el-form-item label="显著性">
                <el-select v-model="filters.significance_level" placeholder="选择显著性" clearable>
                  <el-option label="显著" value="significant"></el-option>
                  <el-option label="不明确" value="unclear"></el-option>
                  <el-option label="未知" value="unknown"></el-option>
                </el-select>
              </el-form-item>

              <el-form-item label="实验依据">
                <el-select v-model="filters.experimental_evidence" placeholder="选择实验依据" clearable>
                  <el-option label="有实验支持" value="yes"></el-option>
                  <el-option label="无实验支持" value="no"></el-option>
                </el-select>
              </el-form-item>

              <el-form-item label="最小评分">
                <el-input-number
                    v-model="filters.min_score"
                    :min="0"
                    :max="100"
                    placeholder="0"
                ></el-input-number>
              </el-form-item>

              <el-form-item>
                <el-button type="primary" @click="loadData" :loading="loading" icon="el-icon-search">
                  搜索
                </el-button>
                <el-button @click="resetFilters" icon="el-icon-refresh">
                  重置
                </el-button>
                <el-button @click="showAdvancedSearch = true" icon="el-icon-search">
                  高级搜索
                </el-button>
              </el-form-item>
            </el-form>
          </el-card>
        </div>
      </section>

      <!-- 数据展示区域 -->
      <section class="data-section">
        <div class="container">
          <el-card>
            <template #header>
              <div class="table-header">
                <div class="table-info">
                  <span class="table-title">微生物数据列表</span>
                  <span class="table-stats">共 {{ pagination.total }} 条记录</span>
                </div>
                <div class="table-actions">
                  <el-button
                      size="small"
                      :disabled="selectedRows.length === 0"
                      @click="batchDelete"
                      icon="el-icon-delete"
                  >
                    批量删除 ({{ selectedRows.length }})
                  </el-button>
                  <el-button size="small" @click="loadData" icon="el-icon-refresh">
                    刷新
                  </el-button>
                </div>
              </div>
            </template>

            <el-table
                :data="tableData"
                v-loading="loading"
                style="width: 100%"
                @sort-change="handleSortChange"
                @selection-change="handleSelectionChange"
            >
              <el-table-column type="selection" width="55"></el-table-column>

              <el-table-column
                  prop="microorganism"
                  label="微生物"
                  width="180"
                  sortable
                  fixed
              >
                <template #default="scope">
                  <div class="microorganism-cell">
                    <div class="microorganism-name">{{ scope.row.microorganism }}</div>
                    <div class="microorganism-id">{{ scope.row.microorganism_id }}</div>
                  </div>
                </template>
              </el-table-column>

              <el-table-column
                  prop="relative_abundance_change"
                  label="丰度变化"
                  width="120"
                  align="center"
                  sortable
              >
                <template #default="scope">
                  <el-tag
                      :type="scope.row.relative_abundance_change === 'increased' ? 'danger' : 'success'"
                      effect="dark"
                  >
                    {{ scope.row.relative_abundance_change === 'increased' ? '增加' : '减少' }}
                  </el-tag>
                </template>
              </el-table-column>

              <el-table-column
                  prop="relevance_score"
                  label="相关性评分"
                  width="120"
                  sortable
                  align="center"
              >
                <template #default="scope">
                  <div class="score-cell">
                    <el-rate
                        v-model="scope.row.relevance_score"
                        :max="100"
                        disabled
                        show-score
                        text-color="#ff9900"
                        score-template="{value}"
                    />
                  </div>
                </template>
              </el-table-column>

              <el-table-column
                  prop="main_pathway"
                  label="主要代谢通路"
                  min-width="200"
                  show-overflow-tooltip
              >
                <template #default="scope">
                  <span v-if="scope.row.main_pathway">{{ scope.row.main_pathway }}</span>
                  <span v-else class="no-data">-</span>
                </template>
              </el-table-column>

              <el-table-column
                  prop="main_metabolite"
                  label="主要代谢产物"
                  min-width="180"
                  show-overflow-tooltip
              >
                <template #default="scope">
                  <span v-if="scope.row.main_metabolite">{{ scope.row.main_metabolite }}</span>
                  <span v-else class="no-data">-</span>
                </template>
              </el-table-column>

              <el-table-column
                  prop="significance_level"
                  label="显著性水平"
                  width="120"
                  align="center"
                  sortable
              >
                <template #default="scope">
                  <el-tag
                      :type="getSignificanceType(scope.row.significance_level)"
                      effect="light"
                  >
                    {{ getSignificanceText(scope.row.significance_level) }}
                  </el-tag>
                </template>
              </el-table-column>

              <el-table-column
                  prop="experimental_evidence"
                  label="实验依据"
                  width="100"
                  align="center"
              >
                <template #default="scope">
                  <i
                      :class="scope.row.experimental_evidence === 'yes' ? 'mdi mdi-check-circle success' : 'mdi mdi-close-circle danger'"
                      :title="scope.row.experimental_evidence === 'yes' ? '有实验支持' : '无实验支持'"
                  ></i>
                </template>
              </el-table-column>

              <el-table-column
                  label="操作"
                  width="180"
                  align="center"
                  fixed="right"
              >
                <template #default="scope">
                  <el-button
                      type="text"
                      size="small"
                      @click="viewDetail(scope.row)"
                      icon="el-icon-view"
                  >
                    详情
                  </el-button>
                  <el-button
                      type="text"
                      size="small"
                      @click="editRecord(scope.row)"
                      icon="el-icon-edit"
                  >
                    编辑
                  </el-button>
                  <el-button
                      type="text"
                      size="small"
                      @click="deleteRecord(scope.row.id)"
                      icon="el-icon-delete"
                      style="color: #f56c6c;"
                  >
                    删除
                  </el-button>
                </template>
              </el-table-column>
            </el-table>

            <!-- 分页 -->
            <div class="pagination-container">
              <el-pagination
                  @size-change="handleSizeChange"
                  @current-change="handleCurrentChange"
                  :current-page="pagination.currentPage"
                  :page-sizes="[10, 20, 50, 100]"
                  :page-size="pagination.pageSize"
                  layout="total, sizes, prev, pager, next, jumper"
                  :total="pagination.total"
              ></el-pagination>
            </div>
          </el-card>
        </div>
      </section>
    </main>

    <Footer />

    <!-- 新增/编辑对话框 -->
    <el-dialog
        :title="(editForm.id ? '编辑' : '新增') + '微生物记录'"
        :visible.sync="showCreateDialog"
        width="600px"
        @close="resetEditForm"
    >
      <el-form :model="editForm" :rules="formRules" ref="editFormRef" label-width="120px">
        <el-form-item label="微生物名称" prop="microorganism">
          <el-input v-model="editForm.microorganism" placeholder="请输入微生物名称"></el-input>
        </el-form-item>

        <el-form-item label="微生物ID" prop="microorganism_id">
          <el-input v-model="editForm.microorganism_id" placeholder="请输入微生物ID"></el-input>
        </el-form-item>

        <el-form-item label="丰度变化" prop="relative_abundance_change">
          <el-select v-model="editForm.relative_abundance_change" placeholder="请选择">
            <el-option label="增加" value="increased"></el-option>
            <el-option label="减少" value="decreased"></el-option>
          </el-select>
        </el-form-item>

        <el-form-item label="相关性评分">
          <el-input-number
              v-model="editForm.relevance_score"
              :min="0"
              :max="100"
              :step="1"
          ></el-input-number>
        </el-form-item>

        <el-form-item label="主要代谢通路">
          <el-input v-model="editForm.main_pathway" placeholder="请输入代谢通路"></el-input>
        </el-form-item>

        <el-form-item label="主要代谢产物">
          <el-input v-model="editForm.main_metabolite" placeholder="请输入代谢产物"></el-input>
        </el-form-item>

        <el-form-item label="实验依据">
          <el-radio-group v-model="editForm.experimental_evidence">
            <el-radio label="yes">有实验支持</el-radio>
            <el-radio label="no">无实验支持</el-radio>
          </el-radio-group>
        </el-form-item>

        <el-form-item label="显著性水平">
          <el-select v-model="editForm.significance_level" placeholder="请选择">
            <el-option label="显著" value="significant"></el-option>
            <el-option label="不明确" value="unclear"></el-option>
            <el-option label="未知" value="unknown"></el-option>
          </el-select>
        </el-form-item>

        <el-form-item label="PubMed ID">
          <el-input v-model="editForm.pubmed_id" placeholder="请输入PubMed文献ID"></el-input>
        </el-form-item>

        <el-form-item label="倍数变化">
          <el-input v-model="editForm.fold_change" placeholder="请输入倍数变化"></el-input>
        </el-form-item>

        <el-form-item label="P值">
          <el-input v-model="editForm.p_value" placeholder="请输入P值"></el-input>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" @click="submitForm" :loading="submitting">
          {{ editForm.id ? '更新' : '创建' }}
        </el-button>
      </template>
    </el-dialog>

    <!-- 详情对话框 -->
    <el-dialog
        :title="currentDetail ? currentDetail.microorganism + ' - 详细信息' : ''"
        :visible.sync="detailVisible"
        width="800px"
    >
      <MicroorganismDetail :data="currentDetail" v-if="currentDetail" />
    </el-dialog>

    <!-- 批量导入对话框 -->
    <el-dialog
        title="批量导入数据"
        :visible.sync="showBatchDialog"
        width="500px"
    >
      <div class="batch-import">
        <el-alert
            title="导入说明"
            type="info"
            description="请上传CSV格式的文件，包含微生物名称、微生物ID、丰度变化等字段"
            show-icon
            :closable="false"
        ></el-alert>

        <el-upload
            class="upload-demo"
            drag
            action=""
            :auto-upload="false"
            :on-change="handleFileChange"
            accept=".csv,.xlsx,.xls"
        >
          <i class="el-icon-upload"></i>
          <div class="el-upload__text">将文件拖到此处，或<em>点击上传</em></div>
          <div class="el-upload__tip" slot="tip">支持 csv/xlsx 格式文件</div>
        </el-upload>
      </div>

      <template #footer>
        <el-button @click="showBatchDialog = false">取消</el-button>
        <el-button type="primary" @click="handleBatchImport" :loading="importing">
          导入
        </el-button>
      </template>
    </el-dialog>

    <!-- 高级搜索对话框 -->
    <el-dialog
        title="高级搜索"
        :visible.sync="showAdvancedSearch"
        width="500px"
    >
      <el-form :model="advancedFilters" label-width="100px">
        <el-form-item label="代谢通路">
          <el-input v-model="advancedFilters.main_pathway" placeholder="输入代谢通路关键词"></el-input>
        </el-form-item>

        <el-form-item label="代谢产物">
          <el-input v-model="advancedFilters.main_metabolite" placeholder="输入代谢产物关键词"></el-input>
        </el-form-item>

        <el-form-item label="PubMed ID">
          <el-input v-model="advancedFilters.pubmed_id" placeholder="输入PubMed ID"></el-input>
        </el-form-item>

        <el-form-item label="创建时间">
          <el-date-picker
              v-model="advancedFilters.dateRange"
              type="daterange"
              range-separator="至"
              start-placeholder="开始日期"
              end-placeholder="结束日期"
          ></el-date-picker>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showAdvancedSearch = false">取消</el-button>
        <el-button type="primary" @click="applyAdvancedSearch">搜索</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script>
import SimpleHeader from '@/components/SimpleHeader.vue'
import Footer from '@/components/Footer.vue'
import MicroorganismDetail from '@/components/MicroorganismDetail.vue'
import { microorganismsApi } from '@/api/microorganisms'

export default {
  name: 'Microorganisms',
  components: {
    SimpleHeader,
    Footer,
    MicroorganismDetail
  },
  data() {
    return {
      loading: false,
      submitting: false,
      importing: false,
      tableData: [],
      selectedRows: [],

      // 筛选条件
      filters: {
        microorganism: '',
        relative_abundance_change: '',
        significance_level: '',
        experimental_evidence: '',
        min_score: 0
      },

      // 高级筛选
      advancedFilters: {
        main_pathway: '',
        main_metabolite: '',
        pubmed_id: '',
        dateRange: []
      },

      // 分页
      pagination: {
        currentPage: 1,
        pageSize: 20,
        total: 0
      },

      // 排序
      sort: {
        prop: 'relevance_score',
        order: 'descending'
      },

      // 对话框控制
      detailVisible: false,
      showCreateDialog: false,
      showBatchDialog: false,
      showAdvancedSearch: false,

      // 当前操作的数据
      currentDetail: null,
      editForm: {
        id: null,
        microorganism: '',
        microorganism_id: '',
        relative_abundance_change: '',
        relevance_score: 0,
        main_pathway: '',
        main_metabolite: '',
        experimental_evidence: 'yes',
        significance_level: 'significant',
        pubmed_id: '',
        fold_change: '',
        p_value: ''
      },

      // 表单验证规则
      formRules: {
        microorganism: [
          {required: true, message: '请输入微生物名称', trigger: 'blur'}
        ],
        microorganism_id: [
          {required: true, message: '请输入微生物ID', trigger: 'blur'}
        ],
        relative_abundance_change: [
          {required: true, message: '请选择丰度变化', trigger: 'change'}
        ]
      },

      // 上传的文件
      uploadFile: null
    }
  },
  computed: {
    totalCount() {
      return this.pagination.total
    },
    significantCount() {
      return this.tableData.filter(item =>
          item.significance_level === 'significant' &&
          item.experimental_evidence === 'yes'
      ).length
    }
  },
  mounted() {
    this.loadData()
  },
  methods: {
    // 加载数据
    async loadData() {
      this.loading = true
      try {
        console.log('=== 开始加载数据 ===')

        const params = {
          page: this.pagination.currentPage,
          page_size: this.pagination.pageSize,
          ...this.filters,
          sort_by: this.sort.prop,
          sort_order: this.sort.order
        }

        console.log('请求参数:', JSON.stringify(params, null, 2))

        const response = await microorganismsApi.getList(params)
        console.log('API响应数据:', response)

        if (response.success) {
          this.tableData = response.data
          this.pagination.total = response.pagination.total
          console.log(`数据加载成功: ${this.tableData.length} 条记录`)
          this.$message.success('数据加载成功')
        } else {
          console.error('API返回业务错误:', response.error)
          this.$message.error('加载数据失败: ' + response.error)
        }

      } catch (error) {
        console.error('=== 加载数据异常 ===')
        console.error('错误对象:', error)

        // 详细错误信息
        if (error.code) {
          console.error('错误代码:', error.code)
        }
        if (error.message) {
          console.error('错误消息:', error.message)
        }
        if (error.response) {
          // 服务器响应了错误状态码
          console.error('响应状态:', error.response.status)
          console.error('响应数据:', error.response.data)
          console.error('响应头:', error.response.headers)
          this.$message.error(`服务器错误: ${error.response.status} - ${error.response.data?.error || error.response.statusText}`)
        } else if (error.request) {
          // 请求已发出但没有收到响应
          console.error('请求对象:', error.request)
          console.error('无响应 received - 可能的原因:')
          console.error('1. 后端服务未运行')
          console.error('2. 网络连接问题')
          console.error('3. CORS跨域问题')
          console.error('4. 防火墙阻止')
          this.$message.error('无法连接到服务器，请检查后端服务是否正常运行')
        } else {
          // 其他错误
          console.error('其他错误:', error.message)
          this.$message.error('加载数据失败: ' + error.message)
        }
      } finally {
        this.loading = false
        console.log('=== 加载数据结束 ===')
      }
    },

    // 分页处理
    handleSizeChange(size) {
      this.pagination.pageSize = size
      this.pagination.currentPage = 1
      this.loadData()
    },

    handleCurrentChange(page) {
      this.pagination.currentPage = page
      this.loadData()
    },

    // 排序处理
    handleSortChange({prop, order}) {
      this.sort.prop = prop
      this.sort.order = order
      this.loadData()
    },

    // 选择行
    handleSelectionChange(selection) {
      this.selectedRows = selection
    },

    // 重置筛选
    resetFilters() {
      this.filters = {
        microorganism: '',
        relative_abundance_change: '',
        significance_level: '',
        experimental_evidence: '',
        min_score: 0
      }
      this.advancedFilters = {
        main_pathway: '',
        main_metabolite: '',
        pubmed_id: '',
        dateRange: []
      }
      this.pagination.currentPage = 1
      this.loadData()
    },

    // 应用高级搜索
    applyAdvancedSearch() {
      this.showAdvancedSearch = false
      this.pagination.currentPage = 1
      this.loadData()
    },

    // 查看详情
    viewDetail(row) {
      this.currentDetail = row
      this.detailVisible = true
    },

    // 编辑记录
    editRecord(row) {
      this.editForm = {...row}
      this.showCreateDialog = true
    },

    // 删除记录
    async deleteRecord(id) {
      try {
        await this.$confirm('确定要删除这条记录吗？', '提示', {
          type: 'warning'
        })

        const response = await microorganismsApi.delete(id)
        if (response.success) {
          this.$message.success('删除成功')
          this.loadData()
        } else {
          this.$message.error('删除失败: ' + response.error)
        }
      } catch (error) {
        if (error !== 'cancel') {
          this.$message.error('删除失败: ' + error.message)
        }
      }
    },

    // 批量删除
    async batchDelete() {
      if (this.selectedRows.length === 0) return

      try {
        await this.$confirm(`确定要删除选中的 ${this.selectedRows.length} 条记录吗？`, '提示', {
          type: 'warning'
        })

        const ids = this.selectedRows.map(row => row.id)
        const response = await microorganismsApi.batchDelete(ids)

        if (response.success) {
          this.$message.success(`成功删除 ${response.data.deleted_count} 条记录`)
          this.selectedRows = []
          this.loadData()
        } else {
          this.$message.error('批量删除失败: ' + response.error)
        }
      } catch (error) {
        if (error !== 'cancel') {
          this.$message.error('批量删除失败: ' + error.message)
        }
      }
    },

    // 提交表单（新增/编辑）
    async submitForm() {
      this.$refs.editFormRef.validate(async (valid) => {
        if (!valid) return

        this.submitting = true
        try {
          let response
          if (this.editForm.id) {
            // 更新
            response = await microorganismsApi.update(this.editForm.id, this.editForm)
          } else {
            // 新增
            response = await microorganismsApi.create(this.editForm)
          }

          if (response.success) {
            this.$message.success(this.editForm.id ? '更新成功' : '创建成功')
            this.showCreateDialog = false
            this.loadData()
          } else {
            this.$message.error((this.editForm.id ? '更新' : '创建') + '失败: ' + response.error)
          }
        } catch (error) {
          this.$message.error((this.editForm.id ? '更新' : '创建') + '失败: ' + error.message)
        } finally {
          this.submitting = false
        }
      })
    },

    // 重置表单
    resetEditForm() {
      this.editForm = {
        id: null,
        microorganism: '',
        microorganism_id: '',
        relative_abundance_change: '',
        relevance_score: 0,
        main_pathway: '',
        main_metabolite: '',
        experimental_evidence: 'yes',
        significance_level: 'significant',
        pubmed_id: '',
        fold_change: '',
        p_value: ''
      }
      if (this.$refs.editFormRef) {
        this.$refs.editFormRef.clearValidate()
      }
    },

    // 文件上传处理
    handleFileChange(file) {
      this.uploadFile = file.raw
    },

    // 批量导入
    async handleBatchImport() {
      if (!this.uploadFile) {
        this.$message.warning('请先选择文件')
        return
      }

      this.importing = true
      try {
        // 这里实现文件解析和批量导入逻辑
        // 由于文件解析需要额外库，这里先模拟成功
        this.$message.success('批量导入功能开发中...')
        this.showBatchDialog = false
      } catch (error) {
        this.$message.error('导入失败: ' + error.message)
      } finally {
        this.importing = false
      }
    },

    // 导出数据
    async exportData() {
      try {
        // 获取所有数据
        const response = await microorganismsApi.getList({
          page_size: 10000
        })

        if (response.success) {
          this.downloadCSV(response.data, 'mlgutdb_microorganisms.csv')
          this.$message.success('导出成功')
        } else {
          this.$message.error('导出失败: ' + response.error)
        }
      } catch (error) {
        this.$message.error('导出失败: ' + error.message)
      }
    },

    // 下载CSV
    downloadCSV(data, filename = 'data.csv') {
      if (!data || data.length === 0) {
        this.$message.warning('没有数据可导出')
        return
      }

      const headers = Object.keys(data[0])
      let csvContent = '\uFEFF' + headers.join(',') + '\n'

      data.forEach(item => {
        const row = headers.map(header => {
          let value = item[header] || ''
          if (typeof value === 'string' && value.includes(',')) {
            value = `"${value}"`
          }
          return value
        })
        csvContent += row.join(',') + '\n'
      })

      const blob = new Blob([csvContent], {type: 'text/csv;charset=utf-8;'})
      const link = document.createElement('a')
      const url = URL.createObjectURL(blob)

      link.setAttribute('href', url)
      link.setAttribute('download', filename)
      link.style.visibility = 'hidden'

      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
    },

    // 工具函数
    getSignificanceType(level) {
      const types = {
        significant: 'success',
        unclear: 'warning',
        unknown: 'info'
      }
      return types[level] || 'info'
    },

    getSignificanceText(level) {
      const texts = {
        significant: '显著',
        unclear: '不明确',
        unknown: '未知'
      }
      return texts[level] || level
    }
  }
}
</script>

<style scoped>
.microorganisms-page {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.main-content {
  flex: 1;
  margin-top: 80px;
}

/* 页面标题区域 */
.page-header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 2rem 0;
  color: white;
  position: relative;
  overflow: hidden;
}

.page-header::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-image: radial-gradient(circle at 20% 80%, rgba(120, 119, 198, 0.3) 0%, transparent 50%),
  radial-gradient(circle at 80% 20%, rgba(255, 119, 198, 0.3) 0%, transparent 50%);
  pointer-events: none;
}

.header-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
  position: relative;
  z-index: 2;
}

.title-section {
  flex: 1;
}

.page-title {
  font-size: 2.2rem;
  font-weight: 700;
  margin-bottom: 0.5rem;
}

.page-subtitle {
  font-size: 1.1rem;
  opacity: 0.9;
}

.header-actions {
  display: flex;
  gap: 1rem;
}

/* 筛选区域 */
.filters-section {
  padding: 1.5rem 0;
  background: #f8f9fa;
}

.filters-card {
  border: none;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

/* 数据表格区域 */
.data-section {
  padding: 1.5rem 0 3rem;
}

.container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 2rem;
}

.table-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.table-info {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.table-title {
  font-size: 1.2rem;
  font-weight: 600;
  color: #303133;
}

.table-stats {
  font-size: 0.9rem;
  color: #909399;
}

.table-actions {
  display: flex;
  gap: 0.5rem;
}

.microorganism-cell {
  line-height: 1.4;
}

.microorganism-name {
  font-weight: 600;
  color: #303133;
}

.microorganism-id {
  font-size: 0.85rem;
  color: #909399;
}

.score-cell {
  display: flex;
  justify-content: center;
}

.no-data {
  color: #c0c4cc;
  font-style: italic;
}

.success {
  color: #67c23a;
}

.danger {
  color: #f56c6c;
}

.pagination-container {
  margin-top: 1.5rem;
  display: flex;
  justify-content: flex-end;
}

/* 批量导入样式 */
.batch-import {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.upload-demo {
  margin-top: 1rem;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .header-content {
    flex-direction: column;
    text-align: center;
    gap: 1.5rem;
  }

  .page-title {
    font-size: 1.8rem;
  }

  .header-actions {
    flex-wrap: wrap;
    justify-content: center;
  }

  .table-header {
    flex-direction: column;
    gap: 1rem;
    align-items: stretch;
  }

  .table-actions {
    justify-content: center;
  }

  .demo-form-inline {
    display: flex;
    flex-direction: column;
    gap: 1rem;
  }

  .el-form-item {
    margin-bottom: 0;
  }
}
</style>
