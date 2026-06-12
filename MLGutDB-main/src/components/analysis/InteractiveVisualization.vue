<template>
  <div class="interactive-viz">
    <div class="viz-header">
      <h2>交互式数据可视化</h2>
      <p>动态探索阿尔茨海默病相关微生物数据</p>
    </div>

    <div class="viz-controls">
      <el-row :gutter="20">
        <el-col :span="6">
          <div class="control-item">
            <label>可视化类型</label>
            <el-select v-model="vizType" @change="updateVisualization">
              <el-option label="热图分析" value="heatmap"></el-option>
              <el-option label="网络关系图" value="network"></el-option>
              <el-option label="散点分布图" value="scatter"></el-option>
              <el-option label="柱状对比图" value="bar"></el-option>
              <el-option label="饼图分布" value="pie"></el-option>
            </el-select>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="control-item">
            <label>数据维度</label>
            <el-select v-model="dataDimension" @change="updateVisualization">
              <el-option label="相关性评分" value="score"></el-option>
              <el-option label="丰度变化" value="abundance"></el-option>
              <el-option label="显著性" value="significance"></el-option>
            </el-select>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="control-item">
            <label>表格显示数量</label>
            <el-slider v-model="displayCount" :min="5" :max="50" @change="updateVisualization"></el-slider>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="control-item">
            <label>颜色主题</label>
            <el-select v-model="colorTheme" @change="updateVisualization">
              <el-option label="默认" value="default"></el-option>
              <el-option label="科学" value="scientific"></el-option>
              <el-option label="明亮" value="bright"></el-option>
            </el-select>
          </div>
        </el-col>
      </el-row>
    </div>

    <div class="viz-container">
      <div class="main-chart">
        <div ref="chart" style="height: 500px; width: 100%;"></div>
      </div>

      <div class="side-panel">
        <div class="data-summary">
          <h4>数据摘要</h4>
          <div class="summary-item">
            <span class="label">当前分析</span>
            <span class="value">{{ currentData.length }} 个微生物</span>
          </div>
          <div class="summary-item">
            <span class="label">表格显示</span>
            <span class="value">{{ visibleTableData.length }} 条</span>
          </div>
          <div class="summary-item">
            <span class="label">丰度增加</span>
            <span class="value" style="color: #f56c6c">{{ increasedCount }}</span>
          </div>
          <div class="summary-item">
            <span class="label">丰度减少</span>
            <span class="value" style="color: #67c23a">{{ decreasedCount }}</span>
          </div>
          <div class="summary-item">
            <span class="label">平均评分</span>
            <span class="value">{{ averageScore.toFixed(1) }}</span>
          </div>
        </div>

        <div class="interaction-panel">
          <h4>交互控制</h4>
          <el-button-group>
            <el-button :type="interactionMode === 'zoom' ? 'primary' : ''" @click="setInteractionMode('zoom')">
              <i class="el-icon-zoom-in"></i> 缩放
            </el-button>
            <el-button :type="interactionMode === 'select' ? 'primary' : ''" @click="setInteractionMode('select')">
              <i class="el-icon-position"></i> 选择
            </el-button>
            <el-button :type="interactionMode === 'drag' ? 'primary' : ''" @click="setInteractionMode('drag')">
              <i class="el-icon-rank"></i> 拖拽
            </el-button>
          </el-button-group>

          <div class="export-controls">
            <el-button size="small" @click="exportChart">
              <i class="el-icon-download"></i> 导出图片
            </el-button>
            <el-button size="small" @click="saveConfiguration">
              <i class="el-icon-folder-checked"></i> 保存配置
            </el-button>
          </div>
        </div>
      </div>
    </div>

    <div class="data-details">
      <h4>详细数据</h4>
      <el-table
          :data="visibleTableData"
          height="250"
          @row-click="onRowClick"
          v-loading="loading"
      >
        <el-table-column prop="microorganism" label="微生物" width="180">
          <template #default="scope">
            <div class="microbe-name" :class="{ selected: selectedMicrobe === scope.row.id }">
              {{ scope.row.microorganism }}
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="relative_abundance_change" label="丰度变化" width="100">
          <template #default="scope">
            <el-tag :type="getDirectionTagType(scope.row.relative_abundance_change)" size="small">
              {{ formatAbundanceChange(scope.row.relative_abundance_change) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="relevance_score" label="相关性评分" width="100" sortable>
          <template #default="scope">
            <el-rate
                v-model="scope.row.relevance_score"
                :max="100"
                disabled
                show-score
                text-color="#ff9900"
                score-template="{value}"
            />
          </template>
        </el-table-column>
        <el-table-column prop="main_pathway" label="代谢通路" show-overflow-tooltip></el-table-column>
      </el-table>
    </div>

    <!-- 详细信息弹窗 -->
    <el-dialog
        :title="selectedMicrobeDetail ? selectedMicrobeDetail.microorganism + ' - 详细信息' : ''"
        :visible.sync="detailDialogVisible"
        width="600px"
    >
      <MicrobeDetailPanel :data="selectedMicrobeDetail" v-if="selectedMicrobeDetail" />
    </el-dialog>
  </div>
</template>

<script>
import * as echarts from 'echarts'
import { microorganismsApi } from '@/api/microorganisms'
import MicrobeDetailPanel from '@/components/analysis/MicrobeDetailPanel.vue'  // 正确路径
import request from '@/utils/request'


export default {
  name: 'InteractiveVisualization',
  components: {
    MicrobeDetailPanel
  },
  data() {
    return {
      microorganisms: [],
      currentData: [],
      networkData: {
        nodes: [],
        edges: []
      },
      loading: false,
      vizType: 'heatmap',
      dataDimension: 'score',
      displayCount: 20,
      colorTheme: 'default',
      interactionMode: 'zoom',
      selectedMicrobe: null,
      selectedMicrobeDetail: null,
      detailDialogVisible: false,
      chart: null
    }
  },
  computed: {
    visibleTableData() {
      return this.currentData.slice(0, this.displayCount)
    },
    increasedCount() {
      return this.currentData.filter(item => this.isIncrease(item.relative_abundance_change)).length
    },
    decreasedCount() {
      return this.currentData.filter(item => this.isDecrease(item.relative_abundance_change)).length
    },
    averageScore() {
      if (this.currentData.length === 0) return 0
      return this.currentData.reduce((sum, item) => sum + Number(item.relevance_score || 0), 0) / this.currentData.length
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
          this.updateCurrentData()
          await this.loadNetworkData()
        }
      } catch (error) {
        console.error('加载数据失败:', error)
        this.$message.error('加载数据失败')
      } finally {
        this.loading = false
      }
    },

    updateCurrentData() {
      this.currentData = [...this.microorganisms]
          .sort((a, b) => Number(b.relevance_score || 0) - Number(a.relevance_score || 0))
    },

    async loadNetworkData() {
      try {
        const response = await request({
          url: '/api/analysis/network',
          method: 'get',
          params: {
            scope: 'full'
          }
        })

        if (response.success) {
          this.networkData = {
            nodes: Array.isArray(response.data?.nodes) ? response.data.nodes : [],
            edges: Array.isArray(response.data?.edges) ? response.data.edges : []
          }
        }
      } catch (error) {
        console.error('加载网络数据失败:', error)
        this.networkData = { nodes: [], edges: [] }
      }
    },

    initChart() {
      this.chart = echarts.init(this.$refs.chart)
      this.updateVisualization()

      // 添加图表事件监听
      this.chart.on('click', (params) => {
        if (params.data && params.data.microbeId) {
          this.showMicrobeDetail(params.data.microbeId)
        }
      })
    },

    updateVisualization() {
      this.updateCurrentData()

      if (!this.chart) return

      let option
      switch (this.vizType) {
        case 'heatmap':
          option = this.generateHeatmap()
          break
        case 'network':
          option = this.generateNetwork()
          break
        case 'scatter':
          option = this.generateScatter()
          break
        case 'bar':
          option = this.generateBarChart()
          break
        case 'pie':
          option = this.generatePieChart()
          break
        default:
          option = this.generateHeatmap()
      }

      this.chart.setOption(option, true)
    },

    generateHeatmap() {
      const microorganisms = this.currentData.map(item => item.microorganism)
      const scores = this.currentData.map(item => item.relevance_score)

      return {
        title: {
          text: '微生物相关性评分热图',
          left: 'center'
        },
        tooltip: {
          position: 'top',
          formatter: (params) => {
            const microbe = this.currentData[params.dataIndex]
            return `
              <strong>${microbe.microorganism}</strong><br/>
              相关性评分: ${microbe.relevance_score}<br/>
              丰度变化: ${microbe.relative_abundance_change === 'increased' ? '增加' : '减少'}<br/>
              代谢通路: ${microbe.main_pathway || '未知'}
            `
          }
        },
        grid: {
          height: '70%',
          top: '10%'
        },
        xAxis: {
          type: 'category',
          data: microorganisms,
          splitArea: {
            show: true
          },
          axisLabel: {
            rotate: 45,
            interval: Math.max(0, Math.floor(microorganisms.length / 40))
          }
        },
        yAxis: {
          type: 'category',
          data: ['相关性评分'],
          splitArea: {
            show: true
          }
        },
        visualMap: {
          min: 0,
          max: 100,
          calculable: true,
          orient: 'vertical',
          left: 'right',
          top: 'center',
          inRange: {
            color: this.getColorRange()
          }
        },
        series: [{
          name: '相关性评分',
          type: 'heatmap',
          data: scores.map((score, index) => [index, 0, score]),
          label: {
            show: true
          },
          emphasis: {
            itemStyle: {
              shadowBlur: 10,
              shadowColor: 'rgba(0, 0, 0, 0.5)'
            }
          }
        }],
        dataZoom: microorganisms.length > 40 ? [
          {
            type: 'slider',
            xAxisIndex: 0,
            bottom: 20
          },
          {
            type: 'inside',
            xAxisIndex: 0
          }
        ] : []
      }
    },

    generateNetwork() {
      const nodes = this.networkData.nodes.map(item => ({
        name: item.name,
        value: item.score || item.value || 0,
        symbolSize: Math.max(8, Math.min(36, Number(item.symbolSize || item.score || item.value || 0))),
        itemStyle: {
          color: this.getDirectionColor(item.relative_abundance_change)
        },
        microbeId: item.id
      }))

      const links = this.networkData.edges.map(edge => ({
        source: edge.source,
        target: edge.target,
        value: edge.value,
        lineStyle: edge.lineStyle || {}
      }))

      return {
        title: {
          text: '微生物关联网络',
          left: 'center'
        },
        tooltip: {},
        animationDuration: 1500,
        animationEasingUpdate: 'quinticInOut',
        series: [{
          type: 'graph',
          layout: 'force',
          data: nodes,
          links: links,
          roam: true,
          focusNodeAdjacency: true,
          itemStyle: {
            borderColor: '#fff',
            borderWidth: 1,
            shadowBlur: 10,
            shadowColor: 'rgba(0, 0, 0, 0.3)'
          },
          lineStyle: {
            color: 'source',
            curveness: 0.2,
            opacity: 0.65
          },
          emphasis: {
            lineStyle: {
              width: 10
            }
          }
        }]
      }
    },

    generateScatter() {
      const data = this.currentData.map(item => ({
        name: item.microorganism,
        value: [
          this.getEvidenceIndex(item),
          Number(item.relevance_score || 0),
          Number(item.relevance_score || 0)
        ],
        itemStyle: {
          color: this.getDirectionColor(item.relative_abundance_change)
        },
        microbeId: item.id
      }))

      return {
        title: {
          text: '微生物分布散点图',
          left: 'center'
        },
        tooltip: {
          formatter: (params) => {
            const microbe = this.currentData.find(item => item.id === params.data.microbeId)
            return `
              <strong>${microbe.microorganism}</strong><br/>
              相关性评分: ${microbe.relevance_score}<br/>
              证据支持指数: ${this.getEvidenceIndex(microbe).toFixed(1)}<br/>
              丰度变化: ${this.formatAbundanceChange(microbe.relative_abundance_change)}
            `
          }
        },
        xAxis: {
          type: 'value',
          name: '证据支持指数'
        },
        yAxis: {
          type: 'value',
          name: '相关性评分'
        },
        series: [{
          type: 'scatter',
          data: data,
          symbolSize: (data) => {
            return Math.sqrt(data[2]) * 2
          },
          emphasis: {
            focus: 'series',
            label: {
              show: true,
              formatter: (params) => params.data.name,
              position: 'top'
            }
          }
        }]
      }
    },

    generateBarChart() {
      const microorganisms = this.currentData.map(item => item.microorganism)
      const scores = this.currentData.map(item => item.relevance_score)

      return {
        title: {
          text: '微生物相关性评分对比',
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
          data: microorganisms,
          axisLabel: {
            rotate: 45,
            interval: Math.max(0, Math.floor(microorganisms.length / 40))
          }
        },
        yAxis: {
          type: 'value',
          name: '相关性评分'
        },
        series: [{
          data: scores.map((score, index) => ({
            value: score,
            itemStyle: {
              color: this.getDirectionColor(this.currentData[index].relative_abundance_change)
            }
          })),
          type: 'bar',
          showBackground: true,
          backgroundStyle: {
            color: 'rgba(180, 180, 180, 0.2)'
          }
        }],
        dataZoom: microorganisms.length > 40 ? [
          {
            type: 'slider',
            xAxisIndex: 0,
            bottom: 15
          },
          {
            type: 'inside',
            xAxisIndex: 0
          }
        ] : []
      }
    },

    generatePieChart() {
      const increased = this.currentData.filter(item => this.isIncrease(item.relative_abundance_change)).length
      const decreased = this.currentData.filter(item => this.isDecrease(item.relative_abundance_change)).length
      const other = this.currentData.length - increased - decreased

      return {
        title: {
          text: '微生物丰度变化分布',
          left: 'center'
        },
        tooltip: {
          trigger: 'item',
          formatter: '{a} <br/>{b}: {c} ({d}%)'
        },
        legend: {
          orient: 'vertical',
          left: 'left'
        },
        series: [{
          name: '丰度变化',
          type: 'pie',
          radius: '50%',
          data: [
            { value: increased, name: '丰度增加', itemStyle: { color: '#f56c6c' } },
            { value: decreased, name: '丰度减少', itemStyle: { color: '#67c23a' } },
            { value: other, name: '其他/未明', itemStyle: { color: '#909399' } }
          ],
          emphasis: {
            itemStyle: {
              shadowBlur: 10,
              shadowOffsetX: 0,
              shadowColor: 'rgba(0, 0, 0, 0.5)'
            }
          }
        }]
      }
    },

    getColorRange() {
      switch (this.colorTheme) {
        case 'scientific':
          return ['#4575b4', '#91bfdb', '#e0f3f8', '#fee090', '#fc8d59']
        case 'bright':
          return ['#ff6b6b', '#ffd93d', '#6bcf7f', '#4d96ff', '#9d4edd']
        default:
          return ['#46bee9', '#f56c6c']
      }
    },

    getDirectionColor(change) {
      if (this.isIncrease(change)) return '#f56c6c'
      if (this.isDecrease(change)) return '#67c23a'
      return '#909399'
    },

    getDirectionTagType(change) {
      if (this.isIncrease(change)) return 'danger'
      if (this.isDecrease(change)) return 'success'
      return 'info'
    },

    formatAbundanceChange(change) {
      if (this.isIncrease(change)) return '增加'
      if (this.isDecrease(change)) return '减少'
      const normalized = String(change || '').trim()
      return normalized || '未明'
    },

    isIncrease(change) {
      return ['increase', 'increased'].includes(String(change || '').toLowerCase())
    },

    isDecrease(change) {
      return ['decrease', 'decreased'].includes(String(change || '').toLowerCase())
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

      return Math.min(
        100,
        (significanceWeight[item.significance_level] || 15) +
        (evidenceWeight[item.experimental_evidence] || 0) +
        (this.isIncrease(item.relative_abundance_change) || this.isDecrease(item.relative_abundance_change) ? 10 : 5) +
        (item.main_pathway ? 3 : 0) +
        (item.main_metabolite ? 2 : 0) +
        Math.min(10, Number(item.relevance_score || 0) / 10)
      )
    },

    setInteractionMode(mode) {
      this.interactionMode = mode
      // 这里可以添加具体的交互模式设置
      this.$message.info(`切换到${mode}模式`)
    },

    onRowClick(row) {
      this.selectedMicrobe = row.id
      this.showMicrobeDetail(row.id)
    },

    showMicrobeDetail(microbeId) {
      this.selectedMicrobeDetail = this.microorganisms.find(item => item.id === microbeId)
      this.detailDialogVisible = true
    },

    exportChart() {
      if (this.chart) {
        const chartDataURL = this.chart.getDataURL({
          type: 'png',
          pixelRatio: 2,
          backgroundColor: '#fff'
        })
        const link = document.createElement('a')
        link.href = chartDataURL
        link.download = `microbiome_visualization_${new Date().getTime()}.png`
        link.click()
        this.$message.success('图表导出成功！')
      }
    },

    saveConfiguration() {
      const config = {
        vizType: this.vizType,
        dataDimension: this.dataDimension,
        displayCount: this.displayCount,
        colorTheme: this.colorTheme,
        timestamp: new Date().toISOString()
      }
      localStorage.setItem('viz_config', JSON.stringify(config))
      this.$message.success('配置保存成功！')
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
.interactive-viz {
  padding: 20px;
  background: #f5f7fa;
  min-height: 100vh;
}

.viz-header {
  text-align: center;
  margin-bottom: 30px;
}

.viz-header h2 {
  color: #2c3e50;
  margin-bottom: 10px;
}

.viz-header p {
  color: #6c757d;
  font-size: 1.1rem;
}

.viz-controls {
  background: white;
  padding: 20px;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
  margin-bottom: 20px;
}

.control-item label {
  display: block;
  margin-bottom: 8px;
  color: #6c757d;
  font-weight: 500;
  font-size: 0.9rem;
}

.viz-container {
  display: grid;
  grid-template-columns: 1fr 300px;
  gap: 20px;
  margin-bottom: 20px;
}

.main-chart {
  background: white;
  padding: 20px;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.side-panel {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.data-summary, .interaction-panel {
  background: white;
  padding: 20px;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.data-summary h4, .interaction-panel h4 {
  color: #2c3e50;
  margin-bottom: 15px;
  border-bottom: 1px solid #eaeaea;
  padding-bottom: 10px;
}

.summary-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px solid #f5f5f5;
}

.summary-item:last-child {
  border-bottom: none;
}

.summary-item .label {
  color: #6c757d;
}

.summary-item .value {
  color: #2c3e50;
  font-weight: 600;
}

.interaction-panel .el-button-group {
  margin-bottom: 15px;
}

.export-controls {
  display: flex;
  gap: 10px;
}

.data-details {
  background: white;
  padding: 20px;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.data-details h4 {
  color: #2c3e50;
  margin-bottom: 15px;
}

.microbe-name {
  padding: 4px 8px;
  border-radius: 4px;
  transition: all 0.3s ease;
}

.microbe-name.selected {
  background: #667eea;
  color: white;
}

.microbe-name:hover {
  background: #f0f2f5;
  cursor: pointer;
}

.microbe-name.selected:hover {
  background: #5a6fd8;
}
</style>
