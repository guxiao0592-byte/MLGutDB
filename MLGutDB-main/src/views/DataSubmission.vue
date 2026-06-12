<template>
  <div class="data-submission-page">
    <Header />

    <main class="main-content">
      <div class="container">
        <!-- 提交说明区域 -->
        <section class="submission-guide">
          <div class="guide-header">
            <h1 class="page-title">数据提交</h1>
            <p class="page-subtitle">贡献您的阿尔茨海默病相关肠道微生物数据</p>
          </div>

          <div class="guide-steps">
            <div class="step-card">
              <div class="step-number">1</div>
              <div class="step-content">
                <h3>下载模板</h3>
                <p>获取标准数据格式模板，确保数据符合规范</p>
                <button class="step-btn" @click="downloadTemplate">
                  <i class="mdi mdi-download"></i>
                  下载模板
                </button>
              </div>
            </div>

            <div class="step-card">
              <div class="step-number">2</div>
              <div class="step-content">
                <h3>填写数据</h3>
                <p>按照模板格式填写您的微生物数据</p>
                <div class="format-hint">
                  <span>支持格式：CSV, Excel</span>
                  <span>必填字段：微生物名称、丰度变化</span>
                </div>
              </div>
            </div>

            <div class="step-card">
              <div class="step-number">3</div>
              <div class="step-content">
                <h3>提交审核</h3>
                <p>上传数据文件，等待管理员审核</p>
                <div class="status-info">
                  <i class="mdi mdi-clock"></i>
                  <span>审核时间：1-3个工作日</span>
                </div>
              </div>
            </div>
          </div>
        </section>

        <!-- 数据提交表单 -->
        <section class="submission-form">
          <el-card class="form-card">
            <template #header>
              <div class="form-header">
                <h2>提交数据</h2>
                <span class="required-hint">* 为必填字段</span>
              </div>
            </template>

            <el-form :model="formData" :rules="formRules" ref="formRef" label-width="120px">
              <!-- 用户信息 -->
              <div class="form-section">
                <h3 class="section-title">提交者信息</h3>
                <el-row :gutter="20">
                  <el-col :span="12">
                    <el-form-item label="姓名" prop="submitterName">
                      <el-input v-model="formData.submitterName" placeholder="请输入您的姓名"></el-input>
                    </el-form-item>
                  </el-col>
                  <el-col :span="12">
                    <el-form-item label="邮箱" prop="submitterEmail">
                      <el-input v-model="formData.submitterEmail" placeholder="用于接收审核通知"></el-input>
                    </el-form-item>
                  </el-col>
                </el-row>

                <el-form-item label="所属机构" prop="institution">
                  <el-input v-model="formData.institution" placeholder="请输入您的单位/学校"></el-input>
                </el-form-item>

                <el-form-item label="数据来源" prop="dataSource">
                  <el-input
                      v-model="formData.dataSource"
                      type="textarea"
                      :rows="2"
                      placeholder="请简要说明数据来源（如：已发表论文、实验数据等）"
                  ></el-input>
                </el-form-item>
              </div>

              <!-- 数据文件上传 -->
              <div class="form-section">
                <h3 class="section-title">数据文件</h3>
                <el-form-item label="数据文件" prop="dataFile">
                  <el-upload
                      class="upload-area"
                      drag
                      :action="uploadUrl"
                      :before-upload="beforeUpload"
                      :on-success="handleSuccess"
                      :on-error="handleError"
                      :on-remove="handleRemove"
                      :limit="1"
                      accept=".csv,.xlsx,.xls"
                  >
                    <i class="el-icon-upload"></i>
                    <div class="el-upload__text">将文件拖到此处，或<em>点击上传</em></div>
                    <div class="el-upload__tip" slot="tip">
                      支持 CSV, Excel 格式，文件大小不超过10MB
                      <el-button type="text" @click.stop="previewTemplate">预览模板格式</el-button>
                    </div>
                  </el-upload>
                </el-form-item>

                <!-- 数据预览（如果上传成功） -->
                <div v-if="previewData.length > 0" class="data-preview">
                  <h4>数据预览（前5行）</h4>
                  <el-table :data="previewData" border style="width: 100%">
                    <el-table-column
                        v-for="header in previewHeaders"
                        :key="header"
                        :prop="header"
                        :label="header"
                        min-width="150"
                    ></el-table-column>
                  </el-table>
                </div>
              </div>

              <!-- 备注信息 -->
              <div class="form-section">
                <h3 class="section-title">补充信息</h3>
                <el-form-item label="备注">
                  <el-input
                      v-model="formData.notes"
                      type="textarea"
                      :rows="3"
                      placeholder="可在此补充其他相关信息（如：特殊说明、联系方式等）"
                  ></el-input>
                </el-form-item>
              </div>

              <!-- 提交按钮 -->
              <div class="form-actions">
                <el-button @click="resetForm">重置</el-button>
                <el-button
                    type="primary"
                    @click="submitForm"
                    :loading="submitting"
                >
                  {{ submitting ? '提交中...' : '提交审核' }}
                </el-button>
              </div>
            </el-form>
          </el-card>
        </section>
      </div>
    </main>


    <!-- 模板预览对话框 -->
    <el-dialog
        title="数据模板格式预览"
        :visible.sync="templateDialogVisible"
        width="80%"
    >
      <div class="template-preview">
        <h3>标准数据格式要求：</h3>
        <el-table :data="templateExample" border style="width: 100%">
          <el-table-column
              v-for="header in templateHeaders"
              :key="header"
              :prop="header"
              :label="header"
              min-width="120"
          ></el-table-column>
        </el-table>

        <div class="format-notes">
          <h4>字段说明：</h4>
          <ul>
            <li><strong>微生物名称</strong>：微生物的完整名称（必填）</li>
            <li><strong>微生物ID</strong>：NCBI ID或其他标准ID</li>
            <li><strong>丰度变化</strong>：increased（增加）/ decreased（减少）</li>
            <li><strong>相关性评分</strong>：0-100的数值，表示与AD的相关性</li>
            <li><strong>实验依据</strong>：yes（有实验支持）/ no（无实验支持）</li>
            <li><strong>显著性水平</strong>：significant（显著）/ unclear（不明确）/ unknown（未知）</li>
          </ul>
        </div>
      </div>

      <template #footer>
        <el-button @click="templateDialogVisible = false">关闭</el-button>
        <el-button type="primary" @click="downloadTemplate">下载模板</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script>
