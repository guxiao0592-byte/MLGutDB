<template>
  <div class="simple-network-analysis">
    <!-- 分析选项 -->
    <el-card class="analysis-options">
      <el-form :inline="true" :model="options">
        <el-form-item label="分析维度">
          <el-select v-model="options.dimension" @change="generateNetwork">
            <el-option label="机制主题相似性" value="pathway"></el-option>
            <el-option label="丰度变化一致性" value="abundance"></el-option>
            <el-option label="证据强度相似性" value="significance"></el-option>
            <el-option label="综合关联" value="comprehensive"></el-option>
          </el-select>
        </el-form-item>

        <el-form-item label="分析范围">
          <el-select v-model="options.scope" @change="generateNetwork">
            <el-option label="全库" value="full"></el-option>
            <el-option label="严格核心集" value="strict"></el-option>
            <el-option label="扩展核心集" value="expanded"></el-option>
          </el-select>
        </el-form-item>

        <el-form-item label="连接阈值">
          <el-slider
              v-model="options.threshold"
              :min="0"
              :max="1"
              :step="0.1"
              style="width: 200px;"
              show-input
              @change="generateNetwork"
            ></el-slider>
        </el-form-item>

        <el-form-item label="图中节点">
          <el-input-number
              v-model="options.chartNodeLimit"
              :min="40"
              :max="220"
              :step="20"
              @change="updateChartData"
          />
        </el-form-item>

        <el-form-item>
          <el-button
              type="primary"
              @click="generateNetwork"
              :loading="loading"
              icon="el-icon-refresh"
          >
            重新分析
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-alert
        :title="`网络构建方法：${methodology}`"
        type="info"
        :closable="false"
        show-icon
        class="analysis-method-alert"
    />

    <el-alert
        v-if="visualizationNote"
        :title="visualizationNote"
        type="warning"
        :closable="false"
        show-icon
        class="analysis-method-alert"
        style="margin-top: 12px;"
    />

    <!-- 主要图表区域 -->
    <div class="chart-area">
      <el-row :gutter="20">
        <!-- 网络图 -->
        <el-col :span="14">
          <el-card class="chart-card">
            <template #header>
              <span>微生物关联网络</span>
              <el-button-group size="small" style="float: right;">
                <el-button @click="zoomIn">
                  <i class="el-icon-zoom-in"></i>
                </el-button>
                <el-button @click="zoomOut">
                  <i class="el-icon-zoom-out"></i>
                </el-button>
                <el-button @click="resetView">
                  <i class="el-icon-refresh"></i>
                </el-button>
              </el-button-group>
            </template>
            <div ref="networkChart" style="height: 500px;"></div>
            <div class="chart-description" style="margin-top: 12px; color: #6c757d; font-size: 13px;">
              图中仅展示用于交互的证据优先子网络；统计、强连接和模块结果仍基于所选范围内的全部微生物计算。
            </div>
          </el-card>
        </el-col>

        <!-- 统计分析 -->
        <el-col :span="10">
          <el-card class="stats-card">
            <template #header>
              <span>网络统计</span>
            </template>
            <div class="stats-grid">
              <div class="stat-item" v-for="stat in networkStats" :key="stat.name">
                <div class="stat-icon" :style="{ background: stat.color }">
                  <i :class="stat.icon"></i>
                </div>
                <div class="stat-content">
                  <div class="stat-value">{{ stat.value }}</div>
                  <div class="stat-label">{{ stat.label }}</div>
                </div>
              </div>
            </div>
          </el-card>

          <!-- 关键节点 -->
          <el-card class="key-nodes-card" style="margin-top: 20px;">
            <template #header>
              <span>关键微生物节点</span>
            </template>
            <el-table :data="topNodes" size="small" height="200">
              <el-table-column prop="name" label="微生物" width="120">
                <template #default="scope">
                  <span class="node-name">{{ scope.row.name }}</span>
                </template>
              </el-table-column>
              <el-table-column prop="connections" label="连接数" width="80" sortable>
                <template #default="scope">
                  <el-tag size="small" :type="getConnectionTagType(scope.row.connections)">
                    {{ scope.row.connections }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="score" label="关联强度" width="100" sortable>
                <template #default="scope">
                  <el-progress
                      :percentage="scope.row.score"
                      :stroke-width="8"
                      :color="getScoreColor(scope.row.score)"
                  ></el-progress>
                </template>
              </el-table-column>
            </el-table>
          </el-card>
        </el-col>
      </el-row>
    </div>

    <!-- 详细分析 -->
    <el-card class="detailed-analysis" style="margin-top: 20px;">
      <template #header>
        <span>详细关联分析</span>
        <el-radio-group v-model="detailView" size="small" style="float: right;">
          <el-radio-button label="connections">强连接</el-radio-button>
          <el-radio-button label="modules">功能模块</el-radio-button>
        </el-radio-group>
      </template>

      <!-- 强连接视图 -->
      <div v-if="detailView === 'connections'" class="connections-view">
        <el-table :data="strongConnections" style="width: 100%">
          <el-table-column label="微生物对" width="200">
            <template #default="scope">
              <div class="microbe-pair">
                <span class="microbe source">{{ scope.row.source }}</span>
                <i class="el-icon-right connection-icon"></i>
                <span class="microbe target">{{ scope.row.target }}</span>
              </div>
            </template>
          </el-table-column>
          <el-table-column prop="strength" label="关联强度" width="120" sortable>
            <template #default="scope">
              <el-rate
                  v-model="scope.row.strength"
                  disabled
                  show-score
                  text-color="#ff9900"
                  score-template="{value}"
                  :max="5"
              />
            </template>
          </el-table-column>
          <el-table-column prop="basis" label="关联依据" width="150">
            <template #default="scope">
              <el-tag :type="getBasisTagType(scope.row.basis)" size="small">
                {{ scope.row.basis }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="description" label="生物学意义">
            <template #default="scope">
              <span class="description">{{ scope.row.description }}</span>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <!-- 功能模块视图 -->
      <div v-else class="modules-view">
        <div v-for="(module, index) in functionalModules" :key="index" class="module-item">
          <h4 class="module-title">
            <i class="el-icon-collection"></i>
            模块 {{ index + 1 }}: {{ module.name }}
            <span class="module-size">({{ module.nodes.length }} 个节点)</span>
          </h4>
          <div class="module-nodes">
            <el-tag
                v-for="node in module.nodes"
                :key="node"
                :type="getNodeTagType(node)"
                size="small"
                style="margin: 3px; cursor: pointer;"
                @click="focusNode(node)"
            >
              {{ node }}
            </el-tag>
          </div>
          <div class="module-stats">
            <el-descriptions :column="3" size="small" border>
              <el-descriptions-item label="平均连接度">{{ module.avgConnections }}</el-descriptions-item>
              <el-descriptions-item label="平均评分">{{ module.avgScore }}</el-descriptions-item>
              <el-descriptions-item label="主要变化">
                <el-tag size="small" :type="getMainChangeTagType(module.mainChange)">
                  {{ getMainChangeText(module.mainChange) }}
                </el-tag>
              </el-descriptions-item>
            </el-descriptions>
          </div>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script>
import * as echarts from 'echarts'
import { analysisApi } from '@/api/analysis'

export default {
  name: 'SimpleNetworkAnalysis',
  data() {
    return {
      loading: false,
      options: {
        dimension: 'pathway',
        threshold: 0.5,
        scope: 'full',
        chartNodeLimit: 120
      },
      detailView: 'connections',
      methodology: '',
      visualizationNote: '',
      allNetworkData: {
        nodes: [],
        edges: []
      },
      networkData: {
        nodes: [],
        edges: []
      },
      networkStats: [],
      strongConnections: [],
      functionalModules: [],
      topNodes: [],
      networkChart: null,
      chartZoom: 1
    }
  },
  mounted() {
    this.initChart()
    this.loadNetworkAnalysis()
  },
  methods: {
    initChart() {
      this.$nextTick(() => {
        if (this.$refs.networkChart) {
          this.networkChart = echarts.init(this.$refs.networkChart)
        }
        window.addEventListener('resize', this.handleResize)
      })
    },

    handleResize() {
      if (this.networkChart) {
        this.networkChart.resize()
      }
    },

    async loadNetworkAnalysis() {
      try {
        this.loading = true
        const response = await analysisApi.getNetwork({
          type: this.options.dimension,
          threshold: this.options.threshold,
          scope: this.options.scope
        })

        if (!response.success) {
          throw new Error(response.error || '网络分析加载失败')
        }

        this.methodology = response.data.methodology || ''
        this.allNetworkData = {
          nodes: Array.isArray(response.data.nodes) ? response.data.nodes : [],
          edges: Array.isArray(response.data.edges) ? response.data.edges : []
        }
        this.networkStats = response.data.networkStats || []
        this.strongConnections = response.data.strongConnections || []
        this.functionalModules = response.data.functionalModules || []
        this.topNodes = response.data.topNodes || []
        this.chartZoom = 1
        this.updateChartData()
      } catch (error) {
        console.error('网络分析加载失败:', error)
        this.$message.error(error.message || '网络分析加载失败')
      } finally {
        this.loading = false
      }
    },

    generateNetwork() {
      return this.loadNetworkAnalysis()
    },

    updateChartData() {
      const allNodes = Array.isArray(this.allNetworkData.nodes) ? this.allNetworkData.nodes : []
      const allEdges = Array.isArray(this.allNetworkData.edges) ? this.allNetworkData.edges : []

      if (allNodes.length === 0) {
        this.networkData = { nodes: [], edges: [] }
        this.visualizationNote = ''
        if (this.networkChart) {
          this.networkChart.clear()
        }
        return
      }

      const chartNodeLimit = Math.max(40, Math.min(220, Number(this.options.chartNodeLimit) || 120))
      const rankedNodes = [...allNodes].sort((left, right) => {
        if ((right.connections || 0) !== (left.connections || 0)) {
          return (right.connections || 0) - (left.connections || 0)
        }
        if ((right.weightedConnections || 0) !== (left.weightedConnections || 0)) {
          return (right.weightedConnections || 0) - (left.weightedConnections || 0)
        }
        if ((right.value || 0) !== (left.value || 0)) {
          return (right.value || 0) - (left.value || 0)
        }
        return String(left.name || '').localeCompare(String(right.name || ''))
      })

      const selectedNames = new Set(rankedNodes.slice(0, chartNodeLimit).map(node => node.name))
      const priorityEdges = [...allEdges]
        .sort((left, right) => (right.value || 0) - (left.value || 0))
        .slice(0, chartNodeLimit * 6)

      for (const edge of priorityEdges) {
        if (selectedNames.size >= chartNodeLimit) break
        selectedNames.add(edge.source)
        if (selectedNames.size >= chartNodeLimit) break
        selectedNames.add(edge.target)
      }

      const selectedNodes = rankedNodes.filter(node => selectedNames.has(node.name))
      const selectedNodeSet = new Set(selectedNodes.map(node => node.name))
      const maxChartEdges = Math.max(240, Math.min(1200, chartNodeLimit * 8))
      const selectedEdges = [...allEdges]
        .filter(edge => selectedNodeSet.has(edge.source) && selectedNodeSet.has(edge.target))
        .sort((left, right) => (right.value || 0) - (left.value || 0))
        .slice(0, maxChartEdges)
        .map(edge => ({
          ...edge,
          lineStyle: {
            width: Math.max(1.2, (edge.value || 0) * 4),
            color: this.getEdgeColor(edge.value || 0),
            opacity: 0.75
          }
        }))

      const connectedNames = new Set()
      selectedEdges.forEach(edge => {
        connectedNames.add(edge.source)
        connectedNames.add(edge.target)
      })

      const visibleNodes = selectedNodes
        .filter((node, index) => connectedNames.has(node.name) || index < Math.min(20, chartNodeLimit))
        .map((node, index) => ({
          ...node,
          category: this.getNodeCategory(node),
          symbolSize: this.getNodeSize(node),
          itemStyle: {
            color: this.getNodeColor(node)
          },
          label: {
            show: index < Math.min(20, chartNodeLimit),
            color: '#2c3e50',
            fontSize: 10,
            formatter: '{b}'
          }
        }))

      this.networkData = {
        nodes: visibleNodes,
        edges: selectedEdges
      }
      this.visualizationNote = `当前${this.getScopeName(this.options.scope)}共 ${allNodes.length} 个节点、${allEdges.length} 条连接；图中展示证据优先的 ${visibleNodes.length} 个节点和 ${selectedEdges.length} 条连接以保证交互稳定性。`
      this.renderNetworkChart()
    },

    getNodeSize(node) {
      const connectionScore = Math.min(18, (node.connections || 0) * 1.2)
      const evidenceScore = Math.min(14, (node.value || 0) / 8)
      return Math.max(16, 12 + connectionScore + evidenceScore)
    },

    getNodeColor(node) {
      const level = node.significance_level
      if (node.relative_abundance_change === 'increase' || node.relative_abundance_change === 'increased') {
        return level === 'high' ? '#d64545' : level === 'medium' ? '#e6843d' : '#f2b84b'
      }
      if (node.relative_abundance_change === 'decrease' || node.relative_abundance_change === 'decreased') {
        return level === 'high' ? '#2f9e44' : level === 'medium' ? '#4dab6a' : '#74c69d'
      }
      return '#909399'
    },

    getNodeCategory(node) {
      const level = node.significance_level
      if (node.relative_abundance_change === 'increase' || node.relative_abundance_change === 'increased') {
        if (level === 'high') return 0
        if (level === 'medium') return 1
        return 2
      }
      if (node.relative_abundance_change === 'decrease' || node.relative_abundance_change === 'decreased') {
        if (level === 'high') return 3
        if (level === 'medium') return 4
        return 5
      }
      return 6
    },

    getEdgeColor(similarity) {
      if (similarity > 0.7) return '#c0392b'
      if (similarity > 0.55) return '#d68910'
      if (similarity > 0.3) return '#27ae60'
      return '#909399'
    },

    renderNetworkChart() {
      if (!this.networkChart) return
      if (this.networkData.nodes.length === 0) {
        this.networkChart.clear()
        return
      }

      const categories = [
        { name: '高证据增加', itemStyle: { color: '#d64545' } },
        { name: '中证据增加', itemStyle: { color: '#e6843d' } },
        { name: '其他增加', itemStyle: { color: '#f2b84b' } },
        { name: '高证据减少', itemStyle: { color: '#2f9e44' } },
        { name: '中证据减少', itemStyle: { color: '#4dab6a' } },
        { name: '其他减少', itemStyle: { color: '#74c69d' } },
        { name: '未知变化', itemStyle: { color: '#909399' } }
      ]
      const usedCategories = categories.filter((_, index) =>
        this.networkData.nodes.some(node => node.category === index)
      )

      const option = {
        title: {
          text: `${this.getDimensionName(this.options.dimension)}网络分析`,
          left: 'center',
          textStyle: {
            fontSize: 16,
            fontWeight: 'bold',
            color: '#2c3e50'
          },
          subtext: `连接阈值: ${this.options.threshold.toFixed(1)} | 范围: ${this.getScopeName(this.options.scope)}`,
          subtextStyle: {
            color: '#666',
            fontSize: 12
          }
        },
        tooltip: {
          formatter: params => {
            if (params.dataType === 'node') {
              const node = this.networkData.nodes.find(item => item.name === params.data.name)
              if (!node) return params.data.name
              return `
                <div style="font-weight: bold; color: ${params.color}; margin-bottom: 5px; border-bottom: 1px solid #eee; padding-bottom: 5px;">
                  ${params.data.name}
                </div>
                <div style="margin: 3px 0;">连接数: <strong>${node.connections || 0}</strong></div>
                <div style="margin: 3px 0;">证据分数: <strong>${Number(node.value || 0).toFixed(1)}</strong></div>
                <div style="margin: 3px 0;">丰度变化: <strong>${this.getAbundanceChangeText(node.relative_abundance_change)}</strong></div>
                <div style="margin: 3px 0;">显著性: <strong>${this.getSignificanceText(node.significance_level)}</strong></div>
                ${node.main_pathway ? `<div style="margin: 3px 0;">机制主题: <strong>${node.main_pathway}</strong></div>` : ''}
              `
            }
            return `
              <div style="font-weight: bold; margin-bottom: 5px; border-bottom: 1px solid #eee; padding-bottom: 5px;">
                ${params.data.source} ↔ ${params.data.target}
              </div>
              <div style="margin: 3px 0;">关联强度: <strong>${Number(params.data.value || 0).toFixed(3)}</strong></div>
              <div style="margin: 3px 0;">关联依据: <strong>${params.data.basis || '综合关联'}</strong></div>
            `
          },
          backgroundColor: 'rgba(255, 255, 255, 0.95)',
          borderColor: '#ddd',
          borderWidth: 1,
          textStyle: {
            color: '#333'
          }
        },
        legend: {
          data: usedCategories.map(category => category.name),
          top: 50,
          orient: 'horizontal',
          textStyle: {
            fontSize: 11
          }
        },
        series: [{
          name: '微生物网络',
          type: 'graph',
          layout: 'force',
          data: this.networkData.nodes,
          links: this.networkData.edges,
          categories,
          roam: true,
          zoom: this.chartZoom,
          label: {
            show: false,
            position: 'right',
            formatter: '{b}',
            fontSize: 10,
            fontWeight: 'bold',
            color: '#2c3e50'
          },
          force: {
            repulsion: 220,
            gravity: 0.08,
            edgeLength: 70,
            layoutAnimation: true
          },
          lineStyle: {
            curveness: 0.12,
            opacity: 0.75
          },
          emphasis: {
            focus: 'adjacency',
            lineStyle: {
              width: 4
            },
            label: {
              show: true,
              fontSize: 12,
              color: '#111827'
            }
          },
          draggable: true,
          edgeSymbol: ['none', 'none']
        }],
        animationDuration: 1200,
        animationEasing: 'cubicOut'
      }

      this.networkChart.setOption(option, true)
    },

    getDimensionName(dimension) {
      const names = {
        pathway: '机制主题相似性',
        abundance: '丰度变化一致性',
        significance: '证据强度相似性',
        comprehensive: '综合关联'
      }
      return names[dimension] || dimension
    },

    getScopeName(scope) {
      const names = {
        full: '全库',
        strict: '严格核心集',
        expanded: '扩展核心集'
      }
      return names[scope] || scope
    },

    getSignificanceText(level) {
      const texts = {
        high: '高',
        medium: '中',
        low: '低',
        unknown: '未知'
      }
      return texts[level] || level
    },

    getAbundanceChangeText(change) {
      if (change === 'increase' || change === 'increased') return '增加'
      if (change === 'decrease' || change === 'decreased') return '减少'
      return '未知'
    },

    getConnectionTagType(connections) {
      if (connections > 7) return 'danger'
      if (connections > 4) return 'warning'
      return 'success'
    },

    getScoreColor(score) {
      if (score > 80) return '#f56c6c'
      if (score > 60) return '#e6a23c'
      if (score > 40) return '#67c23a'
      return '#909399'
    },

    getBasisTagType(basis) {
      if (basis.includes('机制')) return 'success'
      if (basis.includes('丰度')) return 'warning'
      if (basis.includes('证据')) return 'danger'
      return 'info'
    },

    getMainChangeTagType(change) {
      if (change === 'increased') return 'danger'
      if (change === 'decreased') return 'success'
      return 'warning'
    },

    getMainChangeText(change) {
      if (change === 'increased') return '丰度增加'
      if (change === 'decreased') return '丰度减少'
      return '混合变化'
    },

    getNodeTagType(nodeName) {
      const node = this.allNetworkData.nodes.find(item => item.name === nodeName)
      if (!node) return 'info'
      if (node.relative_abundance_change === 'increase' || node.relative_abundance_change === 'increased') return 'danger'
      if (node.relative_abundance_change === 'decrease' || node.relative_abundance_change === 'decreased') return 'success'
      return 'warning'
    },

    zoomIn() {
      this.chartZoom = Math.min(3, Number((this.chartZoom * 1.2).toFixed(2)))
      this.renderNetworkChart()
    },

    zoomOut() {
      this.chartZoom = Math.max(0.5, Number((this.chartZoom / 1.2).toFixed(2)))
      this.renderNetworkChart()
    },

    resetView() {
      this.chartZoom = 1
      this.renderNetworkChart()
    },

    focusNode(nodeName) {
      if (!this.networkChart) return
      this.networkChart.dispatchAction({
        type: 'downplay',
        seriesIndex: 0
      })
      this.networkChart.dispatchAction({
        type: 'highlight',
        name: nodeName
      })
    }
  },
  beforeDestroy() {
    if (this.networkChart) {
      this.networkChart.dispose()
    }
    window.removeEventListener('resize', this.handleResize)
  }
}
</script>

<style scoped>
.simple-network-analysis {
  padding: 20px;
}

.analysis-options {
  margin-bottom: 20px;
}

.chart-card, .stats-card, .key-nodes-card {
  margin-bottom: 20px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 15px;
}

.stat-item {
  display: flex;
  align-items: center;
  padding: 15px;
  background: #f8f9fa;
  border-radius: 8px;
  transition: all 0.3s ease;
}

.stat-item:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.stat-icon {
  width: 50px;
  height: 50px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 1.5rem;
  margin-right: 15px;
  flex-shrink: 0;
}

.stat-content {
  flex: 1;
}

.stat-value {
  font-size: 1.4rem;
  font-weight: 700;
  color: #2c3e50;
  line-height: 1.2;
}

.stat-label {
  font-size: 0.9rem;
  color: #6c757d;
  margin-top: 2px;
}

.node-name {
  font-weight: 500;
  color: #2c3e50;
}

.microbe-pair {
  display: flex;
  align-items: center;
  gap: 10px;
}

.connection-icon {
  color: #909399;
  font-size: 0.9rem;
}

.microbe {
  padding: 4px 8px;
  border-radius: 4px;
  font-weight: 500;
}

.microbe.source {
  background: #e8f4ff;
  color: #409eff;
}

.microbe.target {
  background: #f0f9eb;
  color: #67c23a;
}

.description {
  color: #6c757d;
  font-size: 0.9rem;
  line-height: 1.4;
}

.modules-view {
  padding: 10px;
}

.module-item {
  margin-bottom: 20px;
  padding: 15px;
  border: 1px solid #e9ecef;
  border-radius: 8px;
  background: #f8f9fa;
}

.module-title {
  margin: 0 0 10px 0;
  color: #2c3e50;
  display: flex;
  align-items: center;
  gap: 8px;
}

.module-size {
  font-size: 0.9rem;
  color: #6c757d;
  font-weight: normal;
  margin-left: 5px;
}

.module-nodes {
  margin-bottom: 10px;
}

.module-stats {
  background: white;
  padding: 10px;
  border-radius: 4px;
}

@media (max-width: 768px) {
  .stats-grid {
    grid-template-columns: 1fr;
  }

  .microbe-pair {
    flex-direction: column;
    align-items: flex-start;
    gap: 5px;
  }

  .connection-icon {
    transform: rotate(90deg);
  }
}
</style>
