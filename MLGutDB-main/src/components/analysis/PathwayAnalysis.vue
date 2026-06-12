<template>
  <div class="pathway-analysis">
    <div class="analysis-header">
      <h3>代谢通路分析</h3>
      <p>基于数据库真实数据的阿尔茨海默病相关代谢通路分析</p>
    </div>

    <!-- 真实数据分析控制面板 -->
    <div class="analysis-controls">
      <el-card shadow="never" class="control-panel">
        <el-row :gutter="20">
          <el-col :span="8">
            <div class="control-item">
              <label>筛选条件</label>
              <el-select
                  v-model="filters.significance"
                  placeholder="显著性"
                  clearable
                  style="width: 100%"
              >
                <el-option label="显著相关" value="significant"></el-option>
                <el-option label="所有通路" value="all"></el-option>
              </el-select>
            </div>
          </el-col>
          <el-col :span="8">
            <div class="control-item">
              <label>实验依据</label>
              <el-select
                  v-model="filters.evidence"
                  placeholder="实验依据"
                  clearable
                  style="width: 100%"
              >
                <el-option label="有实验支持" value="yes"></el-option>
                <el-option label="无实验支持" value="no"></el-option>
              </el-select>
            </div>
          </el-col>
          <el-col :span="8">
            <div class="control-item">
              <label>最小评分</label>
              <el-input-number
                  v-model="filters.minScore"
                  :min="0"
                  :max="100"
                  :step="5"
                  style="width: 100%"
              ></el-input-number>
            </div>
          </el-col>
        </el-row>

        <el-row :gutter="20" style="margin-top: 15px;">
          <el-col :span="12">
            <el-button type="primary" @click="analyzePathways" style="width: 100%">
              <i class="el-icon-search"></i>
              分析通路
            </el-button>
          </el-col>
          <el-col :span="12">
            <el-button @click="resetFilters" style="width: 100%">
              <i class="el-icon-refresh"></i>
              重置筛选
            </el-button>
          </el-col>
        </el-row>
      </el-card>
    </div>

    <!-- 真实数据分析结果 -->
    <div class="analysis-content">
      <el-row :gutter="20">
        <!-- 主要图表 -->
        <el-col :span="16">
          <el-card shadow="never" class="main-chart-card">
            <template #header>
              <div class="chart-header">
                <h4>代谢通路分布图</h4>
                <div class="chart-legend">
                  <span class="legend-item">
                    <span class="legend-color increased"></span> 丰度增加
                  </span>
                  <span class="legend-item">
                    <span class="legend-color decreased"></span> 丰度减少
                  </span>
                </div>
              </div>
            </template>
            <div ref="mainChart" style="height: 400px;"></div>
          </el-card>
        </el-col>

        <!-- 统计信息 -->
        <el-col :span="8">
          <el-card shadow="never" class="stats-card">
            <template #header>
              <h4>通路统计概览</h4>
            </template>
            <div class="stats-content">
              <div class="stat-item">
                <div class="stat-label">
                  <i class="el-icon-data-line"></i>
                  <span>总通路数</span>
                </div>
                <div class="stat-value">{{ realStats.totalPathways }}</div>
              </div>

              <div class="stat-item">
                <div class="stat-label">
                  <i class="el-icon-medal"></i>
                  <span>涉及微生物数</span>
                </div>
                <div class="stat-value">{{ realStats.totalMicroorganisms }}</div>
              </div>

              <div class="stat-item">
                <div class="stat-label">
                  <i class="el-icon-trend-charts"></i>
                  <span>平均丰度变化</span>
                </div>
                <div class="stat-value" :class="realStats.avgAbundanceChange < 0 ? 'decreased' : 'increased'">
                  {{ realStats.avgAbundanceChange > 0 ? '+' : '' }}{{ realStats.avgAbundanceChange.toFixed(1) }}%
                </div>
              </div>

              <div class="stat-item">
                <div class="stat-label">
                  <i class="el-icon-star-on"></i>
                  <span>平均相关性评分</span>
                </div>
                <div class="stat-value">{{ realStats.avgRelevanceScore.toFixed(1) }}</div>
              </div>
            </div>
          </el-card>

          <el-card shadow="never" class="top-pathways-card" style="margin-top: 20px;">
            <template #header>
              <h4>热门代谢通路</h4>
            </template>
            <div class="top-pathways-list">
              <div
                  v-for="pathway in topPathways"
                  :key="pathway.name"
                  class="pathway-item"
                  @click="selectPathway(pathway.name)"
                  :class="{ active: selectedPathway === pathway.name }"
              >
                <div class="pathway-info">
                  <div class="pathway-name">{{ pathway.name }}</div>
                  <div class="pathway-meta">
                    <span class="microbe-count">
                      <i class="el-icon-bacteria"></i>
                      {{ pathway.microorganisms.length }} 个微生物
                    </span>
                    <span class="score">
                      <i class="el-icon-star-on"></i>
                      {{ pathway.avgScore.toFixed(1) }}
                    </span>
                  </div>
                </div>
                <div class="pathway-change">
                  <el-tag
                      :type="pathway.abundanceChange > 0 ? 'danger' : 'success'"
                      size="small"
                  >
                    {{ pathway.abundanceChange > 0 ? '增加' : '减少' }}
                  </el-tag>
                </div>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <!-- 通路详情 -->
      <el-card shadow="never" class="pathway-details" v-if="selectedPathwayData">
        <template #header>
          <h4>通路详情: {{ selectedPathwayData.name }}</h4>
          <div class="detail-stats">
            <el-tag type="info">涉及 {{ selectedPathwayData.microorganisms.length }} 个微生物</el-tag>
            <el-tag :type="selectedPathwayData.abundanceChange > 0 ? 'danger' : 'success'">
              总体丰度{{ selectedPathwayData.abundanceChange > 0 ? '增加' : '减少' }}
            </el-tag>
          </div>
        </template>

        <el-table
            :data="selectedPathwayData.microorganisms"
            style="width: 100%"
            height="300"
            @row-click="viewMicroorganismDetail"
        >
          <el-table-column prop="microorganism" label="微生物" width="180">
            <template #default="scope">
              <div class="microbe-cell">
                <div class="microbe-name">{{ scope.row.microorganism }}</div>
                <div class="microbe-id">{{ scope.row.microorganism_id }}</div>
              </div>
            </template>
          </el-table-column>

          <el-table-column prop="relative_abundance_change" label="丰度变化" width="100" align="center">
            <template #default="scope">
              <el-tag
                  :type="scope.row.relative_abundance_change === 'increased' ? 'danger' : 'success'"
                  size="small"
              >
                {{ scope.row.relative_abundance_change === 'increased' ? '增加' : '减少' }}
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column prop="relevance_score" label="相关性评分" width="100" align="center" sortable>
            <template #default="scope">
              <div class="score-cell">
                <el-rate
                    v-model="scope.row.relevance_score"
                    disabled
                    :max="100"
                    show-score
                    text-color="#ff9900"
                    score-template="{value}"
                />
              </div>
            </template>
          </el-table-column>

          <el-table-column prop="main_metabolite" label="主要代谢产物" width="150">
            <template #default="scope">
              <span v-if="scope.row.main_metabolite">{{ scope.row.main_metabolite }}</span>
              <span v-else class="no-data">-</span>
            </template>
          </el-table-column>

          <el-table-column prop="significance_level" label="显著性" width="100" align="center">
            <template #default="scope">
              <el-tag
                  :type="getSignificanceType(scope.row.significance_level)"
                  size="small"
              >
                {{ getSignificanceText(scope.row.significance_level) }}
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column prop="experimental_evidence" label="实验依据" width="100" align="center">
            <template #default="scope">
              <i
                  :class="scope.row.experimental_evidence === 'yes' ? 'el-icon-success' : 'el-icon-warning'"
                  :style="{ color: scope.row.experimental_evidence === 'yes' ? '#67C23A' : '#E6A23C' }"
                  :title="scope.row.experimental_evidence === 'yes' ? '有实验支持' : '无实验支持'"
              ></i>
            </template>
          </el-table-column>
        </el-table>
      </el-card>
    </div>
  </div>
