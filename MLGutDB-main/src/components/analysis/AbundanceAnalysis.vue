<template>
  <div class="abundance-analysis">
    <div class="analysis-header">
      <h3>微生物丰度分析</h3>
      <p class="subtitle">基于数据库真实数据的微生物丰度变化分析</p>
      <div class="header-stats">
        <div class="stat-item">
          <div class="stat-value">{{ increasedCount }}</div>
          <div class="stat-label">丰度增加</div>
        </div>
        <div class="stat-item">
          <div class="stat-value">{{ decreasedCount }}</div>
          <div class="stat-label">丰度减少</div>
        </div>
        <div class="stat-item">
          <div class="stat-value">{{ totalCount }}</div>
          <div class="stat-label">总记录数</div>
        </div>
      </div>
    </div>

    <div class="analysis-controls">
      <el-row :gutter="20">
        <el-col :span="8">
          <div class="control-group">
            <label class="control-label">显示数量</label>
            <el-select v-model="displayCount" style="width: 100%">
              <el-option label="前10个" :value="10"></el-option>
              <el-option label="前20个" :value="20"></el-option>
              <el-option label="全部显示" :value="0"></el-option>
            </el-select>
          </div>
        </el-col>
        <el-col :span="8">
          <div class="control-group">
            <label class="control-label">排序方式</label>
            <el-select v-model="sortBy" style="width: 100%">
              <el-option label="按相关性评分" value="score"></el-option>
              <el-option label="按字母顺序" value="name"></el-option>
              <el-option label="按丰度变化分组" value="change"></el-option>
            </el-select>
          </div>
        </el-col>
        <el-col :span="8">
          <div class="control-group">
            <label class="control-label">图表类型</label>
            <el-select v-model="chartType" style="width: 100%">
              <el-option label="柱状图对比" value="bar_compare"></el-option>
              <el-option label="分组柱状图" value="bar_group"></el-option>
              <el-option label="百分比堆叠图" value="stacked"></el-option>
            </el-select>
          </div>
        </el-col>
      </el-row>
    </div>

    <div class="analysis-content">
      <!-- 主要图表区域 -->
      <div class="main-chart-area">
        <div class="chart-container">
          <div class="chart-title">
            <h4>{{ chartTitle }}</h4>
            <el-button size="small" @click="refreshChart" type="primary" plain>
              <i class="el-icon-refresh"></i>
              刷新图表
            </el-button>
          </div>
          <div ref="chart" style="height: 450px;"></div>
        </div>
      </div>

      <!-- 统计摘要 -->
      <div class="stats-summary">
        <h4>丰度变化统计摘要</h4>
        <el-row :gutter="20">
          <el-col :span="12">
            <div class="summary-card">
              <div class="summary-header">
                <i class="el-icon-top" style="color: #f56c6c"></i>
                <span class="summary-title">丰度增加</span>
              </div>
              <div class="summary-content">
                <div class="summary-value">{{ increasedCount }}</div>
                <div class="summary-percent">{{ increasedPercent }}%</div>
                <div class="summary-desc">AD患者中相对丰度增加的微生物</div>
              </div>
            </div>
          </el-col>
          <el-col :span="12">
            <div class="summary-card">
              <div class="summary-header">
                <i class="el-icon-bottom" style="color: #67c23a"></i>
                <span class="summary-title">丰度减少</span>
              </div>
              <div class="summary-content">
                <div class="summary-value">{{ decreasedCount }}</div>
                <div class="summary-percent">{{ decreasedPercent }}%</div>
                <div class="summary-desc">AD患者中相对丰度减少的微生物</div>
              </div>
            </div>
          </el-col>
        </el-row>
      </div>

      <!-- 详细数据表格 -->
      <div class="data-table-section">
        <div class="table-header">
          <h4>微生物丰度详细数据</h4>
          <el-input
              v-model="searchQuery"
              placeholder="搜索微生物..."
              prefix-icon="el-icon-search"
              style="width: 300px"
              clearable
          />
        </div>
        <div class="table-container">
          <el-table
              :data="filteredData"
              style="width: 100%"
              stripe
              @row-click="handleRowClick"
              highlight-current-row
          >
            <el-table-column prop="microorganism" label="微生物" width="200" fixed>
              <template #default="scope">
                <div class="microbe-info">
                  <div class="microbe-name">{{ scope.row.microorganism }}</div>
                  <div class="microbe-id">{{ scope.row.microorganism_id || '无ID' }}</div>
                </div>
              </template>
            </el-table-column>
            <el-table-column label="丰度变化" width="120">
              <template #default="scope">
                <div class="change-indicator" :class="getChangeClass(scope.row.relative_abundance_change)">
                  <i :class="scope.row.relative_abundance_change === 'increased' ? 'el-icon-top' : 'el-icon-bottom'"></i>
                  <span>{{ scope.row.relative_abundance_change === 'increased' ? '增加' : '减少' }}</span>
                </div>
              </template>
            </el-table-column>
            <el-table-column label="变化强度" width="120">
              <template #default="scope">
                <div class="intensity-bar">
                  <div
                      class="intensity-fill"
                      :class="scope.row.relative_abundance_change"
                      :style="{ width: getIntensityWidth(scope.row.relevance_score) + '%' }"
                  ></div>
                  <span class="intensity-value">{{ scope.row.relevance_score }}</span>
                </div>
              </template>
            </el-table-column>
            <el-table-column prop="fold_change" label="倍数变化" width="120">
              <template #default="scope">
                <div class="fold-change" :class="scope.row.relative_abundance_change">
                  {{ scope.row.fold_change || 'N/A' }}
                </div>
              </template>
            </el-table-column>
            <el-table-column prop="p_value" label="P值" width="120">
              <template #default="scope">
                <div class="p-value" :class="getPValueClass(scope.row.p_value)">
                  {{ scope.row.p_value || 'N/A' }}
                </div>
              </template>
            </el-table-column>
            <el-table-column prop="main_pathway" label="相关代谢通路" min-width="200" show-overflow-tooltip>
              <template #default="scope">
                <div class="pathway-info">
                  {{ scope.row.main_pathway || '未指定' }}
                </div>
              </template>
            </el-table-column>
            <el-table-column label="实验依据" width="120">
              <template #default="scope">
                <div class="evidence-badge" :class="scope.row.experimental_evidence">
                  <i :class="scope.row.experimental_evidence === 'yes' ? 'el-icon-success' : 'el-icon-warning'"></i>
                  {{ scope.row.experimental_evidence === 'yes' ? '有支持' : '待验证' }}
                </div>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import * as echarts from 'echarts'
