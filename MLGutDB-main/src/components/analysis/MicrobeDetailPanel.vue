<template>
  <div class="microbe-detail-panel" v-if="data">
    <div class="detail-header">
      <h3>{{ data.microorganism }}</h3>
      <div class="header-tags">
        <el-tag :type="data.relative_abundance_change === 'increased' ? 'danger' : 'success'">
          {{ data.relative_abundance_change === 'increased' ? '丰度增加' : '丰度减少' }}
        </el-tag>
        <el-tag :type="getSignificanceType(data.significance_level)">
          {{ getSignificanceText(data.significance_level) }}
        </el-tag>
        <el-tag :type="data.experimental_evidence === 'yes' ? 'success' : 'info'">
          {{ data.experimental_evidence === 'yes' ? '有实验支持' : '无实验支持' }}
        </el-tag>
      </div>
    </div>

    <div class="detail-content">
      <el-row :gutter="20">
        <el-col :span="12">
          <div class="info-section">
            <h4>基本信息</h4>
            <div class="info-item">
              <span class="label">微生物ID:</span>
              <span class="value">{{ data.microorganism_id || '未知' }}</span>
            </div>
            <div class="info-item">
              <span class="label">相关性评分:</span>
              <span class="value score-value">{{ data.relevance_score }}</span>
            </div>
            <div class="info-item">
              <span class="label">PubMed ID:</span>
              <span class="value">{{ data.pubmed_id || '未提供' }}</span>
            </div>
          </div>
        </el-col>

        <el-col :span="12">
          <div class="info-section">
            <h4>代谢信息</h4>
            <div class="info-item">
              <span class="label">主要代谢通路:</span>
              <span class="value">{{ data.main_pathway || '未知' }}</span>
            </div>
            <div class="info-item">
              <span class="label">主要代谢产物:</span>
              <span class="value">{{ data.main_metabolite || '未知' }}</span>
            </div>
          </div>
        </el-col>
      </el-row>

      <div class="info-section">
        <h4>统计信息</h4>
        <el-row :gutter="20">
          <el-col :span="8">
            <div class="info-item">
              <span class="label">倍数变化:</span>
              <span class="value">{{ data.fold_change || '未提供' }}</span>
            </div>
          </el-col>
          <el-col :span="8">
            <div class="info-item">
              <span class="label">P值:</span>
              <span class="value">{{ data.p_value || '未提供' }}</span>
            </div>
          </el-col>
          <el-col :span="8">
            <div class="info-item">
              <span class="label">创建时间:</span>
              <span class="value">{{ formatDate(data.created_at) }}</span>
            </div>
          </el-col>
        </el-row>
      </div>

      <div class="action-buttons">
        <el-button type="primary" @click="viewInDatabase">
          <i class="el-icon-search"></i>
          在数据库中查看
        </el-button>
        <el-button @click="exportData">
          <i class="el-icon-download"></i>
          导出数据
        </el-button>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'MicrobeDetailPanel',
  props: {
    data: {
      type: Object,
      default: null
    }
  },
  methods: {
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
    },

    formatDate(dateString) {
      if (!dateString) return '未知'
      try {
        return new Date(dateString).toLocaleDateString('zh-CN')
      } catch {
        return dateString
      }
    },

    viewInDatabase() {
      this.$message.info('跳转到数据库详细页面...')
      // 这里可以添加跳转到微生物详情页面的逻辑
    },

    exportData() {
      if (!this.data) return

      const dataStr = JSON.stringify(this.data, null, 2)
      const blob = new Blob([dataStr], { type: 'application/json' })
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `${this.data.microorganism}_data.json`
      link.click()
      URL.revokeObjectURL(url)

      this.$message.success('数据导出成功！')
    }
  }
}
</script>

<style scoped>
.microbe-detail-panel {
  padding: 0;
}

.detail-header {
  border-bottom: 2px solid #eaeaea;
  padding-bottom: 15px;
  margin-bottom: 20px;
}

.detail-header h3 {
  color: #2c3e50;
  margin-bottom: 10px;
  font-size: 1.5rem;
}

.header-tags {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.detail-content {
  padding: 0 10px;
}

.info-section {
  margin-bottom: 25px;
}

.info-section h4 {
  color: #2c3e50;
  margin-bottom: 15px;
  padding-bottom: 8px;
  border-bottom: 1px solid #f0f0f0;
  font-size: 1.1rem;
}

.info-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px solid #f8f9fa;
}

.info-item:last-child {
  border-bottom: none;
}

.info-item .label {
  color: #6c757d;
  font-weight: 500;
  min-width: 120px;
}

.info-item .value {
  color: #2c3e50;
  font-weight: 600;
  text-align: right;
  flex: 1;
}

.score-value {
  color: #e6a23c;
  font-size: 1.1rem;
}

.action-buttons {
  display: flex;
  gap: 15px;
  justify-content: center;
  margin-top: 25px;
  padding-top: 20px;
  border-top: 1px solid #eaeaea;
}

.action-buttons .el-button {
  min-width: 160px;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .detail-header h3 {
    font-size: 1.3rem;
  }

  .info-item {
    flex-direction: column;
    align-items: flex-start;
    gap: 5px;
  }

  .info-item .value {
    text-align: left;
  }

  .action-buttons {
    flex-direction: column;
  }

  .action-buttons .el-button {
    width: 100%;
  }
}
</style>