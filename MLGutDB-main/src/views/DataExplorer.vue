<template>
  <div class="data-explorer-page">
    <Header />
    <div class="main-content">
      <div class="page-header">
        <div class="container">
          <h1 class="page-title">数据探索平台</h1>
          <p class="page-subtitle">交互式数据探索和可视化分析</p>
        </div>
      </div>

      <div class="explorer-content">
        <div class="container">
          <el-row :gutter="20">
            <el-col :span="6">
              <el-card class="filter-panel">
                <template #header>
                  <span>数据筛选</span>
                </template>
                <div class="filter-section">
                  <h4>丰度变化</h4>
                  <el-checkbox-group v-model="filters.abundanceChange">
                    <el-checkbox label="increased">增加</el-checkbox>
                    <el-checkbox label="decreased">减少</el-checkbox>
                  </el-checkbox-group>
                </div>

                <div class="filter-section">
                  <h4>显著性水平</h4>
                  <el-checkbox-group v-model="filters.significance">
                    <el-checkbox label="significant">显著</el-checkbox>
                    <el-checkbox label="unclear">不明确</el-checkbox>
                    <el-checkbox label="unknown">未知</el-checkbox>
                  </el-checkbox-group>
                </div>

                <div class="filter-section">
                  <h4>实验依据</h4>
                  <el-radio-group v-model="filters.evidence">
                    <el-radio label="all">全部</el-radio>
                    <el-radio label="yes">有实验支持</el-radio>
                    <el-radio label="no">无实验支持</el-radio>
                  </el-radio-group>
                </div>

                <div class="filter-section">
                  <h4>相关性评分</h4>
                  <el-slider
                      v-model="filters.scoreRange"
                      range
                      :min="0"
                      :max="100"
                      :step="1"
                  ></el-slider>
                  <div style="text-align: center; margin-top: 10px;">
                    {{ filters.scoreRange[0] }} - {{ filters.scoreRange[1] }}
                  </div>
                </div>

                <el-button
                    type="primary"
                    style="width: 100%; margin-top: 20px;"
                    @click="applyFilters"
                >
                  应用筛选
                </el-button>
              </el-card>
            </el-col>

            <el-col :span="18">
              <el-card class="visualization-panel">
                <template #header>
                  <span>数据可视化</span>
                  <el-radio-group v-model="chartType" size="small" style="float: right;">
                    <el-radio-button label="bar">柱状图</el-radio-button>
                    <el-radio-button label="scatter">散点图</el-radio-button>
                    <el-radio-button label="heatmap">热图</el-radio-button>
                    <el-radio-button label="network">网络图</el-radio-button>
                  </el-radio-group>
                </template>
                <div ref="chart" style="height: 500px;"></div>
              </el-card>

              <el-card style="margin-top: 20px;">
                <template #header>
                  <span>数据表格</span>
                  <el-button
                      type="primary"
                      size="small"
                      style="float: right;"
                      @click="exportData"
                  >
                    <i class="el-icon-download"></i>
                    导出数据
                  </el-button>
                </template>
                <el-table
                    :data="filteredData"
                    style="width: 100%"
                    height="400"
                    v-loading="loading"
                >
                  <el-table-column prop="microorganism" label="微生物" width="150" fixed></el-table-column>
                  <el-table-column prop="microorganism_id" label="微生物ID" width="120"></el-table-column>
                  <el-table-column prop="relative_abundance_change" label="丰度变化" width="100">
                    <template #default="scope">
                      <el-tag :type="scope.row.relative_abundance_change === 'increased' ? 'danger' : 'success'">
                        {{ scope.row.relative_abundance_change === 'increased' ? '增加' : '减少' }}
                      </el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column prop="relevance_score" label="相关性评分" width="120" sortable></el-table-column>
                  <el-table-column prop="significance_level" label="显著性" width="100">
                    <template #default="scope">
                      <el-tag :type="getSignificanceType(scope.row.significance_level)">
                        {{ getSignificanceText(scope.row.significance_level) }}
                      </el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column prop="experimental_evidence" label="实验依据" width="100">
                    <template #default="scope">
                      <i :class="scope.row.experimental_evidence === 'yes' ? 'el-icon-success' : 'el-icon-warning'"
                         :style="{ color: scope.row.experimental_evidence === 'yes' ? '#67C23A' : '#E6A23C' }"></i>
                      {{ scope.row.experimental_evidence === 'yes' ? '有支持' : '无支持' }}
                    </template>
                  </el-table-column>
                  <el-table-column prop="main_pathway" label="代谢通路" show-overflow-tooltip></el-table-column>
                  <el-table-column prop="main_metabolite" label="代谢产物" show-overflow-tooltip></el-table-column>
                </el-table>
              </el-card>
            </el-col>
          </el-row>
        </div>
      </div>
    </div>
    <Footer />
  </div>