import { microorganismsApi } from '@/api/microorganisms'

export default {
  name: 'AbundanceAnalysis',
  data() {
    return {
      microorganisms: [],
      displayCount: 0,
      sortBy: 'score',
      chartType: 'bar_compare',
      searchQuery: '',
      loading: false,
      chart: null
    }
  },
  computed: {
    filteredData() {
      let data = [...this.microorganisms]

      // 搜索过滤
      if (this.searchQuery) {
        const query = this.searchQuery.toLowerCase()
        data = data.filter(item =>
            item.microorganism.toLowerCase().includes(query) ||
            (item.microorganism_id && item.microorganism_id.toLowerCase().includes(query)) ||
            (item.main_pathway && item.main_pathway.toLowerCase().includes(query))
        )
      }

      // 排序
      if (this.sortBy === 'score') {
        data.sort((a, b) => b.relevance_score - a.relevance_score)
      } else if (this.sortBy === 'name') {
        data.sort((a, b) => a.microorganism.localeCompare(b.microorganism))
      } else if (this.sortBy === 'change') {
        data.sort((a, b) => {
          // 先按丰度变化分组（增加在前），再按评分排序
          if (a.relative_abundance_change !== b.relative_abundance_change) {
            return a.relative_abundance_change === 'increased' ? -1 : 1
          }
          return b.relevance_score - a.relevance_score
        })
      }

      // 限制显示数量
      if (this.displayCount > 0) {
        data = data.slice(0, this.displayCount)
      }

      return data
    },

    increasedCount() {
      return this.microorganisms.filter(item => item.relative_abundance_change === 'increased').length
    },

    decreasedCount() {
      return this.microorganisms.filter(item => item.relative_abundance_change === 'decreased').length
    },

    totalCount() {
      return this.microorganisms.length
    },

    increasedPercent() {
      return this.totalCount > 0 ? Math.round((this.increasedCount / this.totalCount) * 100) : 0
    },

    decreasedPercent() {
      return this.totalCount > 0 ? Math.round((this.decreasedCount / this.totalCount) * 100) : 0
    },

    chartTitle() {
      const titles = {
        'bar_compare': '微生物丰度变化对比图',
        'bar_group': '丰度变化分组对比图',
        'stacked': '丰度变化百分比堆叠图'
      }
      return titles[this.chartType] || '微生物丰度分析图'
    }
  },
  async mounted() {
    await this.loadData()
    this.$nextTick(() => {
      this.initChart()
    })
  },
  watch: {
    filteredData() {
      this.generateChart()
    },
    chartType() {
      this.generateChart()
    },
    displayCount() {
      this.generateChart()
    },
    sortBy() {
      this.generateChart()
    }
  },
  methods: {
    async loadData() {
      this.loading = true
      try {
        const response = await microorganismsApi.getAllList()
        if (response.success) {
          this.microorganisms = response.data
        }
      } catch (error) {
        console.error('加载数据失败:', error)
        this.$message.error('加载数据失败')
      } finally {
        this.loading = false
      }
    },

    initChart() {
      if (!this.$refs.chart) {
        setTimeout(() => this.initChart(), 100)
        return
      }

      try {
        this.chart = echarts.init(this.$refs.chart)
        this.generateChart()

        // 添加窗口大小变化监听
        window.addEventListener('resize', this.handleResize)
      } catch (error) {
        console.error('初始化图表失败:', error)
      }
    },

    generateChart() {
      if (!this.chart || !this.filteredData.length) return

      const option = this.getChartOption()
      this.chart.setOption(option, true)
    },

    getChartOption() {
      const data = this.filteredData

      switch (this.chartType) {
        case 'bar_compare':
          return this.generateBarCompareChart(data)
        case 'bar_group':
          return this.generateBarGroupChart(data)
        case 'stacked':
          return this.generateStackedChart(data)
        default:
          return this.generateBarCompareChart(data)
      }
    },

    generateBarCompareChart(data) {
      const categories = data.map(item => {
        const name = item.microorganism
        return name.length > 15 ? name.substring(0, 15) + '...' : name
      })

      const increasedScores = data.map(item =>
          item.relative_abundance_change === 'increased' ? item.relevance_score : 0
      )

      const decreasedScores = data.map(item =>
          item.relative_abundance_change === 'decreased' ? item.relevance_score : 0
      )

      return {
        title: {
          text: '微生物丰度变化对比',
          left: 'center',
          textStyle: {
            fontSize: 16,
            fontWeight: 'bold'
          }
        },
        tooltip: {
          trigger: 'axis',
          axisPointer: {
            type: 'shadow'
          },
          formatter: (params) => {
            const item = data[params[0].dataIndex]
            let html = `
              <div style="font-weight: bold; margin-bottom: 5px">${item.microorganism}</div>
              <div style="display: flex; justify-content: space-between;">
                <span>丰度变化:</span>
                <span style="color: ${item.relative_abundance_change === 'increased' ? '#f56c6c' : '#67c23a'}">
                  ${item.relative_abundance_change === 'increased' ? '增加 ↑' : '减少 ↓'}
                </span>
              </div>
              <div style="display: flex; justify-content: space-between;">
                <span>相关性评分:</span>
                <span style="font-weight: bold">${item.relevance_score}</span>
              </div>
            `
            if (item.fold_change) {
              html += `
                <div style="display: flex; justify-content: space-between;">
                  <span>倍数变化:</span>
                  <span style="font-weight: bold">${item.fold_change}</span>
                </div>
              `
            }
            if (item.p_value) {
              html += `
                <div style="display: flex; justify-content: space-between;">
                  <span>P值:</span>
                  <span style="color: ${parseFloat(item.p_value) <= 0.05 ? '#f56c6c' : '#909399'}">
                    ${item.p_value}
                  </span>
                </div>
              `
            }
            return html
          }
        },
        legend: {
          data: ['丰度增加', '丰度减少'],
          top: 30
        },
        grid: {
          left: '3%',
          right: '4%',
          bottom: '10%',
          top: '15%',
          containLabel: true
        },
        xAxis: {
          type: 'category',
          data: categories,
          axisLabel: {
            rotate: 45,
            fontSize: 11,
            interval: 0
          }
        },
        yAxis: {
          type: 'value',
          name: '相关性评分',
          min: 0,
          max: 100
        },
        series: [
          {
            name: '丰度增加',
            type: 'bar',
            stack: 'total',
            data: increasedScores,
            itemStyle: {
              color: '#f56c6c'
            },
            emphasis: {
              focus: 'series'
            }
          },
          {
            name: '丰度减少',
            type: 'bar',
            stack: 'total',
            data: decreasedScores,
            itemStyle: {
              color: '#67c23a'
            },
            emphasis: {
              focus: 'series'
            }
          }
        ],
        dataZoom: [
          {
            type: 'inside',
            start: 0,
            end: 100
          }
        ]
      }
    },

    generateBarGroupChart(data) {
      const increased = data.filter(item => item.relative_abundance_change === 'increased')
      const decreased = data.filter(item => item.relative_abundance_change === 'decreased')

      const categories = ['丰度增加', '丰度减少']

      const increasedScores = increased.map(item => item.relevance_score)
      const decreasedScores = decreased.map(item => item.relevance_score)

      return {
        title: {
          text: '丰度变化分组对比',
          left: 'center'
        },
        tooltip: {
          trigger: 'axis',
          axisPointer: {
            type: 'shadow'
          }
        },
        legend: {
          data: categories
        },
        grid: {
          left: '3%',
          right: '4%',
          bottom: '3%',
          containLabel: true
        },
        xAxis: {
          type: 'value',
          boundaryGap: [0, 0.01]
        },
        yAxis: {
          type: 'category',
          data: ['平均评分', '最高评分', '最低评分']
        },
        series: [
          {
            name: '丰度增加',
            type: 'bar',
            data: [
              this.calculateAverage(increasedScores),
              Math.max(...increasedScores),
              Math.min(...increasedScores)
            ],
            itemStyle: {
              color: '#f56c6c'
            },
            label: {
              show: true,
              position: 'right'
            }
          },
          {
            name: '丰度减少',
            type: 'bar',
            data: [
              this.calculateAverage(decreasedScores),
              Math.max(...decreasedScores),
              Math.min(...decreasedScores)
            ],
            itemStyle: {
              color: '#67c23a'
            },
            label: {
              show: true,
              position: 'right'
            }
          }
        ]
      }
    },

    generateStackedChart(data) {
      const categories = data.map(item => {
        const name = item.microorganism
        return name.length > 15 ? name.substring(0, 15) + '...' : name
      })

      return {
        title: {
          text: '微生物丰度百分比分布',
          left: 'center'
        },
        tooltip: {
          trigger: 'axis',
          axisPointer: {
            type: 'cross'
          },
          formatter: (params) => {
            const item = data[params[0].dataIndex]
            let html = `
              <div style="font-weight: bold">${item.microorganism}</div>
              <div>丰度变化: ${item.relative_abundance_change === 'increased' ? '增加' : '减少'}</div>
              <div>相关性评分: ${item.relevance_score}</div>
            `
            return html
          }
        },
        legend: {
          data: ['丰度增加', '丰度减少'],
          top: 30
        },
        grid: {
          left: '3%',
          right: '4%',
          bottom: '3%',
          containLabel: true
        },
        xAxis: {
          type: 'category',
          data: categories,
          axisLabel: {
            rotate: 45,
            fontSize: 11
          }
        },
        yAxis: {
          type: 'value',
          name: '百分比 (%)',
          max: 100
        },
        series: [
          {
            name: '丰度增加',
            type: 'line',
            stack: 'Total',
            data: data.map(item => item.relative_abundance_change === 'increased' ? item.relevance_score : 0),
            areaStyle: {
              color: 'rgba(245, 108, 108, 0.3)'
            },
            lineStyle: {
              color: '#f56c6c'
            },
            itemStyle: {
              color: '#f56c6c'
            }
          },
          {
            name: '丰度减少',
            type: 'line',
            stack: 'Total',
            data: data.map(item => item.relative_abundance_change === 'decreased' ? item.relevance_score : 0),
            areaStyle: {
              color: 'rgba(103, 194, 58, 0.3)'
            },
            lineStyle: {
              color: '#67c23a'
            },
            itemStyle: {
              color: '#67c23a'
            }
          }
        ]
      }
    },

    calculateAverage(arr) {
      if (!arr.length) return 0
      const sum = arr.reduce((a, b) => a + b, 0)
      return Math.round(sum / arr.length)
    },

    getChangeClass(change) {
      return change === 'increased' ? 'change-increased' : 'change-decreased'
    },

    getIntensityWidth(score) {
      return Math.min(score, 100)
    },

    getPValueClass(pValue) {
      if (!pValue) return 'p-value-na'
      const p = parseFloat(pValue)
      if (p <= 0.001) return 'p-value-highly-sig'
      if (p <= 0.01) return 'p-value-very-sig'
      if (p <= 0.05) return 'p-value-sig'
      return 'p-value-ns'
    },

    handleRowClick(row) {
      console.log('选择微生物:', row)
    },

    refreshChart() {
      this.generateChart()
    },

    handleResize() {
      if (this.chart) {
        this.chart.resize()
      }
    }
  },
  beforeUnmount() {
    if (this.chart) {
      this.chart.dispose()
    }
    window.removeEventListener('resize', this.handleResize)
  }
}
</script>