import Header from '@/components/Header.vue'
import Footer from '@/components/Footer.vue'
import axios from 'axios'
import { buildApiUrl } from '@/utils/runtimeConfig'

export default {
  name: 'DataSubmission',
  components: {
    Header,
    Footer
  },
  data() {
    return {
      formData: {
        submitterName: '',
        submitterEmail: '',
        institution: '',
        dataSource: '',
        dataFile: null,
        notes: ''
      },
      formRules: {
        submitterName: [
          { required: true, message: '请输入姓名', trigger: 'blur' }
        ],
        submitterEmail: [
          { required: true, message: '请输入邮箱', trigger: 'blur' },
          { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' }
        ],
        institution: [
          { required: true, message: '请输入所属机构', trigger: 'blur' }
        ],
        dataSource: [
          { required: true, message: '请输入数据来源', trigger: 'blur' }
        ],
        dataFile: [
          { required: true, message: '请上传数据文件', trigger: 'blur' }
        ]
      },
      uploadedFilename: '',

      previewData: [],
      previewHeaders: [],
      templateDialogVisible: false,
      submitting: false,
      uploadUrl: buildApiUrl('/api/submissions/upload'),

      // 模板示例数据
      templateExample: [
        {
          '微生物名称': 'Bacteroides fragilis',
          '微生物ID': 'NC_006347.1',
          '丰度变化': 'increased',
          'PubMed ID': 'PMID: 12345678',
          '相关性评分': '85',
          '主要代谢通路': '丁酸盐代谢',
          '主要代谢产物': '丁酸盐',
          '实验依据': 'yes',
          '显著性水平': 'significant',
          '倍数变化': '2.5',
          'P值': '0.001',
          '备注': 'AD患者中显著增加'
        },
        {
          '微生物名称': 'Escherichia coli',
          '微生物ID': 'NC_000913.3',
          '丰度变化': 'decreased',
          'PubMed ID': 'PMID: 23456789',
          '相关性评分': '72',
          '主要代谢通路': 'LPS合成',
          '主要代谢产物': 'LPS',
          '实验依据': 'yes',
          '显著性水平': 'significant',
          '倍数变化': '0.4',
          'P值': '0.005',
          '备注': 'AD患者中减少'
        }
      ]
    }
  },
  computed: {
    templateHeaders() {
      return this.templateExample.length > 0
          ? Object.keys(this.templateExample[0])
          : []
    }
  },
  methods: {
    // 下载模板
    downloadTemplate() {
      const templateContent = `微生物名称,微生物ID,丰度变化,PubMed ID,相关性评分,主要代谢通路,主要代谢产物,实验依据,显著性水平,倍数变化,P值,备注
Bacteroides fragilis,NC_006347.1,increased,PMID: 12345678,85,丁酸盐代谢,丁酸盐,yes,significant,2.5,0.001,AD患者中显著增加
Escherichia coli,NC_000913.3,decreased,PMID: 23456789,72,LPS合成,LPS,yes,significant,0.4,0.005,AD患者中减少
# 字段说明：
# 微生物名称 - 微生物的完整名称（必填）
# 微生物ID - NCBI ID或其他标准ID
# 丰度变化 - increased（增加）/ decreased（减少）
# PubMed ID - 相关文献的PubMed ID
# 相关性评分 - 0-100的数值，表示与AD的相关性
# 主要代谢通路 - 主要参与的代谢通路
# 主要代谢产物 - 主要产生的代谢产物
# 实验依据 - yes（有实验支持）/ no（无实验支持）
# 显著性水平 - significant（显著）/ unclear（不明确）/ unknown（未知）
# 倍数变化 - 丰度变化的倍数
# P值 - 统计显著性P值
# 备注 - 其他补充说明`

      const blob = new Blob(['\uFEFF' + templateContent], { type: 'text/csv;charset=utf-8;' })
      const link = document.createElement('a')
      const url = URL.createObjectURL(blob)

      link.setAttribute('href', url)
      link.setAttribute('download', 'mlgutdb_data_template.csv')
      link.style.visibility = 'hidden'

      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)

      this.$message.success('模板下载成功')
    },

    // 预览模板
    previewTemplate() {
      this.templateDialogVisible = true
    },

    // 文件上传前的验证
    beforeUpload(file) {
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

      // 预览文件内容
      this.previewFile(file)
      return true
    },

    // 预览文件内容
    previewFile(file) {
      if (file.name.endsWith('.csv')) {
        const reader = new FileReader()
        reader.onload = (e) => {
          const content = e.target.result
          const rows = content.split('\n').filter(row => row.trim())
          const headers = rows[0].split(',').map(h => h.trim().replace(/"/g, ''))
          const data = rows.slice(1, 6).map(row => {
            const values = row.split(',').map(v => v.trim().replace(/"/g, ''))
            const obj = {}
            headers.forEach((header, index) => {
              obj[header] = values[index] || ''
            })
            return obj
          })

          this.previewHeaders = headers
          this.previewData = data
        }
        reader.readAsText(file)
      }
    },

    // 上传成功处理
    // 上传成功处理
    handleSuccess(response, file) {
      this.formData.dataFile = file
      this.$message.success('文件上传成功')

      // ✅ 关键：保存后端返回的 filename（用于提交）
      // 你的后端返回：{ success: true, filename, preview, headers }
      if (response && response.success) {
        this.uploadedFilename = response.filename || ''

        // 后端如果有解析预览，就用后端的（更可靠）
        if (Array.isArray(response.preview)) {
          this.previewData = response.preview
          this.previewHeaders = response.headers || (response.preview[0] ? Object.keys(response.preview[0]) : [])
        }
      } else {
        // 上传接口返回 success=false
        this.uploadedFilename = ''
        this.$message.error('上传失败：' + (response?.error || '未知错误'))
      }
    },


    // 上传错误处理
    handleError(err, file) {
      const message = err?.message || err?.response?.data?.error || '未知错误'
      this.$message.error('文件上传失败：' + message)
    },

    // 移除文件
    handleRemove() {
      this.formData.dataFile = null
      this.previewData = []
      this.previewHeaders = []
      this.uploadedFilename = ''
    },

    // 提交表单
    async submitForm() {
      try {
        const valid = await this.$refs.formRef.validate()
        if (!valid) return

        // ✅ 必须先上传成功并拿到 filename
        if (!this.uploadedFilename) {
          this.$message.warning('请先上传数据文件，再提交审核')
          return
        }

        this.submitting = true

        // 构建提交数据
        const submissionData = {
          submitterName: this.formData.submitterName,
          submitterEmail: this.formData.submitterEmail,
          institution: this.formData.institution,
          dataSource: this.formData.dataSource,
          notes: this.formData.notes,

          // ✅ 关键字段：把上传接口返回的 filename 给后端存到 submissions.data_file_path
          dataFilePath: this.uploadedFilename
        }

        // 发送到后端API
        const response = await axios.post('/api/submissions', submissionData)

        if (response.data.success) {
          this.$message.success(
              `数据提交成功！审核结果将通过邮件发送至：${this.formData.submitterEmail}`
          )
          this.resetForm()
        } else {
          this.$message.error('提交失败：' + response.data.error)
        }
      } catch (error) {
        console.error('提交错误:', error)
        this.$message.error('提交失败：' + (error.response?.data?.error || error.message))
      } finally {
        this.submitting = false
      }
    },


    // 重置表单
    resetForm() {
      this.$refs.formRef.resetFields()
      this.formData.dataFile = null
      this.previewData = []
      this.previewHeaders = []
      this.uploadedFilename = ''
    }
  }
}
</script>

<style scoped>
.data-submission-page {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.main-content {
  flex: 1;
  margin-top: 80px;
  padding: 2rem 0;
  background: #f8f9fa;
}

.container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 2rem;
}

/* 提交指南区域 */
.submission-guide {
  margin-bottom: 3rem;
}

.guide-header {
  text-align: center;
  margin-bottom: 3rem;
}

.page-title {
  font-size: 2.5rem;
  font-weight: 700;
  color: #2c3e50;
  margin-bottom: 1rem;
}

.page-subtitle {
  font-size: 1.2rem;
  color: #6c757d;
}

.guide-steps {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 2rem;
}

.step-card {
  background: white;
  border-radius: 16px;
  padding: 2rem;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
  display: flex;
  gap: 1.5rem;
  align-items: flex-start;
}

.step-number {
  width: 50px;
  height: 50px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.5rem;
  font-weight: 700;
  flex-shrink: 0;
}

.step-content {
  flex: 1;
}

.step-content h3 {
  font-size: 1.3rem;
  font-weight: 600;
  color: #2c3e50;
  margin-bottom: 0.5rem;
}

.step-content p {
  color: #6c757d;
  margin-bottom: 1rem;
}

.step-btn {
  padding: 0.5rem 1.5rem;
  background: #667eea;
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-weight: 500;
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  transition: all 0.3s ease;
}

.step-btn:hover {
  background: #5a6fd8;
  transform: translateY(-2px);
}

.format-hint {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  font-size: 0.9rem;
  color: #6c757d;
}

.status-info {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  color: #6c757d;
  font-size: 0.9rem;
}

/* 提交表单 */
.form-card {
  border-radius: 16px;
  overflow: hidden;
}

.form-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.required-hint {
  color: #f56c6c;
  font-size: 0.9rem;
}

.form-section {
  margin-bottom: 2rem;
  padding-bottom: 2rem;
  border-bottom: 1px solid #e9ecef;
}

.form-section:last-child {
  border-bottom: none;
  margin-bottom: 0;
  padding-bottom: 0;
}

.section-title {
  font-size: 1.2rem;
  font-weight: 600;
  color: #2c3e50;
  margin-bottom: 1.5rem;
  padding-left: 0.5rem;
  border-left: 4px solid #667eea;
}

/* 上传区域 */
.upload-area {
  width: 100%;
}

:deep(.el-upload) {
  width: 100%;
}

:deep(.el-upload-dragger) {
  width: 100%;
  padding: 2rem;
}

/* 数据预览 */
.data-preview {
  margin-top: 1rem;
  border: 1px solid #e9ecef;
  border-radius: 8px;
  padding: 1rem;
  background: #f8f9fa;
}

.data-preview h4 {
  font-size: 1rem;
  font-weight: 600;
  color: #495057;
  margin-bottom: 1rem;
}

/* 模板预览 */
.template-preview h3 {
  color: #2c3e50;
  margin-bottom: 1rem;
}

.format-notes {
  margin-top: 2rem;
  padding: 1.5rem;
  background: #f8f9fa;
  border-radius: 8px;
}

.format-notes h4 {
  color: #495057;
  margin-bottom: 1rem;
}

.format-notes ul {
  list-style: none;
  padding: 0;
}

.format-notes li {
  padding: 0.5rem 0;
  color: #6c757d;
  line-height: 1.5;
}

.format-notes strong {
  color: #495057;
}

/* 表单操作 */
.form-actions {
  text-align: right;
  margin-top: 2rem;
}

.form-actions .el-button {
  padding: 0.75rem 2rem;
  font-size: 1rem;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .container {
    padding: 0 1rem;
  }

  .guide-steps {
    grid-template-columns: 1fr;
  }

  .step-card {
    padding: 1.5rem;
  }

  .page-title {
    font-size: 2rem;
  }
}
</style>
