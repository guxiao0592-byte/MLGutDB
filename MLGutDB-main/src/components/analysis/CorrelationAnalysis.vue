<template>
  <div class="correlation-analysis">
    <div class="analysis-header">
      <h3><i class="mdi mdi-chart-scatter-plot"></i> 微生物相关性分析</h3>
      <p>基于真实数据的微生物与阿尔茨海默病相关性探索</p>
      <div class="data-source-info">
        <i class="mdi mdi-database-check"></i>
        数据来源: MLGutDB 数据库 | 基于 {{ totalRecords }} 条真实记录
      </div>
    </div>

    <!-- 分析控制面板 -->
    <div class="analysis-controls">
      <el-card shadow="hover">
        <el-row :gutter="20">
          <el-col :span="6">
            <div class="control-group">
              <label class="control-label">微生物筛选</label>
              <el-select
                  v-model="microorganismFilter"
                  placeholder="选择或搜索微生物"
                  filterable
                  clearable
                  style="width: 100%"
              >
                <el-option
                    v-for="microbe in uniqueMicroorganisms"
                    :key="microbe"
                    :label="microbe"
                    :value="microbe"
                />
              </el-select>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="control-group">
              <label class="control-label">显著性筛选</label>
              <el-select
                  v-model="significanceFilter"
                  placeholder="选择显著性水平"
                  clearable
                  style="width: 100%"
              >
                <el-option label="显著相关" value="significant" />
                <el-option label="不明确" value="unclear" />
                <el-option label="未知" value="unknown" />
              </el-select>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="control-group">
              <label class="control-label">相关性评分范围</label>
              <el-slider
                  v-model="scoreRange"
                  range
                  :min="0"
                  :max="100"
                  :step="1"
                  style="width: 100%"
              />
            </div>
          </el-col>
          <el-col :span="6">
            <div class="control-group">
              <label class="control-label">分析操作</label>
              <div class="action-buttons">
                <el-button
                    type="primary"
                    @click="performAnalysis"
                    :loading="loading"
                    style="width: 100%"
                >
                  <i class="mdi mdi-chart-line"></i>
                  更新分析
                </el-button>
              </div>
            </div>
          </el-col>
        </el-row>
      </el-card>
    </div>

    <!-- 数据概览 -->
    <div class="stats-overview">
      <el-row :gutter="20">
        <el-col :span="6">
          <div class="stat-card" @click="filterBySignificance('')">
            <div class="stat-icon bg-primary">
              <i class="mdi mdi-database"></i>
            </div>
            <div class="stat-content">
              <div class="stat-number">{{ totalRecords }}</div>
              <div class="stat-label">总记录数</div>
              <div class="stat-trend">微生物数据总量</div>
            </div>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="stat-card" @click="filterBySignificance('significant')">
            <div class="stat-icon bg-success">
              <i class="mdi mdi-chart-line"></i>
            </div>
            <div class="stat-content">
              <div class="stat-number">{{ significantCount }}</div>
              <div class="stat-label">显著相关</div>
              <div class="stat-trend">p < 0.05</div>
            </div>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="stat-card" @click="filterByScoreRange([80, 100])">
            <div class="stat-icon bg-warning">
              <i class="mdi mdi-star"></i>
            </div>
            <div class="stat-content">
              <div class="stat-number">{{ highScoreCount }}</div>
              <div class="stat-label">高相关性</div>
              <div class="stat-trend">评分 ≥ 80</div>
            </div>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="stat-card" @click="filterByEvidence('yes')">
            <div class="stat-icon bg-info">
              <i class="mdi mdi-flask"></i>
            </div>
            <div class="stat-content">
              <div class="stat-number">{{ withEvidenceCount }}</div>
              <div class="stat-label">实验支持</div>
              <div class="stat-trend">有实验证据</div>
            </div>
          </div>
        </el-col>
      </el-row>
    </div>

    <!-- 主图表区域 - 气泡图显示相关性 -->
    <div class="main-chart-area">
      <el-card shadow="hover">
        <template #header>
          <div class="chart-header">
            <h4><i class="mdi mdi-chart-bubble"></i> 微生物相关性分布图</h4>
            <div class="chart-subtitle">
              气泡大小表示相关性强度，颜色表示显著性水平
            </div>
          </div>
        </template>

        <div class="chart-container">
          <div ref="bubbleChart" style="height: 500px; width: 100%;"></div>
        </div>

        <div class="chart-legend">
          <div class="legend-item">
            <span class="legend-color" style="background: #FF6B6B;"></span>
            <span class="legend-text">显著相关 (p < 0.05)</span>
          </div>
          <div class="legend-item">
            <span class="legend-color" style="background: #FFA726;"></span>
            <span class="legend-text">不明确</span>
          </div>
          <div class="legend-item">
            <span class="legend-color" style="background: #42A5F5;"></span>
            <span class="legend-text">未知</span>
          </div>
          <div class="legend-item">
            <span class="legend-icon">○</span>
            <span class="legend-text">气泡大小表示相关性评分</span>
          </div>
        </div>
      </el-card>
    </div>

    <!-- 详细数据表格 -->
    <div class="detailed-data">
      <el-card shadow="hover">
        <template #header>
          <div class="table-header">
            <h4><i class="mdi mdi-table"></i> 微生物相关性详细数据</h4>
            <div class="table-actions">
              <el-button size="small" @click="resetFilters">
                <i class="mdi mdi-refresh"></i>
                重置筛选
              </el-button>
            </div>
          </div>
        </template>

        <el-table
            :data="sortedMicroorganisms"
            style="width: 100%"
            stripe
            border
            @row-click="handleRowClick"
        >
          <el-table-column
              prop="microorganism"
              label="微生物"
              width="180"
              fixed
          >
            <template #default="scope">
              <div class="microbe-cell">
                <div class="microbe-name">
                  <i
                      :class="scope.row.relative_abundance_change === 'increased' ? 'mdi mdi-arrow-up success' : 'mdi mdi-arrow-down danger'"
                      :title="scope.row.relative_abundance_change === 'increased' ? '丰度增加' : '丰度减少'"
                  ></i>
                  {{ scope.row.microorganism }}
                </div>
                <div class="microbe-id">{{ scope.row.microorganism_id }}</div>
              </div>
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
              <div class="score-display">
                <el-progress
                    :percentage="scope.row.relevance_score || 0"
                    :color="getScoreColor(scope.row.relevance_score)"
                    :show-text="false"
                    style="width: 100px; margin: 0 auto;"
                />
                <span class="score-value">{{ scope.row.relevance_score }}</span>
              </div>
            </template>
          </el-table-column>

          <el-table-column
              prop="significance_level"
              label="显著性水平"
              width="120"
              sortable
              align="center"
          >
            <template #default="scope">
              <el-tag
                  :type="getSignificanceTagType(scope.row.significance_level)"
                  effect="dark"
                  size="small"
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
              <el-tag
                  :type="scope.row.experimental_evidence === 'yes' ? 'success' : 'info'"
                  size="small"
              >
                {{ scope.row.experimental_evidence === 'yes' ? '有实验支持' : '无实验支持' }}
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column
              prop="main_pathway"
              label="主要代谢通路"
              min-width="200"
              show-overflow-tooltip
          >
            <template #default="scope">
              {{ scope.row.main_pathway || '未指定' }}
            </template>
          </el-table-column>

          <el-table-column
              prop="main_metabolite"
              label="主要代谢产物"
              min-width="180"
              show-overflow-tooltip
          >
            <template #default="scope">
              {{ scope.row.main_metabolite || '未指定' }}
            </template>
          </el-table-column>

          <el-table-column
              label="操作"
              width="100"
              fixed="right"
              align="center"
          >
            <template #default="scope">
              <el-button
                  type="text"
                  size="small"
                  @click="viewDetail(scope.row)"
              >
                <i class="mdi mdi-eye"></i>
                详情
              </el-button>
            </template>
          </el-table-column>
        </el-table>

        <div class="table-footer">
          <div class="pagination-info">
            显示 {{ filteredData.length }} 条记录中的 {{ Math.min(filteredData.length, 20) }} 条
          </div>
          <el-pagination
              v-if="filteredData.length > 20"
              v-model:current-page="currentPage"
              :page-size="20"
              :total="filteredData.length"
              layout="prev, pager, next, jumper"
              @current-change="handlePageChange"
          />
        </div>
      </el-card>
    </div>
  </div>