<style scoped>
.abundance-analysis {
  padding: 20px;
  background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
  min-height: 100vh;
}

.analysis-header {
  text-align: center;
  margin-bottom: 30px;
  background: white;
  padding: 30px;
  border-radius: 16px;
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.08);
}

.analysis-header h3 {
  color: #2c3e50;
  margin-bottom: 10px;
  font-size: 2rem;
  font-weight: 700;
}

.subtitle {
  color: #6c757d;
  font-size: 1.1rem;
  margin-bottom: 30px;
}

.header-stats {
  display: flex;
  justify-content: center;
  gap: 40px;
  margin-top: 20px;
}

.stat-item {
  text-align: center;
  padding: 20px;
  min-width: 120px;
  background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
  border-radius: 12px;
  transition: all 0.3s ease;
}

.stat-item:hover {
  transform: translateY(-5px);
  box-shadow: 0 10px 25px rgba(0, 0, 0, 0.1);
}

.stat-value {
  font-size: 2.5rem;
  font-weight: 700;
  color: #667eea;
  margin-bottom: 5px;
}

.stat-label {
  color: #6c757d;
  font-size: 0.95rem;
  font-weight: 500;
}

.analysis-controls {
  margin-bottom: 30px;
  background: white;
  padding: 25px;
  border-radius: 16px;
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.08);
}

