<template>
  <div class="real-enrichment-analysis">
    <div class="analysis-header">
      <h2>微生物机制主题富集分析</h2>
      <p>基于数据库全量微生物的标准化机制主题进行富集检验</p>
    </div>

    <el-alert
        :title="comparisonLabel"
        :description="methodology"
        type="info"
        :closable="false"
        show-icon
        class="methodology-alert"
    />

    <!-- 统计概览 -->
    <el-row :gutter="20" class="stats-overview">
      <el-col :span="6">
        <el-card>
          <div class="stat-card">
            <i class="mdi mdi-bacteria stat-icon"></i>
            <div class="stat-content">
              <div class="stat-value">{{ stats.analyzedMicrobes }}</div>
              <div class="stat-label">分析微生物数</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card>
          <div class="stat-card">
            <i class="mdi mdi-chart-line stat-icon" style="color: #f56c6c;"></i>
            <div class="stat-content">
              <div class="stat-value" style="color: #f56c6c;">{{ stats.significantMicrobes }}</div>
              <div class="stat-label">目标分组微生物数</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card>
          <div class="stat-card">
            <i class="mdi mdi-chart-timeline stat-icon" style="color: #667eea;"></i>
            <div class="stat-content">
              <div class="stat-value" style="color: #667eea;">{{ stats.pathwaysInvolved }}</div>
              <div class="stat-label">机制主题数</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card>
          <div class="stat-card">
            <i class="mdi mdi-star stat-icon" style="color: #e6a23c;"></i>
            <div class="stat-content">
              <div class="stat-value" style="color: #e6a23c;">{{ stats.enrichedPathways }}</div>
              <div class="stat-label">富集通路数</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 交互控制区域 -->
    <el-card class="interactive-controls">
      <el-row :gutter="20">
        <el-col :span="8">
          <div class="control-item">
            <label>显示通路数量</label>
            <el-slider
                v-model="displayCount"
                :min="5"
                :max="20"
                :step="1"
                show-input
            ></el-slider>
          </div>
        </el-col>
        <el-col :span="8">
          <div class="control-item">
            <label>气泡大小范围</label>
            <el-slider
                v-model="bubbleSizeRange"
                range
                :min="10"
                :max="50"
                :step="5"
            ></el-slider>
          </div>
        </el-col>
        <el-col :span="8">
          <div class="control-item">
            <label>分析分组</label>
            <el-select v-model="targetGroup" style="width: 100%" @change="reloadEnrichment">
              <el-option label="AD相关升高型" value="increase"></el-option>
              <el-option label="AD相关降低型" value="decrease"></el-option>
            </el-select>
          </div>
        </el-col>
        <el-col :span="8">
          <div class="control-item">
            <label>筛选条件</label>
            <el-select
                v-model="filterCondition"
                multiple
                placeholder="选择筛选条件"
                style="width: 100%"
            >
              <el-option label="高度显著 (FDR < 0.05)" value="highly_sig"></el-option>
              <el-option label="显著 (FDR < 0.1)" value="sig"></el-option>
              <el-option label="相关微生物 ≥ 5" value="microbe_5"></el-option>
              <el-option label="log2富集分数 ≥ 0.5" value="score_20"></el-option>
            </el-select>
          </div>
        </el-col>
      </el-row>
    </el-card>

    <!-- 主要图表区域 -->
    <el-row :gutter="20" class="main-chart-area">
      <el-col :span="16">
        <el-card>
          <template #header>
            <div class="chart-header">
              <span>机制主题富集分析</span>
              <div class="chart-actions">
                <el-button size="small" @click="downloadChart">
                  <i class="mdi mdi-download"></i> 下载
                </el-button>
                <el-button size="small" @click="resetZoom">
                  <i class="mdi mdi-refresh"></i> 重置
                </el-button>
              </div>
            </div>
          </template>

          <!-- 气泡图容器 -->
          <div class="chart-container">
            <div ref="bubbleChart" class="bubble-chart"></div>
            <div class="chart-toolbar">
              <el-button-group size="mini">
                <el-button @click="zoomIn" title="放大">
                  <i class="mdi mdi-magnify-plus"></i>
                </el-button>
                <el-button @click="zoomOut" title="缩小">
                  <i class="mdi mdi-magnify-minus"></i>
                </el-button>
                <el-button @click="showAllData" title="显示全部">
                  <i class="mdi mdi-fit-to-page"></i>
                </el-button>
              </el-button-group>
            <div class="chart-info">
              点击气泡查看详情，纵轴为 -log10(P)
            </div>
            </div>
          </div>

          <!-- 气泡图图例 -->
          <div class="chart-legend">
            <div class="legend-item" v-for="item in legendItems" :key="item.label">
              <span class="legend-dot" :style="{ background: item.color }"></span>
              <span class="legend-label">{{ item.label }}</span>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="8">
        <!-- 选中的通路详情 -->
        <el-card class="selected-detail" v-if="selectedPathway">
          <template #header>
            <div class="detail-header">
              <span>选中主题详情</span>
              <el-tag :type="getFDRType(selectedPathway.fdr)" size="small">
                {{ getFDRLabel(selectedPathway.fdr) }}
              </el-tag>
            </div>
          </template>

          <div class="detail-content">
            <h3>{{ selectedPathway.name }}</h3>

            <div class="detail-stats">
              <div class="stat-row">
                <span class="stat-label">富集分数:</span>
                <span class="stat-value">{{ selectedPathway.enrichmentScore.toFixed(2) }}</span>
              </div>
              <div class="stat-row">
                <span class="stat-label">P值:</span>
                <span class="stat-value">{{ selectedPathway.pValue.toExponential(2) }}</span>
              </div>
              <div class="stat-row">
                <span class="stat-label">FDR:</span>
                <span class="stat-value">{{ selectedPathway.fdr.toFixed(4) }}</span>
              </div>
              <div class="stat-row">
                <span class="stat-label">相关微生物:</span>
                <span class="stat-value">{{ selectedPathway.microbeCount }}个</span>
              </div>
            </div>

            <div class="microbe-section">
              <h4>相关微生物列表</h4>
              <div class="microbe-tags">
                <el-tag
                    v-for="microbe in selectedPathway.microbes"
                    :key="microbe"
                    size="small"
                    class="microbe-tag"
                    @click="searchMicrobe(microbe)"
                >
                  {{ microbe }}
                </el-tag>
              </div>
            </div>
          </div>
        </el-card>

        <!-- 默认显示的Top通路 -->
        <el-card v-else>
          <template #header>
            <span>Top 5 富集主题</span>
          </template>

          <div class="top-pathways">
            <div
                v-for="(pathway, index) in topPathways"
                :key="pathway.name"
                class="pathway-item"
                @click="selectPathway(pathway)"
                :class="{ selected: hoverIndex === index }"
                @mouseenter="hoverIndex = index"
                @mouseleave="hoverIndex = -1"
            >
              <div class="pathway-rank">
                <el-tag size="small" :type="getRankType(index)">
                  #{{ index + 1 }}
                </el-tag>
              </div>
              <div class="pathway-info">
                <h4>{{ pathway.name }}</h4>
                <div class="pathway-meta">
                  <span class="meta-item">
                    <i class="mdi mdi-bacteria"></i>
                    {{ pathway.microbeCount }}
                  </span>
                  <span class="meta-item">
                    <i class="mdi mdi-chart-line"></i>
                    {{ pathway.enrichmentScore.toFixed(1) }}
                  </span>
                  <span class="meta-item">
                    <i class="mdi mdi-star"></i>
                    {{ pathway.fdr.toFixed(3) }}
                  </span>
                </div>
              </div>
              <i class="mdi mdi-chevron-right arrow"></i>
            </div>
          </div>
        </el-card>

        <!-- 数据表格 -->
        <el-card style="margin-top: 20px;">
          <template #header>
            <span>详细数据</span>
            <el-button
                size="small"
                @click="exportData"
                style="float: right;"
            >
              <i class="mdi mdi-export"></i> 导出CSV
            </el-button>
          </template>

          <el-table
              :data="filteredResults"
              height="300"
              style="width: 100%"
              @row-click="handleRowClick"
          >
            <el-table-column prop="name" label="通路名称" width="180" show-overflow-tooltip></el-table-column>
            <el-table-column label="显著性" width="100">
              <template #default="{ row }">
                <el-tag
                    :type="getFDRType(row.fdr)"
                    size="small"
                >
                  {{ row.fdr < 0.05 ? '***' : row.fdr < 0.1 ? '**' : '*' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="microbeCount" label="微生物数" width="90" sortable></el-table-column>
            <el-table-column prop="enrichmentScore" label="富集分数" width="100" sortable>
              <template #default="{ row }">
                {{ row.enrichmentScore.toFixed(1) }}
              </template>
            </el-table-column>
            <el-table-column label="操作" width="60">
              <template #default="{ row }">
                <el-button
                    type="text"
                    size="small"
                    @click.stop="selectPathway(row)"
                    title="查看详情"
                >
                  <i class="mdi mdi-eye"></i>
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script>
import * as echarts from 'echarts'
import { analysisApi } from '@/api/analysis'

export default {
  name: 'RealEnrichmentAnalysis',
  data() {
    return {
      stats: {
        analyzedMicrobes: 0,
        significantMicrobes: 0,
        pathwaysInvolved: 0,
        enrichedPathways: 0
      },
      enrichmentResults: [],
      loading: true,
      targetGroup: 'increase',
      comparisonLabel: 'AD相关升高型',
      methodology: '',

      // 交互控制
      displayCount: 15,
      bubbleSizeRange: [20, 40],
      filterCondition: [],
      selectedPathway: null,
      hoverIndex: -1,
      chartInstance: null
    }
  },
  computed: {
    topPathways() {
      return this.enrichmentResults.slice(0, 5)
    },

    filteredResults() {
      let results = this.enrichmentResults.slice(0, this.displayCount)

      // 应用筛选条件
      if (this.filterCondition.length > 0) {
        results = results.filter(pathway => {
          if (this.filterCondition.includes('highly_sig') && pathway.fdr >= 0.05) return false
          if (this.filterCondition.includes('sig') && pathway.fdr >= 0.1) return false
          if (this.filterCondition.includes('microbe_5') && pathway.microbeCount < 5) return false
          if (this.filterCondition.includes('score_20') && pathway.enrichmentScore < 0.5) return false
          return true
        })
      }

      return results
    },

    legendItems() {
      return [
        { label: '高度显著 (FDR < 0.05)', color: '#f56c6c' },
        { label: '显著 (FDR < 0.1)', color: '#e6a23c' },
        { label: '边缘显著', color: '#67c23a' },
        { label: '气泡大小表示富集分数', color: '#909399' }
      ]
    }
  },
  watch: {
    displayCount() {
      this.updateChart()
    },
    bubbleSizeRange() {
      this.updateChart()
    },
    filterCondition() {
      this.updateChart()
    }
  },
  async mounted() {
    await this.loadRealEnrichmentAnalysis()
    this.initChart()
  },
  methods: {
    async reloadEnrichment() {
      this.selectedPathway = null
      await this.loadRealEnrichmentAnalysis()
      this.updateChart()
    },

    async loadRealEnrichmentAnalysis() {
      this.loading = true
      try {
        const response = await analysisApi.getEnrichment({
          target_group: this.targetGroup,
          scope: 'full'
        })
        if (!response.success) throw new Error('数据加载失败')

        this.methodology = response.data.methodology || ''
        this.comparisonLabel = response.data.comparisonLabel || '机制主题富集分析'
        this.enrichmentResults = Array.isArray(response.data.results) ? response.data.results : []
        this.stats = response.data.stats || this.stats

      } catch (error) {
        console.error('富集分析失败:', error)
        this.$message.error('分析失败: ' + error.message)
      } finally {
        this.loading = false
      }
    },

    initChart() {
      this.chartInstance = echarts.init(this.$refs.bubbleChart)
      this.updateChart()

      // 绑定点击事件
      this.chartInstance.on('click', params => {
        if (params.data) {
          this.selectPathway(params.data)
        }
      })
    },

    updateChart() {
      if (!this.chartInstance) return

      const data = this.filteredResults.map(item => ({
        ...item,
        value: [
          item.microbeCount,           // x轴
          -Math.log10(item.pValue),    // y轴
          item.enrichmentScore         // 气泡大小
        ],
        itemStyle: {
          color: this.getBubbleColor(item.fdr),
          opacity: 0.8
        },
        emphasis: {
          itemStyle: {
            opacity: 1,
            shadowBlur: 10,
            shadowColor: 'rgba(0, 0, 0, 0.5)'
          }
        }
      }))

      const option = {
        title: {
          text: `${this.comparisonLabel}机制主题富集分析`,
          left: 'center',
          textStyle: {
            fontSize: 16,
            fontWeight: 'normal'
          }
        },
        tooltip: {
          trigger: 'item',
          formatter: params => {
            return `
              <div style="padding: 10px;">
                <strong style="font-size: 14px;">${params.data.name}</strong>
                <div style="margin-top: 8px;">
                  <div>相关微生物数: <strong>${params.data.value[0]}</strong></div>
                  <div>富集显著性: <strong>${params.data.value[1].toFixed(2)}</strong></div>
                  <div>log2富集分数: <strong>${params.data.value[2].toFixed(2)}</strong></div>
                  <div>FDR: <strong>${params.data.fdr.toFixed(4)}</strong></div>
                </div>
              </div>
            `
          },
          backgroundColor: 'rgba(255, 255, 255, 0.95)',
          borderColor: '#ddd',
          borderWidth: 1,
          textStyle: {
            color: '#333'
          }
        },
        xAxis: {
          name: '目标分组微生物数',
          nameLocation: 'middle',
          nameGap: 25,
          axisLine: {
            lineStyle: {
              color: '#ccc'
            }
          },
          splitLine: {
            lineStyle: {
              type: 'dashed'
            }
          }
        },
        yAxis: {
          name: '-log₁₀(P值)',
          nameLocation: 'middle',
          nameGap: 35,
          axisLine: {
            lineStyle: {
              color: '#ccc'
            }
          },
          splitLine: {
            lineStyle: {
              type: 'dashed'
            }
          }
        },
        series: [{
          type: 'scatter',
          data: data,
          symbolSize: params => {
            const size = params[2] * 0.5 // 缩小气泡大小
            return Math.max(this.bubbleSizeRange[0], Math.min(size, this.bubbleSizeRange[1]))
          },
          label: {
            show: true,
            formatter: params => {
              return params.data.name.length > 15
                  ? params.data.name.substring(0, 12) + '...'
                  : params.data.name
            },
            position: 'top',
            color: '#666',
            fontSize: 10
          }
        }],
        grid: {
          left: '12%',
          right: '8%',
          bottom: '15%',
          top: '20%'
        },
        dataZoom: [
          {
            type: 'slider',
            xAxisIndex: 0,
            filterMode: 'filter'
          },
          {
            type: 'slider',
            yAxisIndex: 0,
            filterMode: 'filter'
          },
          {
            type: 'inside',
            xAxisIndex: 0,
            filterMode: 'filter'
          },
          {
            type: 'inside',
            yAxisIndex: 0,
            filterMode: 'filter'
          }
        ]
      }

      this.chartInstance.setOption(option, true)
    },

    // 交互方法
    selectPathway(pathway) {
      this.selectedPathway = pathway
      this.$nextTick(() => {
        // 滚动到详情区域
        const detailCard = document.querySelector('.selected-detail')
        if (detailCard) {
          detailCard.scrollIntoView({ behavior: 'smooth', block: 'start' })
        }
      })
    },

    handleRowClick(row) {
      this.selectPathway(row)
    },

    searchMicrobe(microbe) {
      this.$router.push({
        path: '/search-results',
        query: { q: microbe }
      })
    },

    zoomIn() {
      this.chartInstance.dispatchAction({
        type: 'dataZoom',
        xAxisIndex: 0,
        yAxisIndex: 0,
        percent: 20
      })
    },

    zoomOut() {
      this.chartInstance.dispatchAction({
        type: 'dataZoom',
        xAxisIndex: 0,
        yAxisIndex: 0,
        percent: -20
      })
    },

    resetZoom() {
      this.chartInstance.dispatchAction({
        type: 'dataZoom',
        xAxisIndex: 0,
        yAxisIndex: 0,
        start: 0,
        end: 100
      })
    },

    showAllData() {
      this.displayCount = 20
      this.filterCondition = []
      this.updateChart()
    },

    downloadChart() {
      const chartData = this.chartInstance.getDataURL({
        type: 'png',
        pixelRatio: 2,
        backgroundColor: '#fff'
      })

      const link = document.createElement('a')
      link.href = chartData
      link.download = '富集分析气泡图.png'
      link.click()
    },

    exportData() {
      const csvContent = this.convertToCSV(this.enrichmentResults)
      const blob = new Blob(['\uFEFF' + csvContent], { type: 'text/csv;charset=utf-8;' })
      const link = document.createElement('a')
      link.href = URL.createObjectURL(blob)
      link.download = '富集分析数据.csv'
      link.click()
    },

    convertToCSV(data) {
      const headers = ['通路名称', '相关微生物数', '富集分数', 'P值', 'FDR', '相关微生物列表']
      const rows = data.map(item => [
        `"${item.name}"`,
        item.microbeCount,
        item.enrichmentScore.toFixed(2),
        item.pValue.toExponential(2),
        item.fdr.toFixed(4),
        `"${item.microbes.join(';')}"`
      ])

      return [headers, ...rows].map(row => row.join(',')).join('\n')
    },

    // 辅助方法
    getBubbleColor(fdr) {
      if (fdr < 0.05) return '#f56c6c'
      if (fdr < 0.1) return '#e6a23c'
      return '#67c23a'
    },

    getFDRType(fdr) {
      if (fdr < 0.05) return 'danger'
      if (fdr < 0.1) return 'warning'
      return 'success'
    },

    getFDRLabel(fdr) {
      if (fdr < 0.05) return '高度显著'
      if (fdr < 0.1) return '显著'
      return '边缘显著'
    },

    getRankType(index) {
      const types = ['danger', 'warning', 'success', 'info', '']
      return types[index] || ''
    }
  },
  beforeUnmount() {
    if (this.chartInstance) {
      this.chartInstance.dispose()
    }
  }
}
</script>

<style scoped>
.real-enrichment-analysis {
  padding: 20px;
}

.analysis-header {
  text-align: center;
  margin-bottom: 30px;
}

.analysis-header h2 {
  color: #2c3e50;
  margin-bottom: 10px;
  font-size: 1.8rem;
}

.analysis-header p {
  color: #6c757d;
  font-size: 1rem;
}

/* 统计卡片样式 */
.stats-overview {
  margin-bottom: 20px;
}

.stat-card {
  display: flex;
  align-items: center;
  padding: 10px;
}

.stat-icon {
  font-size: 2rem;
  margin-right: 15px;
  color: #667eea;
}

.stat-content {
  flex: 1;
}

.stat-value {
  font-size: 1.8rem;
  font-weight: bold;
  color: #2c3e50;
  line-height: 1;
  margin-bottom: 5px;
}

.stat-label {
  font-size: 0.9rem;
  color: #6c757d;
}

/* 交互控制 */
.interactive-controls {
  margin-bottom: 20px;
}

.control-item {
  margin-bottom: 0;
}

.control-item label {
  display: block;
  margin-bottom: 8px;
  font-weight: 500;
  color: #2c3e50;
  font-size: 0.9rem;
}

/* 图表容器 */
.chart-container {
  position: relative;
  height: 400px; /* 减小高度 */
  margin-bottom: 10px;
}

.bubble-chart {
  width: 100%;
  height: 100%;
}

.chart-toolbar {
  position: absolute;
  top: 10px;
  right: 10px;
  display: flex;
  align-items: center;
  gap: 10px;
}

.chart-info {
  font-size: 0.8rem;
  color: #6c757d;
  background: rgba(255, 255, 255, 0.9);
  padding: 4px 8px;
  border-radius: 4px;
}

/* 图例 */
.chart-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 15px;
  margin-top: 10px;
  padding: 10px 0;
  border-top: 1px solid #f0f0f0;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 6px;
}

.legend-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
}