</template>

<script>
import * as echarts from 'echarts'
import { microorganismsApi } from '@/api/microorganisms'

export default {
  name: 'CorrelationAnalysis',
  data() {
    return {
      loading: false,

      // 筛选条件
      microorganismFilter: '',
      significanceFilter: '',
      scoreRange: [0, 100],

      // 数据
      microorganisms: [],
      filteredData: [],

      // 分页
      currentPage: 1,

      // 图表实例
      bubbleChart: null
    }
  },
  computed: {
    uniqueMicroorganisms() {
      const names = this.microorganisms.map(m => m.microorganism).filter(Boolean)
      return [...new Set(names)].sort()
    },

    totalRecords() {
      return this.microorganisms.length
    },

    significantCount() {
      return this.microorganisms.filter(
          item => item.significance_level === 'significant'
      ).length
    },

    highScoreCount() {
      return this.microorganisms.filter(
          item => (item.relevance_score || 0) >= 80
      ).length
    },

    withEvidenceCount() {
      return this.microorganisms.filter(
          item => item.experimental_evidence === 'yes'
      ).length
    },

    sortedMicroorganisms() {
      return [...this.filteredData]
          .sort((a, b) => (b.relevance_score || 0) - (a.relevance_score || 0))
          .slice((this.currentPage - 1) * 20, this.currentPage * 20)
    }
  },
  async mounted() {
    await this.loadData()
    this.performAnalysis()
    window.addEventListener('resize', this.handleResize)
  },
  methods: {
    async loadData() {
      try {
        this.loading = true
        const response = await microorganismsApi.getAllList()

        if (response.success) {
          this.microorganisms = response.data
          this.filteredData = [...this.microorganisms]
          console.log('数据加载成功:', this.microorganisms.length, '条记录')
        } else {
          this.$message.error('数据加载失败: ' + response.error)
        }
      } catch (error) {
        console.error('加载数据失败:', error)
        this.$message.error('加载数据失败')
      } finally {
        this.loading = false
      }
    },

    performAnalysis() {
      this.applyFilters()
      this.generateBubbleChart()
    },

    applyFilters() {
      let data = [...this.microorganisms]

      // 微生物筛选
      if (this.microorganismFilter) {
        data = data.filter(item =>
            item.microorganism && item.microorganism.includes(this.microorganismFilter)
        )
      }

      // 显著性筛选
      if (this.significanceFilter) {
        data = data.filter(item =>
            item.significance_level === this.significanceFilter
        )
      }

      // 评分范围筛选
      data = data.filter(item => {
        const score = item.relevance_score || 0
        return score >= this.scoreRange[0] && score <= this.scoreRange[1]
      })

      this.filteredData = data
      this.currentPage = 1
    },

    generateBubbleChart() {
      if (!this.filteredData.length) {
        this.$message.warning('没有符合条件的数据')
        return
      }

      // 清理之前的图表
      if (this.bubbleChart) {
        this.bubbleChart.dispose()
      }

      // 初始化图表
      this.bubbleChart = echarts.init(this.$refs.bubbleChart)

      // 准备数据：使用散点图，大小表示相关性评分，颜色表示显著性
      const data = this.filteredData.map(item => {
        const evidenceIndex = this.getEvidenceIndex(item)
        return {
          name: item.microorganism,
          value: [
            item.relevance_score || 0,
            evidenceIndex,
            item.relevance_score || 0,
            item.significance_level
          ],
          itemStyle: {
            color: this.getSignificanceColor(item.significance_level)
          },
          extra: {
            ...item,
            evidenceIndex
          }
        }
      })

      const option = {
        title: {
          text: '微生物相关性分布',
          subtext: `共 ${this.filteredData.length} 条记录参与分析；X轴=相关性评分，Y轴=证据支持指数`,
          left: 'center',
          textStyle: {
            fontSize: 18,
            fontWeight: 'bold',
            color: '#2c3e50'
          },
          subtextStyle: {
            color: '#6c757d'
          }
        },

        tooltip: {
          trigger: 'item',
          formatter: params => {
            const item = params.data.extra
            return `
              <div style="font-weight: bold; color: #2c3e50; margin-bottom: 8px;">
                ${item.microorganism}
              </div>
              <div style="margin-bottom: 4px;">
                <span style="color: #6c757d;">相关性评分: </span>
                <span style="font-weight: bold; color: #${this.getScoreColor(item.relevance_score).replace('#', '')}">
                  ${item.relevance_score}
                </span>
              </div>
              <div style="margin-bottom: 4px;">
                <span style="color: #6c757d;">显著性: </span>
                <span style="color: ${this.getSignificanceColor(item.significance_level)}; font-weight: bold;">
                  ${this.getSignificanceText(item.significance_level)}
                </span>
              </div>
              <div style="margin-bottom: 4px;">
                <span style="color: #6c757d;">实验依据: </span>
                <span style="color: ${item.experimental_evidence === 'yes' ? '#67c23a' : '#909399'};">
                  ${item.experimental_evidence === 'yes' ? '有实验支持' : '无实验支持'}
                </span>
              </div>
              <div style="margin-bottom: 4px;">
                <span style="color: #6c757d;">证据支持指数: </span>
                <span style="font-weight: bold;">${item.evidenceIndex.toFixed(1)}</span>
              </div>
              ${item.main_pathway ? `<div style="margin-bottom: 4px;">
                <span style="color: #6c757d;">代谢通路: </span>${item.main_pathway}
              </div>` : ''}
            `
          },
          backgroundColor: 'rgba(255, 255, 255, 0.95)',
          borderColor: '#e4e7ed',
          borderWidth: 1,
          textStyle: {
            color: '#2c3e50'
          }
        },

        xAxis: {
          type: 'value',
          name: '相关性评分',
          min: 0,
          max: 100,
          nameLocation: 'middle',
          nameGap: 30
        },

        yAxis: {
          type: 'value',
          name: '证据支持指数',
          min: 0,
          max: 100,
          nameLocation: 'middle',
          nameGap: 45
        },

        visualMap: [
          {
            type: 'continuous',
            dimension: 2, // 第三个值控制大小
            min: 0,
            max: 100,
            calculable: true,
            inRange: {
              symbolSize: [10, 40] // 气泡大小范围
            },
            textStyle: {
              color: '#6c757d'
            },
            left: 'right',
            top: 'bottom'
          }
        ],

        series: [{
          type: 'scatter',
          data: data,
          symbolSize: data => data[2] / 2 + 10, // 根据评分调整大小

          itemStyle: {
            color: params => this.getSignificanceColor(params.data[3]),
            borderColor: '#fff',
            borderWidth: 1,
            shadowBlur: 3,
            shadowColor: 'rgba(0, 0, 0, 0.1)'
          },

          emphasis: {
            itemStyle: {
              shadowBlur: 10,
              shadowColor: 'rgba(0, 0, 0, 0.2)',
              borderWidth: 2,
              borderColor: '#fff'
            }
          },

          label: {
            show: true,
            formatter: params => {
              // 只显示评分高的微生物名称
              return params.data[2] > 70 ? params.name : ''
            },
            position: 'right',
            color: '#2c3e50',
            fontSize: 10,
            fontWeight: 'bold'
          }
        }],

        grid: {
          top: 60,
          right: 100,
          bottom: 60,
          left: 60
        }
      }

      this.bubbleChart.setOption(option)
    },

    // 工具方法
    getSignificanceColor(level) {
      const colors = {
        'significant': '#FF6B6B', // 红色 - 显著
        'unclear': '#FFA726',     // 橙色 - 不明确
        'unknown': '#42A5F5'      // 蓝色 - 未知
      }
      return colors[level] || '#909399'
    },

    getScoreColor(score) {
      if (score >= 80) return '#F56C6C'
      if (score >= 60) return '#E6A23C'
      if (score >= 40) return '#409EFF'
      return '#909399'
    },

    getEvidenceIndex(item) {
      const significanceWeight = {
        significant: 60,
        unclear: 35,
        unknown: 20,
        not_significant: 10
      }
      const evidenceWeight = {
        yes: 25,
        unclear: 10,
        no: 0
      }
      const abundanceChange = String(item.relative_abundance_change || '').toLowerCase()
      const directionWeight = ['increased', 'decreased'].includes(abundanceChange) ? 10 : 5
      const pathwayWeight = item.main_pathway ? 3 : 0
      const metaboliteWeight = item.main_metabolite ? 2 : 0
      const scoreWeight = Math.min(10, Number(item.relevance_score || 0) / 10)

      return Math.min(
        100,
        (significanceWeight[item.significance_level] || 15) +
        (evidenceWeight[item.experimental_evidence] || 0) +
        directionWeight +
        pathwayWeight +
        metaboliteWeight +
        scoreWeight
      )
    },

    getSignificanceTagType(level) {
      const types = {
        'significant': 'danger',
        'unclear': 'warning',
        'unknown': 'primary'
      }
      return types[level] || 'info'
    },

    getSignificanceText(level) {
      const texts = {
        'significant': '显著',
        'unclear': '不明确',
        'unknown': '未知'
      }
      return texts[level] || level
    },

    // 交互方法
    filterBySignificance(significance) {
      this.significanceFilter = significance
      this.performAnalysis()
    },

    filterByScoreRange(range) {
      this.scoreRange = range
      this.performAnalysis()
    },

    filterByEvidence(evidence) {
      // 如果需要，可以添加实验依据筛选
    },

    handleRowClick(row) {
      console.log('点击行:', row)
      // 可以在这里实现行点击逻辑
    },

    viewDetail(row) {
      this.$emit('view-detail', row)
    },

    exportData() {
      const dataStr = JSON.stringify(this.filteredData, null, 2)
      const dataUri = 'data:application/json;charset=utf-8,'+ encodeURIComponent(dataStr)

      const exportFileDefaultName = `mlgutdb-correlation-${new Date().toISOString().split('T')[0]}.json`

      const linkElement = document.createElement('a')
      linkElement.setAttribute('href', dataUri)
      linkElement.setAttribute('download', exportFileDefaultName)
      linkElement.click()

      this.$message.success('数据导出成功')
    },

    resetFilters() {
      this.microorganismFilter = ''
      this.significanceFilter = ''
      this.scoreRange = [0, 100]
      this.performAnalysis()
    },

    handlePageChange(page) {
      this.currentPage = page
      // 可以在这里添加滚动到顶部的逻辑
    },

    handleResize() {
      if (this.bubbleChart) {
        this.bubbleChart.resize()
      }
    },

    beforeUnmount() {
      if (this.bubbleChart) {
        this.bubbleChart.dispose()
      }
      window.removeEventListener('resize', this.handleResize)
    }
  }
}
</script>