.control-group {
  margin-bottom: 10px;
}

.control-label {
  display: block;
  margin-bottom: 8px;
  color: #495057;
  font-weight: 500;
  font-size: 0.9rem;
}

.main-chart-area {
  margin-bottom: 30px;
}

.chart-container {
  background: white;
  padding: 25px;
  border-radius: 16px;
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.08);
}

.chart-title {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding-bottom: 15px;
  border-bottom: 2px solid #f0f0f0;
}

.chart-title h4 {
  color: #2c3e50;
  margin: 0;
  font-size: 1.3rem;
  font-weight: 600;
}

.stats-summary {
  margin-bottom: 30px;
}

.stats-summary h4 {
  color: #2c3e50;
  margin-bottom: 20px;
  font-size: 1.2rem;
  padding-bottom: 10px;
  border-bottom: 2px solid #667eea;
}

.summary-card {
  background: white;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.08);
  transition: all 0.3s ease;
  height: 100%;
}

.summary-card:hover {
  transform: translateY(-3px);
  box-shadow: 0 8px 25px rgba(0, 0, 0, 0.12);
}

.summary-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 15px;
}

.summary-header i {
  font-size: 1.5rem;
  font-weight: bold;
}

.summary-title {
  font-size: 1.1rem;
  font-weight: 600;
  color: #2c3e50;
}