</template>

<script>
import * as echarts from 'echarts'
import { microorganismsApi } from '@/api/microorganisms'

export default {
  name: 'PathwayAnalysis',
  data() {
    return {
      filters: {
        significance: '',
        evidence: '',
        minScore: 0
      },
      realStats: {
        totalPathways: 0,
        totalMicroorganisms: 0,
        avgAbundanceChange: 0,
        avgRelevanceScore: 0
      },
      topPathways: [],
      selectedPathway: null,
      selectedPathwayData: null,
      microorganisms: [],
      pathwayMap: new Map(),
      mainChart: null
    }
  },
  async mounted() {
    await this.loadData()
    this.analyzePathways()
  },
  methods: {
    async loadData() {
      try {
        const response = await microorganismsApi.getAllList()
        if (response.success) {
          this.microorganisms = response.data
          console.log('加载数据成功:', this.microorganisms.length, '条记录')
        } else {
          console.error('API返回错误:', response.error)
          this.$message.error('加载数据失败')
        }
      } catch (error) {
        console.error('加载数据失败:', error)
        this.$message.error('网络错误，请检查连接')
      }
    },

    // 真实有效的通路分析
    analyzePathways() {
      this.processPathwayData()
      this.calculateStatistics()
      this.generateChart()
    },

    // 处理真实通路数据
    processPathwayData() {
      this.pathwayMap.clear()

      // 筛选数据
      let filteredMicrobes = this.microorganisms

      if (this.filters.significance === 'significant') {
        filteredMicrobes = filteredMicrobes.filter(item =>
            item.significance_level === 'significant'
        )
      }

      if (this.filters.evidence) {
        filteredMicrobes = filteredMicrobes.filter(item =>
            item.experimental_evidence === this.filters.evidence
        )
      }

      if (this.filters.minScore > 0) {
        filteredMicrobes = filteredMicrobes.filter(item =>
            item.relevance_score >= this.filters.minScore
        )
      }

      console.log('筛选后微生物数量:', filteredMicrobes.length)

      // 按通路分组
      filteredMicrobes.forEach(microbe => {
        if (microbe.main_pathway && microbe.main_pathway.trim()) {
          const pathwayName = microbe.main_pathway.trim()

          if (!this.pathwayMap.has(pathwayName)) {
            this.pathwayMap.set(pathwayName, {
              name: pathwayName,
              microorganisms: [],
              increasedCount: 0,
              decreasedCount: 0,
              totalScore: 0,
              totalAbundanceChange: 0 // 这里用数量代替，实际应该用数值
            })
          }

          const pathwayData = this.pathwayMap.get(pathwayName)
          pathwayData.microorganisms.push(microbe)

          // 统计丰度变化
          if (microbe.relative_abundance_change === 'increased') {
            pathwayData.increasedCount++
            pathwayData.totalAbundanceChange += 1
          } else if (microbe.relative_abundance_change === 'decreased') {
            pathwayData.decreasedCount++
            pathwayData.totalAbundanceChange -= 1
          }

          // 累计评分
          pathwayData.totalScore += microbe.relevance_score || 0
        }
      })

      // 转换并计算额外指标
      this.topPathways = Array.from(this.pathwayMap.values())
          .map(pathway => ({
            ...pathway,
            // 真实指标1：微生物数量
            microbeCount: pathway.microorganisms.length,
            // 真实指标2：平均评分
            avgScore: pathway.totalScore / pathway.microorganisms.length,
            // 真实指标3：丰度变化趋势（基于微生物数量计算）
            abundanceChange: (pathway.increasedCount - pathway.decreasedCount) / pathway.microorganisms.length * 100,
            // 真实指标4：显著性微生物比例
            significantRatio: pathway.microorganisms.filter(m =>
                m.significance_level === 'significant'
            ).length / pathway.microorganisms.length,
            // 真实指标5：有实验支持的比例
            evidenceRatio: pathway.microorganisms.filter(m =>
                m.experimental_evidence === 'yes'
            ).length / pathway.microorganisms.length
          }))
          .sort((a, b) => b.microbeCount - a.microbeCount) // 按微生物数量排序
          .slice(0, 10) // 取前10个

      console.log('处理后的通路数据:', this.topPathways)
    },

    // 计算真实统计信息
    calculateStatistics() {
      const allPathways = Array.from(this.pathwayMap.values())

      this.realStats.totalPathways = allPathways.length
      this.realStats.totalMicroorganisms = allPathways.reduce((sum, p) => sum + p.microorganisms.length, 0)

      // 计算平均评分
      const totalScore = allPathways.reduce((sum, p) => sum + p.totalScore, 0)
      const totalMicrobes = allPathways.reduce((sum, p) => sum + p.microorganisms.length, 0)
      this.realStats.avgRelevanceScore = totalScore / totalMicrobes

      // 计算总体丰度变化趋势（基于所有微生物）
      let totalIncreased = 0
      let totalDecreased = 0
      allPathways.forEach(pathway => {
        totalIncreased += pathway.increasedCount
        totalDecreased += pathway.decreasedCount
      })

      const totalChanged = totalIncreased + totalDecreased
      this.realStats.avgAbundanceChange = totalChanged > 0
          ? ((totalIncreased - totalDecreased) / totalChanged * 100)
          : 0

      console.log('统计信息:', this.realStats)
    },

    // 生成真实图表
    generateChart() {
      if (this.mainChart) {
        this.mainChart.dispose()
      }

      this.mainChart = echarts.init(this.$refs.mainChart)

      const data = this.topPathways.map(pathway => ({
        name: pathway.name.length > 15 ? pathway.name.substring(0, 12) + '...' : pathway.name,
        value: pathway.microorganisms.length,
        fullName: pathway.name,
        increased: pathway.increasedCount,
        decreased: pathway.decreasedCount,
        avgScore: pathway.avgScore,
        abundanceChange: pathway.abundanceChange
      }))

      // 使用柱状图展示 - 最适合展示数量对比
      const option = {
        title: {
          text: '主要代谢通路微生物分布',
          left: 'center',
          textStyle: {
            color: '#2c3e50',
            fontSize: 16,
            fontWeight: 'bold'
          }
        },
        tooltip: {
          trigger: 'axis',
          formatter: function(params) {
            const pathway = params[0].data
            return `
              <strong>${pathway.fullName}</strong><br/>
              涉及微生物: ${pathway.value} 个<br/>
              丰度增加: ${pathway.increased} 个<br/>
              丰度减少: ${pathway.decreased} 个<br/>
              平均评分: ${pathway.avgScore.toFixed(1)}<br/>
              变化趋势: ${pathway.abundanceChange > 0 ? '增加' : '减少'} (${pathway.abundanceChange.toFixed(1)}%)
            `
          }
        },
        grid: {
          left: '3%',
          right: '4%',
          bottom: '10%',
          containLabel: true
        },
        xAxis: {
          type: 'category',
          data: data.map(item => item.name),
          axisLabel: {
            rotate: 45,
            interval: 0
          },
          axisLine: {
            lineStyle: {
              color: '#ddd'
            }
          }
        },
        yAxis: {
          type: 'value',
          name: '微生物数量',
          nameTextStyle: {
            color: '#666'
          },
          axisLine: {
            lineStyle: {
              color: '#ddd'
            }
          },
          splitLine: {
            lineStyle: {
              type: 'dashed',
              color: '#eee'
            }
          }
        },
        series: [
          {
            name: '微生物数量',
            type: 'bar',
            data: data,
            itemStyle: {
              color: function(params) {
                // 根据丰度变化趋势着色
                const change = params.data.abundanceChange
                return change > 0 ? '#f56c6c' : '#67c23a'
              }
            },
            emphasis: {
              itemStyle: {
                shadowBlur: 10,
                shadowColor: 'rgba(0, 0, 0, 0.3)'
              }
            },
            label: {
              show: true,
              position: 'top',
              formatter: '{c}'
            }
          }
        ],
        dataZoom: [
          {
            type: 'inside',
            start: 0,
            end: 100
          },
          {
            show: true,
            type: 'slider',
            top: '95%',
            start: 0,
            end: 100
          }
        ]
      }

      this.mainChart.setOption(option)

      // 添加点击事件
      this.mainChart.on('click', (params) => {
        if (params.componentType === 'series' && params.dataIndex !== undefined) {
          const pathwayName = data[params.dataIndex].fullName
          this.selectPathway(pathwayName)
        }
      })
    },

    // 选择通路
    selectPathway(pathwayName) {
      this.selectedPathway = pathwayName
      const pathwayData = this.topPathways.find(p => p.name === pathwayName)

      if (pathwayData) {
        this.selectedPathwayData = {
          ...pathwayData,
          microorganisms: pathwayData.microorganisms.sort((a, b) =>
              (b.relevance_score || 0) - (a.relevance_score || 0)
          )
        }
      }
    },

    // 查看微生物详情
    viewMicroorganismDetail(row) {
      this.$emit('view-microorganism', row)
    },

    // 重置筛选
    resetFilters() {
      this.filters = {
        significance: '',
        evidence: '',
        minScore: 0
      }
      this.analyzePathways()
    },

    // 工具函数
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
  beforeUnmount() {
    if (this.mainChart) {
      this.mainChart.dispose()
    }
  }
}
</script>

<style scoped>
.pathway-analysis {
  padding: 20px;
  background: #f8f9fa;
  min-height: 100%;
}

.analysis-header {
  text-align: center;
  margin-bottom: 30px;
  padding: 20px;
  background: white;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
}

.analysis-header h3 {
  color: #2c3e50;
  margin-bottom: 10px;
  font-size: 1.8rem;
}

.analysis-header p {
  color: #6c757d;
  font-size: 1rem;
}

.control-panel {
  margin-bottom: 30px;
  border: 1px solid #e9ecef;
}

.control-item label {
  display: block;
  margin-bottom: 8px;
  color: #495057;
  font-weight: 500;
  font-size: 0.9rem;
}

.main-chart-card, .stats-card, .top-pathways-card, .pathway-details {
  border: 1px solid #e9ecef;
  border-radius: 8px;
  overflow: hidden;
}

.chart-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.chart-legend {
  display: flex;
  gap: 20px;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 5px;
  color: #6c757d;
  font-size: 0.9rem;
}

.legend-color {
  width: 12px;
  height: 12px;
  border-radius: 2px;
}

.legend-color.increased {
  background: #f56c6c;
}

.legend-color.decreased {
  background: #67c23a;
}

.stats-content {
  padding: 10px 0;
}

.stat-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 15px 0;
  border-bottom: 1px solid #f0f0f0;
}