</template>

<script>
import Header from '@/components/Header.vue'
import Footer from '@/components/Footer.vue'
import * as echarts from 'echarts'
import { microorganismsApi } from '@/api/microorganisms'

export default {
  name: 'DataExplorer',
  components: {
    Header,
    Footer
  },
  data() {
    return {
      loading: false,
      microorganisms: [],
      filters: {
        abundanceChange: ['increased', 'decreased'],
        significance: ['significant', 'unclear', 'unknown'],
        evidence: 'all',
        scoreRange: [0, 100]
      },
      chartType: 'bar',
      chart: null
    }
  },
  computed: {
    filteredData() {
      return this.microorganisms.filter(item => {
        // 丰度变化筛选
        if (!this.filters.abundanceChange.includes(item.relative_abundance_change)) {
          return false
        }
        // 显著性筛选
        if (!this.filters.significance.includes(item.significance_level)) {
          return false
        }
        // 实验依据筛选
        if (this.filters.evidence !== 'all' && item.experimental_evidence !== this.filters.evidence) {
          return false
        }
        // 评分范围筛选
        if (item.relevance_score < this.filters.scoreRange[0] || item.relevance_score > this.filters.scoreRange[1]) {
          return false
        }
        return true
      })
    }
  },
  async mounted() {
    await this.loadData()
    this.initChart()
  },
  methods: {
    async loadData() {
      this.loading = true
      try {
        const response = await microorganismsApi.getAllList()
        if (response.success) {
          this.microorganisms = response.data
          this.updateChart()
        }
      } catch (error) {
        console.error('加载数据失败:', error)
        this.$message.error('加载数据失败')
      } finally {
        this.loading = false
      }
    },

    initChart() {
      this.chart = echarts.init(this.$refs.chart)
      this.updateChart()
    },

    updateChart() {
      if (!this.chart) return

      const data = this.filteredData

      if (this.chartType === 'bar') {
        const option = {
          title: {
            text: '微生物相关性评分分布',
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
            data: data.map(item => item.microorganism),
            axisLabel: {
              rotate: 45
            }
          },
          dataZoom: [
            { type: 'inside', start: 0, end: Math.min(100, (20 / Math.max(data.length, 1)) * 100) },
            { type: 'slider', start: 0, end: Math.min(100, (20 / Math.max(data.length, 1)) * 100) }
          ],
          yAxis: {
            type: 'value',
            name: '相关性评分'
          },
          series: [{
            data: data.map(item => ({
              value: item.relevance_score,
              itemStyle: {
                color: item.relative_abundance_change === 'increased' ? '#f56c6c' : '#67c23a'
              }
            })),
            type: 'bar',
            emphasis: {
              focus: 'series'
            }
          }]
        }
        this.chart.setOption(option)
      }
      // 其他图表类型的实现...
    },

    applyFilters() {
      this.updateChart()
      this.$message.success('筛选条件已应用')
    },

    exportData() {
      this.$message.info('数据导出功能开发中...')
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
    }
  },
  watch: {
    chartType() {
      this.updateChart()
    },
    filteredData() {
      this.updateChart()
    }
  },
  beforeUnmount() {
    if (this.chart) {
      this.chart.dispose()
    }
  }
}
</script>

<style scoped>
.data-explorer-page {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.main-content {
  flex: 1;
  margin-top: 80px;
}

.page-header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 3rem 0;
  color: white;
  text-align: center;
}

.page-title {
  font-size: 2.5rem;
  font-weight: 700;
  margin-bottom: 1rem;
}

.page-subtitle {
  font-size: 1.2rem;
  opacity: 0.9;
}

.explorer-content {
  padding: 3rem 0;
  background: #f8f9fa;
}

.container {
  max-width: 1400px;
  margin: 0 auto;
  padding: 0 2rem;
}

.filter-section {
  margin-bottom: 20px;
}

.filter-section h4 {
  color: #2c3e50;
  margin-bottom: 10px;
  font-weight: 600;
}

.visualization-panel {
  margin-bottom: 20px;
}
</style>