<style scoped>
.correlation-analysis {
  padding: 20px;
}

.analysis-header {
  text-align: center;
  margin-bottom: 30px;
}

.analysis-header h3 {
  color: #2c3e50;
  margin-bottom: 10px;
  font-size: 1.8rem;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
}

.analysis-header p {
  color: #6c757d;
  margin-bottom: 10px;
  font-size: 1.1rem;
}

.data-source-info {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: #f8f9fa;
  padding: 8px 16px;
  border-radius: 20px;
  color: #667eea;
  font-weight: 500;
  font-size: 0.9rem;
  border: 1px solid #e9ecef;
}

.analysis-controls {
  margin-bottom: 30px;
}

.control-group {
  margin-bottom: 0;
}

.control-label {
  display: block;
  margin-bottom: 8px;
  color: #6c757d;
  font-size: 0.9rem;
  font-weight: 500;
}

.action-buttons {
  display: flex;
  gap: 10px;
}

/* 统计卡片 */
.stats-overview {
  margin-bottom: 30px;
}

.stat-card {
  background: white;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
  display: flex;
  align-items: center;
  gap: 15px;
  cursor: pointer;
  transition: all 0.3s ease;
  border: 2px solid transparent;
  height: 100%;
}

.stat-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.12);
  border-color: #667eea;
}