.stat-item:last-child {
  border-bottom: none;
}

.stat-label {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #6c757d;
}

.stat-label i {
  font-size: 1.2rem;
  color: #667eea;
}

.stat-value {
  font-size: 1.4rem;
  font-weight: 600;
  color: #2c3e50;
}

.stat-value.increased {
  color: #f56c6c;
}

.stat-value.decreased {
  color: #67c23a;
}

.top-pathways-list {
  max-height: 300px;
  overflow-y: auto;
}

.pathway-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 15px;
  border-bottom: 1px solid #f0f0f0;
  cursor: pointer;
  transition: all 0.2s ease;
}

.pathway-item:hover {
  background: #f8f9fa;
}

.pathway-item.active {
  background: #e8f4ff;
  border-left: 3px solid #667eea;
}

.pathway-name {
  font-weight: 500;
  color: #2c3e50;
  margin-bottom: 5px;
}

.pathway-meta {
  display: flex;
  gap: 15px;
  font-size: 0.85rem;
  color: #6c757d;
}

.pathway-meta span {
  display: flex;
  align-items: center;
  gap: 3px;
}

.microbe-cell {
  line-height: 1.4;
}

.microbe-name {
  font-weight: 600;
  color: #303133;
}

.microbe-id {
  font-size: 0.85rem;
  color: #909399;
}

.score-cell :deep(.el-rate) {
  display: inline-block;
}

.detail-stats {
  display: flex;
  gap: 10px;
  margin-top: 10px;
}

.no-data {
  color: #c0c4cc;
  font-style: italic;
}

/* 滚动条样式 */
.top-pathways-list::-webkit-scrollbar {
  width: 6px;
}

.top-pathways-list::-webkit-scrollbar-track {
  background: #f1f1f1;
  border-radius: 3px;
}

.top-pathways-list::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 3px;
}

.top-pathways-list::-webkit-scrollbar-thumb:hover {
  background: #a8a8a8;
}
</style>
