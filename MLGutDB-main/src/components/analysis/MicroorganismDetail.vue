<template>
  <div class="microorganism-detail">
    <el-descriptions :column="2" border size="medium">
      <el-descriptions-item label="微生物名称">
        <el-tag type="primary">{{ microorganism.microorganism }}</el-tag>
      </el-descriptions-item>
      <el-descriptions-item label="微生物ID">
        {{ microorganism.microorganism_id || 'N/A' }}
      </el-descriptions-item>
      <el-descriptions-item label="相关性评分">
        <el-rate
            v-model="microorganism.relevance_score"
            disabled
            show-score
            text-color="#ff9900"
            :max="10"
            :score-template="`${microorganism.relevance_score || 0}`"
        />
      </el-descriptions-item>
      <el-descriptions-item label="显著性水平">
        <el-tag :type="getSignificanceTagType(microorganism.significance_level)">
          {{ microorganism.significance_level || 'unknown' }}
        </el-tag>
      </el-descriptions-item>
      <el-descriptions-item label="丰度变化">
        <el-tag :type="microorganism.relative_abundance_change === 'increase' ? 'danger' : 'success'">
          {{ getAbundanceChangeText(microorganism.relative_abundance_change) }}
        </el-tag>
      </el-descriptions-item>
      <el-descriptions-item label="主要代谢通路">
        {{ microorganism.main_pathway || '未知' }}
      </el-descriptions-item>
      <el-descriptions-item label="主要代谢产物">
        {{ microorganism.main_metabolite || '未知' }}
      </el-descriptions-item>
      <el-descriptions-item label="实验依据">
        <el-tag :type="microorganism.experimental_evidence === 'yes' ? 'success' : 'info'">
          {{ getExperimentalEvidenceText(microorganism.experimental_evidence) }}
        </el-tag>
      </el-descriptions-item>
      <el-descriptions-item label="PubMed ID">
        <el-link
            v-if="microorganism.pubmed_id"
            :href="`https://pubmed.ncbi.nlm.nih.gov/${microorganism.pubmed_id}/`"
            target="_blank"
            type="primary"
        >
          {{ microorganism.pubmed_id }}
        </el-link>
        <span v-else>无</span>
      </el-descriptions-item>
      <el-descriptions-item label="倍数变化">
        {{ microorganism.fold_change || 'N/A' }}
      </el-descriptions-item>
      <el-descriptions-item label="P值">
        {{ microorganism.p_value || 'N/A' }}
      </el-descriptions-item>
    </el-descriptions>

    <div class="detail-actions" style="margin-top: 20px; text-align: center;">
      <el-button type="primary" @click="addToAnalysis">
        加入分析
      </el-button>
      <el-button @click="closeDialog">
        关闭
      </el-button>
    </div>
  </div>
</template>

<script>
export default {
  name: 'MicroorganismDetail',
  props: {
    microorganism: {
      type: Object,
      required: true,
      default: () => ({})
    }
  },
  methods: {
    getSignificanceTagType(level) {
      if (!level) return ''
      const map = {
        'high': 'danger',
        'medium': 'warning',
        'low': 'info',
        'unknown': ''
      }
      return map[level.toLowerCase()] || ''
    },

    getAbundanceChangeText(change) {
      if (!change) return '未知'
      return change === 'increase' ? '↑ 增加' : '↓ 减少'
    },

    getExperimentalEvidenceText(evidence) {
      if (!evidence) return '未知'
      return evidence === 'yes' ? '有实验验证' : '无实验验证'
    },

    addToAnalysis() {
      this.$emit('add-to-analysis', this.microorganism)
    },

    closeDialog() {
      this.$emit('close-dialog')
    }
  }
}
</script>

<style scoped>
.microorganism-detail {
  padding: 10px;
}

::v-deep(.el-descriptions__label) {
  background: #f8f9fa;
  color: #495057;
  font-weight: 600;
  width: 120px;
}

::v-deep(.el-descriptions__content) {
  color: #212529;
  font-weight: 500;
}

.detail-actions {
  padding-top: 20px;
  border-top: 1px solid #e9ecef;
}

.detail-actions .el-button {
  margin: 0 10px;
}
</style>