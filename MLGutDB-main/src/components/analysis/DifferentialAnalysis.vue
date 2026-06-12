<template>
  <div class="differential-analysis">
    <div class="analysis-controls">
      <el-card class="control-panel">
        <div class="control-title">
          <i class="el-icon-data-analysis"></i>
          <h3>差异分析参数设置</h3>
        </div>
        <el-row :gutter="20">
          <el-col :span="8">
            <div class="control-item">
              <label class="control-label">分析类型</label>
              <el-select v-model="analysisType" style="width: 100%">
                <el-option label="丰度变化分析" value="abundance"></el-option>
                <el-option label="相关性评分分析" value="score"></el-option>
                <el-option label="显著性水平分析" value="significance"></el-option>
              </el-select>
            </div>
          </el-col>
          <el-col :span="8">
            <div class="control-item">
              <label class="control-label">变化阈值</label>
              <el-slider
                  v-model="changeThreshold"
                  :min="0"
                  :max="100"
                  :step="10"
                  show-input
                  :format-tooltip="val => `${val}%`"
              ></el-slider>
            </div>
          </el-col>
          <el-col :span="8">
            <div class="control-item">
              <label class="control-label">&nbsp;</label>
              <el-button
                  type="primary"
                  @click="runRealAnalysis"
                  style="width: 100%"
                  :loading="loading"
                  icon="el-icon-cpu"
              >
                执行分析
              </el-button>
            </div>
          </el-col>
        </el-row>
      </el-card>
    </div>

    <!-- 统计摘要 -->
    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="6">
        <el-card class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #667eea, #764ba2);">
            <i class="el-icon-data-board"></i>
          </div>
          <div class="summary-content">
            <div class="summary-value">{{ summary.totalMicrobes }}</div>
            <div class="summary-label">分析微生物总数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #f093fb, #f5576c);">
            <i class="el-icon-top"></i>
          </div>
          <div class="summary-content">
            <div class="summary-value" style="color: #f56c6c;">{{ summary.increased }}</div>
            <div class="summary-label">丰度增加微生物</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #4facfe, #00f2fe);">
            <i class="el-icon-bottom"></i>
          </div>
          <div class="summary-content">
            <div class="summary-value" style="color: #67c23a;">{{ summary.decreased }}</div>
            <div class="summary-label">丰度减少微生物</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #43e97b, #38f9d7);">
            <i class="el-icon-success"></i>
          </div>
          <div class="summary-content">
            <div class="summary-value" style="color: #e6a23c;">{{ summary.significant }}</div>
            <div class="summary-label">显著相关微生物</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 主分析图表 -->
    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="16">
        <el-card class="main-chart">
          <template #header>
            <div class="chart-header">
              <span>微生物分布分析图</span>
              <el-radio-group v-model="chartType" size="small">
                <el-radio-button label="bar">柱状图</el-radio-button>
                <el-radio-button label="scatter">散点图</el-radio-button>
                <el-radio-button label="pie">饼图</el-radio-button>
              </el-radio-group>
            </div>
          </template>
          <div ref="mainChart" style="height: 400px;"></div>
        </el-card>
      </el-col>

      <el-col :span="8">
        <el-card class="distribution-chart">
          <template #header>
            <span>丰度变化分布</span>
          </template>
          <div ref="distributionChart" style="height: 400px;"></div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 详细结果表格 -->
    <el-card style="margin-top: 20px;">
      <template #header>
        <div class="table-header">
          <span>详细分析结果</span>
          <div class="table-actions">
            <el-button size="small" @click="exportResults" icon="el-icon-download">
              导出结果
            </el-button>
            <el-button size="small" @click="filterSignificant" icon="el-icon-filter">
              仅显示显著
            </el-button>
          </div>
        </div>
      </template>
      <el-table
          :data="filteredResults"
          style="width: 100%"
          height="400"
          v-loading="loading"
          @sort-change="handleSortChange"
      >
        <el-table-column prop="microorganism" label="微生物" width="180" sortable fixed>
          <template #default="scope">
            <div class="microbe-cell">
              <div class="microbe-name">{{ scope.row.microorganism }}</div>
              <div class="microbe-id">{{ scope.row.microorganism_id }}</div>
            </div>
          </template>
        </el-table-column>

        <el-table-column prop="relative_abundance_change" label="丰度变化" width="120" sortable>
          <template #default="scope">
            <el-tag :type="getChangeType(scope.row.relative_abundance_change)" effect="dark">
              {{ scope.row.relative_abundance_change === 'increased' ? '增加' : '减少' }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column prop="relevance_score" label="相关性评分" width="130" sortable>
          <template #default="scope">
            <div class="score-cell">
              <el-progress
                  :percentage="scope.row.relevance_score"
                  :color="getScoreColor(scope.row.relevance_score)"
                  :show-text="false"
              />
              <span class="score-value">{{ scope.row.relevance_score }}</span>
            </div>
          </template>
        </el-table-column>

        <el-table-column prop="significance_level" label="显著性" width="120" sortable>
          <template #default="scope">
            <el-tag :type="getSignificanceType(scope.row.significance_level)" effect="light">
              {{ getSignificanceText(scope.row.significance_level) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column prop="experimental_evidence" label="实验依据" width="100">
          <template #default="scope">
            <el-tag :type="scope.row.experimental_evidence === 'yes' ? 'success' : 'info'" size="small">
              {{ scope.row.experimental_evidence === 'yes' ? '有' : '无' }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column prop="fold_change" label="倍数变化" width="100" sortable>
          <template #default="scope">
            <span :class="getFoldChangeClass(scope.row.fold_change)">
              {{ scope.row.fold_change || '-' }}
            </span>
          </template>
        </el-table-column>

        <el-table-column prop="p_value" label="P值" width="100" sortable>
          <template #default="scope">
            <span :class="getPValueClass(scope.row.p_value)">
              {{ scope.row.p_value || '-' }}
            </span>
          </template>
        </el-table-column>

        <el-table-column prop="main_pathway" label="主要代谢通路" min-width="200" show-overflow-tooltip>
          <template #default="scope">
            {{ scope.row.main_pathway || '-' }}
          </template>
        </el-table-column>
      </el-table>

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
</template>

<script>
import * as echarts from 'echarts'
import { microorganismsApi } from '@/api/microorganisms'

export default {
  name: 'DifferentialAnalysis',
  data() {
    return {
      analysisType: 'abundance',
      changeThreshold: 50,
      chartType: 'bar',
      loading: false,
      originalData: [],
      filteredData: [],
      summary: {
        totalMicrobes: 0,
        increased: 0,
        decreased: 0,
        significant: 0
      },
      mainChart: null,
      distributionChart: null,
      showOnlySignificant: false,
      sortConfig: {
        prop: 'relevance_score',
        order: 'descending'
      },
      pagination: {
        currentPage: 1,
        pageSize: 20,
        total: 0
      }
    }
  },
  computed: {
    filteredResults() {
      let results = this.filteredData

      // 应用筛选
      if (this.showOnlySignificant) {
        results = results.filter(item =>
            item.significance_level === 'significant' &&
            item.experimental_evidence === 'yes'
        )
      }

      // 应用排序
      if (this.sortConfig.prop) {
        results.sort((a, b) => {
          const aVal = a[this.sortConfig.prop]
          const bVal = b[this.sortConfig.prop]

          if (typeof aVal === 'string') {
            return this.sortConfig.order === 'ascending'
                ? aVal.localeCompare(bVal)
                : bVal.localeCompare(aVal)
          } else {
            return this.sortConfig.order === 'ascending'
                ? aVal - bVal
                : bVal - aVal
          }
        })
      }

      // 应用分页
      const start = (this.pagination.currentPage - 1) * this.pagination.pageSize
      const end = start + this.pagination.pageSize

      this.pagination.total = results.length
      return results.slice(start, end)
    }
  },
  async mounted() {
    await this.loadData()
    this.initCharts()
  },
  methods: {
    async loadData() {
      this.loading = true
      try {
        const response = await microorganismsApi.getAllList()
        if (response.success) {
          this.originalData = response.data
          this.filteredData = [...this.originalData]
          this.calculateSummary()
        }
      } catch (error) {
        console.error('加载数据失败:', error)
        this.$message.error('加载数据失败')
      } finally {
        this.loading = false
      }
    },

    calculateSummary() {
      const total = this.originalData.length
      const increased = this.originalData.filter(item =>
          item.relative_abundance_change === 'increased'
      ).length
      const decreased = this.originalData.filter(item =>
          item.relative_abundance_change === 'decreased'
      ).length
      const significant = this.originalData.filter(item =>
          item.significance_level === 'significant' &&
          item.experimental_evidence === 'yes'
      ).length

      this.summary = {
        totalMicrobes: total,
        increased: increased,
        decreased: decreased,
        significant: significant
      }
    },

    initCharts() {
      this.mainChart = echarts.init(this.$refs.mainChart)
      this.distributionChart = echarts.init(this.$refs.distributionChart)
      this.updateCharts()
    },

    updateCharts() {
      if (!this.mainChart || !this.distributionChart) return

      // 更新主图表
      this.mainChart.setOption(this.getMainChartOption())

      // 更新分布图表
      this.distributionChart.setOption(this.getDistributionChartOption())
    },

    getMainChartOption() {
      // 根据当前数据生成图表
      const categories = ['丰度增加', '丰度减少', '显著相关', '有实验依据']
      const values = [
        this.summary.increased,
        this.summary.decreased,
        this.summary.significant,
        this.filteredData.filter(item => item.experimental_evidence === 'yes').length
      ]

      if (this.chartType === 'bar') {
        return {
          title: {
            text: '微生物分析统计',
            left: 'center'
          },
          tooltip: {
            trigger: 'axis',
            axisPointer: {
              type: 'shadow'
            }
          },
          xAxis: {
            type: 'category',
            data: categories,
            axisLabel: {
              interval: 0,
              rotate: 45
            }
          },
          yAxis: {
            type: 'value',
            name: '数量'
          },
          series: [{
            name: '微生物数量',
            type: 'bar',
            data: values,
            itemStyle: {
              color: function(params) {
                const colors = ['#f56c6c', '#67c23a', '#e6a23c', '#409eff']
                return colors[params.dataIndex] || '#5470c6'
              }
            },
            label: {
              show: true,
              position: 'top'
            }
          }]
        }
      } else if (this.chartType === 'scatter') {
        // 散点图：相关性评分 vs 显著性
        const data = this.filteredData.map(item => ({
          name: item.microorganism,
          value: [item.relevance_score, item.significance_level === 'significant' ? 100 : 50],
          itemStyle: {
            color: item.relative_abundance_change === 'increased' ? '#f56c6c' : '#67c23a'
          }
        }))

        return {
          title: {
            text: '相关性评分 vs 显著性分布',
            left: 'center'
          },
          tooltip: {
            trigger: 'item',
            formatter: function(params) {
              return `${params.data.name}<br/>评分: ${params.data.value[0]}<br/>显著性: ${params.data.value[1]}`
            }
          },
          xAxis: {
            type: 'value',
            name: '相关性评分',
            min: 0,
            max: 100
          },
          yAxis: {
            type: 'value',
            name: '显著性水平',
            min: 0,
            max: 100
          },
          series: [{
            name: '微生物',
            type: 'scatter',
            data: data,
            symbolSize: function(val) {
              return Math.sqrt(val[0]) * 2
            }
          }]
        }
      }

      return {}
    },

    getDistributionChartOption() {
      // 饼图显示丰度变化分布
      return {
        title: {
          text: '丰度变化分布',
          left: 'center'
        },
        tooltip: {
          trigger: 'item',
          formatter: '{a} <br/>{b}: {c} ({d}%)'
        },
        legend: {
          orient: 'vertical',
          left: 'left',
          data: ['丰度增加', '丰度减少', '未明确']
        },
        series: [
          {
            name: '丰度变化',
            type: 'pie',
            radius: '50%',
            data: [
              { value: this.summary.increased, name: '丰度增加', itemStyle: { color: '#f56c6c' } },
              { value: this.summary.decreased, name: '丰度减少', itemStyle: { color: '#67c23a' } },
              {
                value: this.filteredData.length - this.summary.increased - this.summary.decreased,
                name: '未明确',
                itemStyle: { color: '#909399' }
              }
            ],
            emphasis: {
              itemStyle: {
                shadowBlur: 10,
                shadowOffsetX: 0,
                shadowColor: 'rgba(0, 0, 0, 0.5)'
              }
            }
          }
        ]
      }
    },

    async runRealAnalysis() {
      this.loading = true
      try {
        // 应用分析参数
        this.applyAnalysisFilter()
        this.updateCharts()
        this.$message.success('分析完成！')
      } catch (error) {
        this.$message.error('分析失败')
      } finally {
        this.loading = false
      }
    },

    applyAnalysisFilter() {
      let filtered = [...this.originalData]

      if (this.analysisType === 'abundance') {
        // 基于丰度变化的筛选
        filtered = filtered.filter(item =>
            item.relative_abundance_change &&
            (item.relative_abundance_change === 'increased' || item.relative_abundance_change === 'decreased')
        )
      } else if (this.analysisType === 'score') {
        // 基于相关性评分的筛选
        filtered = filtered.filter(item =>
            item.relevance_score >= this.changeThreshold
        )
      } else if (this.analysisType === 'significance') {
        // 基于显著性的筛选
        filtered = filtered.filter(item =>
            item.significance_level === 'significant'
        )
      }

      this.filteredData = filtered
      this.calculateSummary()
    },

    // 样式工具函数
    getChangeType(change) {
      return change === 'increased' ? 'danger' : 'success'
    },

    getScoreColor(score) {
      if (score >= 80) return '#f56c6c'
      if (score >= 60) return '#e6a23c'
      if (score >= 40) return '#67c23a'
      return '#909399'
    },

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

    getFoldChangeClass(foldChange) {
      if (!foldChange) return ''
      const value = parseFloat(foldChange)
      if (value > 2) return 'fold-change-high'
      if (value < 0.5) return 'fold-change-low'
      return ''
    },

    getPValueClass(pValue) {
      if (!pValue) return ''
      const value = parseFloat(pValue)
      if (value < 0.001) return 'p-value-very-sig'
      if (value < 0.01) return 'p-value-sig'
      if (value < 0.05) return 'p-value-marginal'
      return ''
    },

    // 表格操作
    handleSortChange({ prop, order }) {
      this.sortConfig = { prop, order }
    },

    filterSignificant() {
      this.showOnlySignificant = !this.showOnlySignificant
    },

    handleSizeChange(size) {
      this.pagination.pageSize = size
      this.pagination.currentPage = 1
    },

    handleCurrentChange(page) {
      this.pagination.currentPage = page
    },

    exportResults() {
      const dataStr = JSON.stringify(this.filteredData, null, 2)
      const dataUri = 'data:application/json;charset=utf-8,'+ encodeURIComponent(dataStr)
      const exportFileDefaultName = '微生物分析结果.json'

      const linkElement = document.createElement('a')
      linkElement.setAttribute('href', dataUri)
      linkElement.setAttribute('download', exportFileDefaultName)
      linkElement.click()

      this.$message.success('导出成功')
    },

    beforeUnmount() {
      if (this.mainChart) this.mainChart.dispose()
      if (this.distributionChart) this.distributionChart.dispose()
    }
  }
}
</script>

<style scoped>
.differential-analysis {
  padding: 20px;
  background: #f8f9fa;
  min-height: 100vh;
}

/* 控制面板 */
.control-panel {
  border-radius: 12px;
  border: none;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
}

.control-title {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 20px;
  padding-bottom: 15px;
  border-bottom: 1px solid #e9ecef;
}

.control-title h3 {
  margin: 0;
  color: #2c3e50;
  font-size: 1.2rem;
}

.control-title i {
  color: #667eea;
  font-size: 1.4rem;
}

.control-item {
  margin-bottom: 15px;
}

.control-label {
  display: block;
  margin-bottom: 8px;
  font-weight: 500;
  color: #2c3e50;
  font-size: 0.9rem;
}

/* 摘要卡片 */
.summary-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
  transition: all 0.3s ease;
  height: 120px;
}

.summary-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.12);
}

.summary-card .el-card__body {
  display: flex;
  align-items: center;
  padding: 20px;
  height: 100%;
}

.summary-icon {
  width: 60px;
  height: 60px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 1.8rem;
  margin-right: 20px;
  flex-shrink: 0;
}

.summary-content {
  flex: 1;
}

.summary-value {
  font-size: 2.2rem;
  font-weight: 700;
  color: #2c3e50;
  line-height: 1;
  margin-bottom: 5px;
}

.summary-label {
  font-size: 0.9rem;
  color: #6c757d;
  font-weight: 500;
}

/* 图表卡片 */
.main-chart, .distribution-chart {
  border: none;
  border-radius: 12px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
  height: 480px;
}

.chart-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

/* 表格样式 */
.table-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.table-actions {
  display: flex;
  gap: 10px;
}

.microbe-cell {
  line-height: 1.4;
}

.microbe-name {
  font-weight: 600;
  color: #2c3e50;
}

.microbe-id {
  font-size: 0.8rem;
  color: #909399;
}

.score-cell {
  display: flex;
  align-items: center;
  gap: 10px;
}

.score-value {
  font-weight: 600;
  color: #2c3e50;
  min-width: 30px;
  text-align: right;
}

/* 样式类 */
.fold-change-high {
  color: #f56c6c;
  font-weight: 600;
}

.fold-change-low {
  color: #67c23a;
  font-weight: 600;
}

.p-value-very-sig {
  color: #f56c6c;
  font-weight: bold;
}

.p-value-sig {
  color: #e6a23c;
  font-weight: 600;
}

.p-value-marginal {
  color: #67c23a;
}

/* 分页 */
.pagination-container {
  margin-top: 20px;
  display: flex;
  justify-content: center;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .control-panel .el-col {
    margin-bottom: 15px;
  }

  .summary-card {
    margin-bottom: 15px;
  }

  .main-chart, .distribution-chart {
    margin-bottom: 20px;
    height: 350px;
  }
}
</style>