.legend-label {
  font-size: 0.85rem;
  color: #6c757d;
}

/* 选中通路详情 */
.selected-detail {
  margin-bottom: 20px;
}

.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.detail-content h3 {
  margin: 0 0 15px 0;
  color: #2c3e50;
  font-size: 1.2rem;
}

.detail-stats {
  margin-bottom: 20px;
  padding: 15px;
  background: #f8f9fa;
  border-radius: 8px;
}

.stat-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px solid #e8e8e8;
}

.stat-row:last-child {
  border-bottom: none;
}

.stat-label {
  color: #6c757d;
}

.stat-value {
  color: #2c3e50;
  font-weight: 600;
}

.microbe-section h4 {
  margin: 0 0 10px 0;
  color: #2c3e50;
  font-size: 1rem;
}

.microbe-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.microbe-tag {
  cursor: pointer;
  transition: all 0.2s;
}

.microbe-tag:hover {
  transform: translateY(-2px);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
}

/* Top通路列表 */
.top-pathways {
  padding: 5px 0;
}

.pathway-item {
  display: flex;
  align-items: center;
  padding: 12px 10px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  border: 1px solid transparent;
}

.pathway-item:hover,
.pathway-item.selected {
  background: #f8f9fa;
  border-color: #e8e8e8;
}

.pathway-rank {
  margin-right: 12px;
}

.pathway-info {
  flex: 1;
}

.pathway-info h4 {
  margin: 0 0 5px 0;
  font-size: 0.95rem;
  color: #2c3e50;
  line-height: 1.3;
}

.pathway-meta {
  display: flex;
  gap: 12px;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 0.8rem;
  color: #6c757d;
}

.arrow {
  color: #ccc;
  font-size: 1.2rem;
}

/* 表格 */
.el-table {
  font-size: 0.85rem;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .main-chart-area {
    flex-direction: column;
  }

  .chart-container {
    height: 300px;
  }

  .chart-toolbar {
    flex-direction: column;
    align-items: flex-end;
  }

  .chart-info {
    display: none;
  }
}
</style>