.stat-icon {
  width: 60px;
  height: 60px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 1.8rem;
  flex-shrink: 0;
}

.bg-primary { background: linear-gradient(135deg, #667eea, #764ba2); }
.bg-success { background: linear-gradient(135deg, #43e97b, #38f9d7); }
.bg-warning { background: linear-gradient(135deg, #fa709a, #fee140); }
.bg-info { background: linear-gradient(135deg, #4facfe, #00f2fe); }

.stat-content {
  flex: 1;
}

.stat-number {
  font-size: 1.8rem;
  font-weight: 700;
  color: #2c3e50;
  margin-bottom: 4px;
  line-height: 1;
}

.stat-label {
  font-size: 0.9rem;
  color: #6c757d;
  font-weight: 500;
  margin-bottom: 4px;
}

.stat-trend {
  font-size: 0.8rem;
  color: #adb5bd;
  font-weight: 500;
}

/* 主图表区域 */
.main-chart-area {
  margin-bottom: 30px;
}

.chart-header {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.chart-header h4 {
  color: #2c3e50;
  margin: 0;
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 1.2rem;
}

.chart-subtitle {
  color: #6c757d;
  font-size: 0.9rem;
}

.chart-container {
  padding: 10px 0;
}

.chart-legend {
  display: flex;
  justify-content: center;
  gap: 30px;
  margin-top: 20px;
  flex-wrap: wrap;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.legend-color {
  width: 16px;
  height: 16px;
  border-radius: 4px;
}

.legend-icon {
  font-size: 1.2rem;
  color: #6c757d;
}

.legend-text {
  color: #6c757d;
  font-size: 0.9rem;
}

/* 详细数据表格 */
.detailed-data {
  margin-bottom: 30px;
}

.table-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.table-header h4 {
  color: #2c3e50;
  margin: 0;
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 1.2rem;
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
  display: flex;
  align-items: center;
  gap: 8px;
}

.microbe-id {
  font-size: 0.8rem;
  color: #909399;
  font-family: monospace;
}

.score-display {
  display: flex;
  align-items: center;
  gap: 10px;
}

.score-value {
  font-weight: 600;
  color: #2c3e50;
  min-width: 30px;
}

.success {
  color: #67C23A;
}

.danger {
  color: #F56C6C;
}

.table-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 20px;
  padding-top: 20px;
  border-top: 1px solid #f0f0f0;
}

.pagination-info {
  color: #6c757d;
  font-size: 0.9rem;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .analysis-controls .el-col,
  .stats-overview .el-col {
    margin-bottom: 20px;
    width: 100%;
  }

  .chart-legend {
    flex-direction: column;
    gap: 10px;
    align-items: flex-start;
  }

  .table-header {
    flex-direction: column;
    gap: 15px;
    align-items: flex-start;
  }

  .table-footer {
    flex-direction: column;
    gap: 15px;
  }

  .stat-card {
    padding: 15px;
  }

  .stat-icon {
    width: 50px;
    height: 50px;
    font-size: 1.5rem;
  }

  .stat-number {
    font-size: 1.5rem;
  }
}

/* 动画效果 */
.fade-enter-active, .fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from, .fade-leave-to {
  opacity: 0;
}
</style>