.summary-value {
  font-size: 2.2rem;
  font-weight: 700;
  color: #667eea;
  margin-bottom: 5px;
}

.summary-percent {
  font-size: 1rem;
  color: #6c757d;
  margin-bottom: 10px;
}

.summary-desc {
  font-size: 0.9rem;
  color: #adb5bd;
}

.data-table-section {
  background: white;
  padding: 25px;
  border-radius: 16px;
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.08);
}

.table-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.table-header h4 {
  color: #2c3e50;
  margin: 0;
  font-size: 1.2rem;
  font-weight: 600;
}

.table-container {
  border-radius: 8px;
  overflow: hidden;
  border: 1px solid #f0f0f0;
}

.microbe-info {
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

.change-indicator {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px 8px;
  border-radius: 4px;
  font-weight: 500;
}

.change-indicator.increased {
  background: rgba(245, 108, 108, 0.1);
  color: #f56c6c;
}

.change-indicator.decreased {
  background: rgba(103, 194, 58, 0.1);
  color: #67c23a;
}

.change-indicator i {
  font-weight: bold;
}

.intensity-bar {
  position: relative;
  height: 20px;
  background: #f0f0f0;
  border-radius: 10px;
  overflow: hidden;
}

.intensity-fill {
  position: absolute;
  top: 0;
  left: 0;
  height: 100%;
  transition: width 0.3s ease;
}

.intensity-fill.increased {
  background: linear-gradient(90deg, #f56c6c, #ff9a9e);
}

.intensity-fill.decreased {
  background: linear-gradient(90deg, #67c23a, #95de64);
}

.intensity-value {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  font-size: 0.8rem;
  font-weight: 600;
  color: white;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.2);
}

.fold-change {
  font-weight: 600;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 0.9rem;
}

.fold-change.increased {
  color: #f56c6c;
  background: rgba(245, 108, 108, 0.1);
}

.fold-change.decreased {
  color: #67c23a;
  background: rgba(103, 194, 58, 0.1);
}

.p-value {
  font-family: monospace;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 0.9rem;
}

.p-value-highly-sig {
  color: #f56c6c;
  background: rgba(245, 108, 108, 0.1);
  font-weight: bold;
}

.p-value-very-sig {
  color: #e6a23c;
  background: rgba(230, 162, 60, 0.1);
  font-weight: bold;
}

.p-value-sig {
  color: #409eff;
  background: rgba(64, 158, 255, 0.1);
}

.p-value-ns {
  color: #909399;
}

.p-value-na {
  color: #c0c4cc;
  font-style: italic;
}

.pathway-info {
  color: #495057;
  font-size: 0.9rem;
}

.evidence-badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 10px;
  border-radius: 20px;
  font-size: 0.85rem;
  font-weight: 500;
}

.evidence-badge.yes {
  background: rgba(103, 194, 58, 0.1);
  color: #67c23a;
}

.evidence-badge.no {
  background: rgba(230, 162, 60, 0.1);
  color: #e6a23c;
}

.evidence-badge i {
  font-weight: bold;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .header-stats {
    flex-direction: column;
    gap: 15px;
  }

  .analysis-controls .el-row {
    flex-direction: column;
  }

  .analysis-controls .el-col {
    width: 100%;
    margin-bottom: 15px;
  }

  .table-header {
    flex-direction: column;
    gap: 15px;
    align-items: stretch;
  }

  .table-header h4 {
    text-align: center;
  }
}
</style>
