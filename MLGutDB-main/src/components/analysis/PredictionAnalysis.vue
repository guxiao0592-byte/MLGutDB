<template>
  <div class="prediction-analysis">
    <div class="analysis-header">
      <h3>AD相关风险签名预测</h3>
      <p>训练和预测均基于数据库全量微生物记录，页面不再使用抽样或随机模拟数据</p>
      <div class="database-status">
        <span class="status-badge" :class="databaseStatus">
          {{ databaseStatus === 'connected' ? '✅' : '❌' }}
          数据库: {{ databaseStatus === 'connected' ? '已连接' : '未连接' }}
        </span>
        <span class="record-count">全量微生物记录: {{ totalRecords }}</span>
      </div>
    </div>

    <el-alert
      :title="warningMessage"
      :description="methodology"
      type="info"
      :closable="false"
      show-icon
      class="prediction-alert"
    />

    <div class="prediction-controls">
      <el-row :gutter="20">
        <el-col :span="6">
          <el-select v-model="selectedModel" placeholder="预测模型" style="width: 100%">
            <el-option label="随机森林" value="random_forest"></el-option>
            <el-option label="支持向量机" value="svm"></el-option>
            <el-option label="梯度提升树" value="xgboost"></el-option>
            <el-option label="逻辑回归" value="logistic"></el-option>
          </el-select>
        </el-col>
        <el-col :span="6">
          <el-select v-model="featureSelection" placeholder="特征策略" style="width: 100%">
            <el-option label="全部特征" value="all"></el-option>
            <el-option label="前10个高信息特征" value="top10"></el-option>
            <el-option label="前20个高信息特征" value="top20"></el-option>
            <el-option label="相关性特征" value="correlated"></el-option>
          </el-select>
        </el-col>
        <el-col :span="6">
          <el-input-number
            v-model="testSize"
            :min="0.1"
            :max="0.5"
            :step="0.05"
            label="测试集比例"
            style="width: 100%"
          ></el-input-number>
        </el-col>
        <el-col :span="6">
          <el-button
            type="primary"
            style="width: 100%"
            :loading="training"
            :disabled="!databaseConnected"
            @click="trainPredictionModel"
          >
            <i class="el-icon-data-analysis"></i>
            {{ training ? '训练中...' : '训练全库模型' }}
          </el-button>
        </el-col>
      </el-row>
    </div>

    <div v-if="loadingData && microorganismData.length === 0" class="loading-container">
      <el-skeleton :rows="6" animated />
    </div>

    <div v-else class="analysis-content">
      <el-row :gutter="20">
        <el-col :span="16">
          <div class="prediction-visualization">
            <el-tabs v-model="activePredictionTab" @tab-click="handleTabChange">
              <el-tab-pane label="ROC曲线" name="roc">
                <div ref="rocChart" style="height: 380px;"></div>
              </el-tab-pane>
              <el-tab-pane label="训练分布" name="distribution">
                <div ref="distributionChart" style="height: 380px;"></div>
              </el-tab-pane>
              <el-tab-pane label="签名贡献" name="contribution">
                <div ref="contributionChart" style="height: 380px;"></div>
              </el-tab-pane>
            </el-tabs>
          </div>
        </el-col>

        <el-col :span="8">
          <div class="model-evaluation">
            <h4>模型评估指标</h4>
            <div class="evaluation-metrics">
              <div class="evaluation-item">
                <div class="eval-label">准确率</div>
                <div class="eval-value">{{ formatPercent(modelPerformance.accuracy) }}</div>
              </div>
              <div class="evaluation-item">
                <div class="eval-label">AUC</div>
                <div class="eval-value">{{ formatDecimal(modelPerformance.auc) }}</div>
              </div>
              <div class="evaluation-item">
                <div class="eval-label">精确率</div>
                <div class="eval-value">{{ formatPercent(modelPerformance.precision) }}</div>
              </div>
              <div class="evaluation-item">
                <div class="eval-label">召回率</div>
                <div class="eval-value">{{ formatPercent(modelPerformance.recall) }}</div>
              </div>
              <div class="evaluation-item">
                <div class="eval-label">F1分数</div>
                <div class="eval-value">{{ formatDecimal(modelPerformance.f1) }}</div>
              </div>
              <div class="evaluation-item">
                <div class="eval-label">训练样本</div>
                <div class="eval-value">{{ modelPerformance.trainingSamples || 0 }}</div>
              </div>
              <div class="evaluation-item">
                <div class="eval-label">特征数量</div>
                <div class="eval-value">{{ modelPerformance.featureCount || 0 }}</div>
              </div>
              <div class="evaluation-item">
                <div class="eval-label">训练时间</div>
                <div class="eval-value">{{ formatSeconds(modelPerformance.trainingTime) }}</div>
              </div>
            </div>
          </div>

          <div class="feature-importance">
            <div class="feature-header">
              <h4>重要特征</h4>
              <span class="feature-note">{{ modelDisplayName }}</span>
            </div>
            <el-table :data="topFeatures" height="260" style="width: 100%">
              <el-table-column prop="microorganism" label="特征" min-width="130" show-overflow-tooltip></el-table-column>
              <el-table-column prop="importance" label="重要性" width="90">
                <template #default="{ row }">
                  <span class="importance-value">{{ Number(row.importance || 0).toFixed(3) }}</span>
                </template>
              </el-table-column>
              <el-table-column label="趋势" width="70" align="center">
                <template #default="{ row }">
                  <i
                    :class="row.trend === 'increase' ? 'el-icon-top' : 'el-icon-bottom'"
                    :style="{ color: row.trend === 'increase' ? '#f56c6c' : '#67c23a', fontWeight: 'bold' }"
                  ></i>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </el-col>
      </el-row>

      <div class="personalized-prediction">
        <h4>微生物组合签名预测</h4>
        <p class="prediction-description">
          训练集来自数据库全量微生物。你在下方选择的菌仅用于构建一个待评估的研究性签名组合，不影响后台训练集是否全量纳入。
        </p>

        <el-row :gutter="20">
          <el-col :span="15">
            <div class="feature-selector">
              <el-row :gutter="12">
                <el-col :span="14">
                  <el-select
                    v-model="candidateMicroorganism"
                    filterable
                    clearable
                    placeholder="从全库微生物中选择"
                    style="width: 100%"
                  >
                    <el-option
                      v-for="item in microorganismData"
                      :key="item.microorganism"
                      :label="item.microorganism"
                      :value="item.microorganism"
                    >
                      <div class="candidate-option">
                        <span class="candidate-name">{{ item.microorganism }}</span>
                        <span class="candidate-meta">
                          {{ item.canonical_name || '未标准化' }}
                          <template v-if="item.taxid"> | TaxID {{ item.taxid }}</template>
                        </span>
                      </div>
                    </el-option>
                  </el-select>
                </el-col>
                <el-col :span="4">
                  <el-input-number
                    v-model="candidateWeight"
                    :min="1"
                    :max="100"
                    :step="1"
                    style="width: 100%"
                  ></el-input-number>
                </el-col>
                <el-col :span="6">
                  <el-button type="primary" plain style="width: 100%" @click="addSelectedFeature">
                    加入组合
                  </el-button>
                </el-col>
              </el-row>

              <div class="selector-actions">
                <el-button @click="addTopEvidenceFeatures">
                  <i class="el-icon-plus"></i>
                  加入高证据微生物
                </el-button>
                <el-button @click="resetPrediction">
                  <i class="el-icon-refresh"></i>
                  重置组合
                </el-button>
              </div>
            </div>

            <el-table :data="selectedFeatures" style="width: 100%" height="340" empty-text="请先加入微生物">
              <el-table-column prop="microorganism" label="微生物" min-width="180" show-overflow-tooltip>
                <template #default="{ row }">
                  <div class="feature-microbe">
                    <div class="feature-name">{{ row.microorganism }}</div>
                    <div class="feature-meta">
                      {{ row.canonical_name || '未标准化' }}
                      <template v-if="row.taxid"> | TaxID {{ row.taxid }}</template>
                    </div>
                  </div>
                </template>
              </el-table-column>
              <el-table-column label="丰度权重" width="220">
                <template #default="{ row }">
                  <el-slider
                    v-model="row.abundance"
                    :min="1"
                    :max="100"
                    :step="1"
                    show-input
                  ></el-slider>
                </template>
              </el-table-column>
              <el-table-column label="方向" width="90" align="center">
                <template #default="{ row }">
                  <el-tag :type="row.relative_abundance_change === 'increase' ? 'danger' : 'success'" size="small">
                    {{ getDirectionText(row.relative_abundance_change) }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="main_pathway" label="主要机制" min-width="180" show-overflow-tooltip></el-table-column>
              <el-table-column label="操作" width="80" align="center">
                <template #default="{ $index }">
                  <el-button type="text" @click="removeFeature($index)">移除</el-button>
                </template>
              </el-table-column>
            </el-table>
          </el-col>

          <el-col :span="9">
            <div class="prediction-output">
              <div class="risk-assessment">
                <div class="risk-score">
                  <div class="score-value">{{ formatPercent(predictionResult.probability) }}</div>
                  <div class="score-label">AD升高型概率</div>
                </div>
                <el-tag :type="getRiskTagType(predictionResult.riskLevel)" effect="dark" size="medium">
                  {{ predictionResult.label || '未计算' }}
                </el-tag>
                <p class="risk-description">{{ getRiskDescription(predictionResult.riskLevel) }}</p>
              </div>

              <div class="prediction-details">
                <div class="detail-item">
                  <span class="detail-label">预测置信度</span>
                  <span class="detail-value">{{ formatPercent(predictionResult.confidence) }}</span>
                </div>
                <div class="detail-item">
                  <span class="detail-label">匹配微生物数</span>
                  <span class="detail-value">{{ predictionResult.matchedFeatures.length }}</span>
                </div>
                <div class="detail-item">
                  <span class="detail-label">未匹配名称</span>
                  <span class="detail-value">{{ predictionResult.unresolved.length }}</span>
                </div>
              </div>

              <el-button
                type="primary"
                style="width: 100%; margin-top: 16px;"
                :disabled="!modelTrained || selectedFeatures.length === 0"
                :loading="predicting"
                @click="makePersonalizedPrediction"
              >
                <i class="el-icon-data-analysis"></i>
                {{ predicting ? '计算中...' : '计算签名方向' }}
              </el-button>

              <el-alert
                v-if="predictionResult.warning"
                :title="predictionResult.warning"
                type="warning"
                :closable="false"
                show-icon
                class="prediction-warning"
              />

              <div class="contributors-section">
                <h5>主要贡献菌</h5>
                <div v-if="predictionResult.topContributors.length === 0" class="empty-contributors">
                  尚未生成预测结果
                </div>
                <div
                  v-for="item in predictionResult.topContributors"
                  :key="`${item.microorganism}-${item.weight}`"
                  class="contributor-item"
                >
                  <div class="contributor-name">{{ item.microorganism }}</div>
                  <div class="contributor-meta">
                    概率 {{ formatPercent(item.probability) }} | 权重 {{ item.weight }}
                  </div>
                </div>
              </div>

              <div v-if="predictionResult.unresolved.length > 0" class="unresolved-list">
                <h5>未匹配名称</h5>
                <el-tag
                  v-for="name in predictionResult.unresolved"
                  :key="name"
                  size="mini"
                  type="info"
                  effect="plain"
                >
                  {{ name }}
                </el-tag>
              </div>
            </div>
          </el-col>
        </el-row>
      </div>
    </div>
  </div>
</template>

<script>
import * as echarts from 'echarts'
import request from '@/utils/request'
import { analysisApi } from '@/api/analysis'

function createEmptyPredictionResult() {
  return {
    probability: 0,
    label: '未计算',
    confidence: 0,
    riskLevel: 'unknown',
    warning: '',
    matchedFeatures: [],
    topContributors: [],
    unresolved: []
  }
}

export default {
  name: 'PredictionAnalysis',
  data() {
    return {
      databaseStatus: 'disconnected',
      databaseConnected: false,
      selectedModel: 'random_forest',
      featureSelection: 'top10',
      testSize: 0.2,
      training: false,
      predicting: false,
      loadingData: false,
      modelTrained: false,
      totalRecords: 0,
      modelDisplayName: '随机森林',
      activePredictionTab: 'roc',
      methodology: '数据库全量微生物按 consensus_direction 构建升高型/降低型监督分类任务。',
      warningMessage: '该模型用于文献证据驱动的 AD 相关微生物签名研究，不是患者层面的临床诊断。',
      microorganismData: [],
      candidateMicroorganism: '',
      candidateWeight: 50,
      selectedFeatures: [],
      modelPerformance: {
        accuracy: 0,
        auc: 0,
        precision: 0,
        recall: 0,
        f1: 0,
        trainingSamples: 0,
        featureCount: 0,
        trainingTime: 0
      },
      rocCurveData: [],
      trainingDistribution: {
        categories: [],
        values: []
      },
      topFeatures: [],
      predictionResult: createEmptyPredictionResult(),
      rocChart: null,
      distributionChart: null,
      contributionChart: null
    }
  },
  async mounted() {
    window.addEventListener('resize', this.handleResize)
    await this.initializePage()
  },
  beforeUnmount() {
    window.removeEventListener('resize', this.handleResize)
    ;[this.rocChart, this.distributionChart, this.contributionChart].forEach(chart => {
      if (chart) chart.dispose()
    })
  },
  methods: {
    async initializePage() {
      try {
        await this.checkDatabaseStatus()
        this.$nextTick(() => {
          this.initCharts()
        })
        if (this.databaseConnected) {
          await this.trainPredictionModel({ silent: true })
        }
      } catch (error) {
        console.error('预测页面初始化失败:', error)
      }
    },

    async checkDatabaseStatus() {
      try {
        const response = await request({
          url: '/api/health',
          method: 'get'
        })

        if (response.status !== 'healthy') {
          throw new Error('数据库状态异常')
        }

        this.databaseStatus = 'connected'
        this.databaseConnected = true
        await this.fetchDataset()
      } catch (error) {
        console.error('数据库状态检查失败:', error)
        this.databaseStatus = 'disconnected'
        this.databaseConnected = false
        this.microorganismData = []
        this.totalRecords = 0
        this.$message.error('数据库全量微生物数据不可用，无法进行预测分析')
      }
    },

    async fetchDataset() {
      this.loadingData = true
      try {
        const response = await analysisApi.getFullProfileDataset({
          scope: 'full'
        })
        if (!response.success) {
          throw new Error(response.error || '画像数据加载失败')
        }

        this.microorganismData = Array.isArray(response.data) ? response.data : []
        this.totalRecords = response.pagination && response.pagination.total
          ? response.pagination.total
          : this.microorganismData.length

        if (this.selectedFeatures.length === 0) {
          this.prefillEvidenceFeatures()
        }
      } catch (error) {
        console.error('全量数据加载失败:', error)
        this.microorganismData = []
        this.totalRecords = 0
        this.$message.error('数据库全量微生物数据加载失败')
      } finally {
        this.loadingData = false
      }
    },

    prefillEvidenceFeatures(limit = 4) {
      const defaults = this.getPreferredEvidenceCandidates()
        .slice(0, limit)
        .map((item, index) => this.buildSelectedFeature(item, 70 - index * 10))

      this.selectedFeatures = defaults
    },

    buildSelectedFeature(item, abundance = 50) {
      return {
        id: item.id,
        microorganism: item.microorganism,
        canonical_name: item.canonical_name || '',
        taxid: item.taxid || null,
        relative_abundance_change: item.relative_abundance_change || 'unknown',
        main_pathway: item.main_pathway || '未提供',
        main_metabolite: item.main_metabolite || '未提供',
        abundance
      }
    },

    async trainPredictionModel(options = {}) {
      if (!this.databaseConnected) {
        this.$message.warning('数据库未连接')
        return
      }

      this.training = true
      try {
        const response = await analysisApi.trainClassification({
          model: this.selectedModel,
          feature_selection: this.featureSelection,
          test_size: this.testSize,
          scope: 'full'
        })

        if (!response.success) {
          throw new Error(response.error || '模型训练失败')
        }

        this.modelPerformance = response.data.metrics || this.modelPerformance
        this.rocCurveData = response.data.rocCurve || []
        this.trainingDistribution = response.data.distribution || this.trainingDistribution
        this.topFeatures = response.data.topFeatures || []
        this.methodology = response.data.methodology || this.methodology
        this.warningMessage = response.data.warning || this.warningMessage
        this.modelDisplayName = response.data.model && response.data.model.displayName
          ? response.data.model.displayName
          : this.modelDisplayName
        this.modelTrained = true

        this.$nextTick(() => {
          this.updateCharts()
        })

        if (this.selectedFeatures.length === 0) {
          this.prefillEvidenceFeatures()
        }

        if (this.selectedFeatures.length > 0) {
          await this.makePersonalizedPrediction({ silent: true })
        }

        if (!options.silent) {
          this.$message.success('全库预测模型训练完成')
        }
      } catch (error) {
        console.error('模型训练失败:', error)
        this.modelTrained = false
        this.$message.error('模型训练失败: ' + (error.message || '未知错误'))
      } finally {
        this.training = false
      }
    },

    async makePersonalizedPrediction(options = {}) {
      if (!this.modelTrained) {
        this.$message.warning('请先训练模型')
        return
      }
      if (this.selectedFeatures.length === 0) {
        this.$message.warning('请先加入至少一个微生物')
        return
      }

      this.predicting = true
      try {
        const response = await analysisApi.predictClassification({
          model: this.selectedModel,
          feature_selection: this.featureSelection,
          scope: 'full',
          selected_features: this.selectedFeatures.map(item => ({
            microorganism: item.microorganism,
            abundance: item.abundance
          }))
        })

        if (!response.success) {
          throw new Error(response.error || '签名预测失败')
        }

        this.predictionResult = Object.assign(createEmptyPredictionResult(), response.data || {})
        this.$nextTick(() => {
          this.updateContributionChart()
        })

        if (!options.silent) {
          this.$message.success('签名方向预测完成')
        }
      } catch (error) {
        console.error('签名预测失败:', error)
        this.predictionResult = createEmptyPredictionResult()
        this.$message.error('签名预测失败: ' + (error.message || '未知错误'))
      } finally {
        this.predicting = false
      }
    },

    addSelectedFeature() {
      const name = String(this.candidateMicroorganism || '').trim()
      if (!name) {
        this.$message.warning('请先选择微生物')
        return
      }

      if (this.selectedFeatures.some(item => item.microorganism === name)) {
        this.$message.warning('该微生物已在组合中')
        return
      }

      const match = this.microorganismData.find(item => item.microorganism === name)
      if (!match) {
        this.$message.warning('未能在全库数据中找到该微生物')
        return
      }

      this.selectedFeatures.push(this.buildSelectedFeature(match, this.candidateWeight))
      this.candidateMicroorganism = ''
      this.candidateWeight = 50
    },

    addTopEvidenceFeatures() {
      const candidates = this.getPreferredEvidenceCandidates()
        .filter(item => !this.selectedFeatures.some(feature => feature.microorganism === item.microorganism))
        .slice(0, 5)

      candidates.forEach((item, index) => {
        this.selectedFeatures.push(this.buildSelectedFeature(item, 70 - index * 10))
      })

      if (candidates.length === 0) {
        this.$message.info('高证据微生物已全部加入')
        return
      }

      this.$message.success(`已加入 ${candidates.length} 个高证据微生物`)
    },

    getPreferredEvidenceCandidates() {
      const sorted = [...this.microorganismData].sort((a, b) => (b.evidence_score || 0) - (a.evidence_score || 0))
      const preferred = sorted.filter(item => this.isPreferredPredictionFeature(item))
      return preferred.length > 0 ? preferred : sorted
    },

    isPreferredPredictionFeature(item) {
      const name = String(item && item.microorganism ? item.microorganism : '').trim().toLowerCase()
      const hasNormalization = Boolean(item && (item.taxid || item.canonical_name))
      if (!hasNormalization) {
        return false
      }
      const overlyBroadPattern = /(genera|genus|family|families|order|orders|phylum|phyla|microbiota|microbiome|flora|bacteria|species cluster)/
      return !overlyBroadPattern.test(name)
    },

    removeFeature(index) {
      this.selectedFeatures.splice(index, 1)
      if (this.selectedFeatures.length === 0) {
        this.predictionResult = createEmptyPredictionResult()
        this.updateContributionChart()
      }
    },

    resetPrediction() {
      this.predictionResult = createEmptyPredictionResult()
      this.prefillEvidenceFeatures()
      this.updateContributionChart()
    },

    initCharts() {
      if (this.$refs.rocChart && !this.rocChart) {
        this.rocChart = echarts.init(this.$refs.rocChart)
      }
      if (this.$refs.distributionChart && !this.distributionChart) {
        this.distributionChart = echarts.init(this.$refs.distributionChart)
      }
      if (this.$refs.contributionChart && !this.contributionChart) {
        this.contributionChart = echarts.init(this.$refs.contributionChart)
      }
      this.updateCharts()
    },

    updateCharts() {
      this.updateRocChart()
      this.updateDistributionChart()
      this.updateContributionChart()
    },

    updateRocChart() {
      if (!this.rocChart) return

      const rocData = Array.isArray(this.rocCurveData) ? this.rocCurveData : []
      const option = {
        title: {
          text: 'ROC曲线',
          left: 'center',
          textStyle: {
            fontSize: 16
          }
        },
        tooltip: {
          trigger: 'axis'
        },
        legend: {
          data: ['模型ROC', '随机基线'],
          top: 28
        },
        grid: {
          left: '8%',
          right: '6%',
          top: 80,
          bottom: 60
        },
        xAxis: {
          type: 'value',
          name: '假阳性率',
          min: 0,
          max: 1
        },
        yAxis: {
          type: 'value',
          name: '真阳性率',
          min: 0,
          max: 1
        },
        series: [
          {
            name: '模型ROC',
            type: 'line',
            smooth: true,
            showSymbol: false,
            data: rocData,
            lineStyle: {
              color: '#409EFF',
              width: 3
            },
            areaStyle: {
              color: 'rgba(64, 158, 255, 0.15)'
            }
          },
          {
            name: '随机基线',
            type: 'line',
            showSymbol: false,
            data: [[0, 0], [1, 1]],
            lineStyle: {
              type: 'dashed',
              color: '#909399'
            }
          }
        ]
      }

      this.rocChart.setOption(option, true)
    },

    updateDistributionChart() {
      if (!this.distributionChart) return

      const categories = this.trainingDistribution.categories || []
      const values = this.trainingDistribution.values || []
      const option = {
        title: {
          text: '全量训练集类别分布',
          left: 'center',
          textStyle: {
            fontSize: 16
          }
        },
        tooltip: {
          trigger: 'axis',
          axisPointer: {
            type: 'shadow'
          }
        },
        grid: {
          left: '8%',
          right: '6%',
          top: 80,
          bottom: 60
        },
        xAxis: {
          type: 'category',
          data: categories,
          axisLabel: {
            interval: 0
          }
        },
        yAxis: {
          type: 'value',
          name: '微生物数量'
        },
        series: [
          {
            type: 'bar',
            data: values.map((value, index) => ({
              value,
              itemStyle: {
                color: ['#f56c6c', '#67c23a', '#909399'][index] || '#409EFF'
              }
            })),
            barMaxWidth: 56,
            label: {
              show: true,
              position: 'top'
            }
          }
        ]
      }

      this.distributionChart.setOption(option, true)
    },

    updateContributionChart() {
      if (!this.contributionChart) return

      const contributors = this.predictionResult.topContributors.length > 0
        ? this.predictionResult.topContributors.map(item => ({
          name: item.microorganism,
          value: Number((((item.probability || 0) - 0.5) * 2 * (item.weight || 0)).toFixed(3)),
          rawProbability: item.probability,
          weight: item.weight
        }))
        : this.topFeatures.slice(0, 8).map(item => ({
          name: item.microorganism,
          value: Number((item.importance || 0).toFixed(3)),
          rawProbability: null,
          weight: null
        }))

      const option = {
        title: {
          text: this.predictionResult.topContributors.length > 0 ? '当前预测组合的主要贡献菌' : '训练阶段的重要特征',
          left: 'center',
          textStyle: {
            fontSize: 16
          }
        },
        tooltip: {
          trigger: 'axis',
          axisPointer: {
            type: 'shadow'
          },
          formatter: params => {
            const item = params[0] && params[0].data
            if (!item) return ''
            if (item.rawProbability == null) {
              return `${item.name}<br/>重要性: ${item.value}`
            }
            return `${item.name}<br/>贡献值: ${item.value}<br/>菌级概率: ${this.formatPercent(item.rawProbability)}<br/>权重: ${item.weight}`
          }
        },
        grid: {
          left: '20%',
          right: '8%',
          top: 80,
          bottom: 40
        },
        xAxis: {
          type: 'value',
          name: this.predictionResult.topContributors.length > 0 ? '加权贡献值' : '重要性'
        },
        yAxis: {
          type: 'category',
          data: contributors.map(item => item.name).reverse(),
          axisLabel: {
            interval: 0
          }
        },
        series: [
          {
            type: 'bar',
            data: contributors.map(item => ({
              ...item,
              value: item.value,
              itemStyle: {
                color: item.value >= 0 ? '#f56c6c' : '#67c23a'
              }
            })).reverse(),
            label: {
              show: true,
              position: 'right',
              formatter: params => Number(params.value).toFixed(3)
            }
          }
        ]
      }

      this.contributionChart.setOption(option, true)
    },

    handleTabChange() {
      this.$nextTick(() => {
        this.handleResize()
      })
    },

    handleResize() {
      ;[this.rocChart, this.distributionChart, this.contributionChart].forEach(chart => {
        if (chart) chart.resize()
      })
    },

    getDirectionText(change) {
      if (change === 'increase') return '增加'
      if (change === 'decrease') return '减少'
      return '混合'
    },

    getRiskTagType(level) {
      if (level === 'high-risk') return 'danger'
      if (level === 'medium-risk') return 'warning'
      if (level === 'low-risk') return 'success'
      return 'info'
    },

    getRiskDescription(level) {
      if (level === 'high-risk') return '当前组合更偏向 AD 相关升高型信号。'
      if (level === 'low-risk') return '当前组合更偏向 AD 相关降低型信号。'
      if (level === 'medium-risk') return '当前组合信号方向混合，需谨慎解释。'
      return '尚未计算风险签名方向。'
    },

    formatPercent(value) {
      return `${(Number(value || 0) * 100).toFixed(1)}%`
    },

    formatDecimal(value) {
      return Number(value || 0).toFixed(3)
    },

    formatSeconds(value) {
      return `${Number(value || 0).toFixed(2)}秒`
    }
  }
}
</script>

<style scoped>
.prediction-analysis {
  padding: 20px;
}

.analysis-header {
  text-align: center;
  margin-bottom: 24px;
}

.analysis-header h3 {
  color: #2c3e50;
  margin-bottom: 10px;
}

.analysis-header p {
  color: #606266;
  margin: 0 0 12px;
}

.database-status {
  display: flex;
  justify-content: center;
  gap: 16px;
  flex-wrap: wrap;
  font-size: 14px;
}

.status-badge,
.record-count {
  background: #f5f7fa;
  border-radius: 999px;
  padding: 8px 14px;
}

.status-badge.connected {
  background: #f0f9eb;
  color: #67c23a;
}

.status-badge.disconnected {
  background: #fef0f0;
  color: #f56c6c;
}

.prediction-alert {
  margin-bottom: 20px;
}

.prediction-controls {
  margin-bottom: 24px;
}

.loading-container {
  background: #fff;
  border-radius: 10px;
  padding: 20px;
}

.prediction-visualization,
.model-evaluation,
.feature-importance,
.feature-selector,
.prediction-output {
  background: #fff;
  border-radius: 10px;
  padding: 20px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.06);
}

.model-evaluation,
.feature-importance {
  margin-bottom: 20px;
}

.evaluation-metrics {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.evaluation-item {
  background: #f8fafc;
  border-radius: 8px;
  padding: 12px;
  border: 1px solid #edf2f7;
}

.eval-label {
  color: #909399;
  font-size: 13px;
  margin-bottom: 6px;
}

.eval-value {
  font-size: 20px;
  font-weight: 600;
  color: #2c3e50;
}

.feature-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.feature-note {
  font-size: 12px;
  color: #909399;
}

.importance-value {
  font-weight: 600;
  color: #409eff;
}

.personalized-prediction {
  margin-top: 24px;
}

.personalized-prediction h4 {
  margin-bottom: 8px;
  color: #2c3e50;
}

.prediction-description {
  margin: 0 0 18px;
  color: #606266;
  line-height: 1.7;
}

.selector-actions {
  display: flex;
  gap: 12px;
  margin: 16px 0;
  flex-wrap: wrap;
}

.candidate-option {
  display: flex;
  flex-direction: column;
  line-height: 1.5;
}

.candidate-name {
  color: #2c3e50;
}

.candidate-meta,
.feature-meta {
  color: #909399;
  font-size: 12px;
}

.feature-name {
  color: #2c3e50;
  font-weight: 500;
}

.risk-assessment {
  text-align: center;
  padding-bottom: 16px;
  border-bottom: 1px solid #ebeef5;
}

.risk-score {
  margin-bottom: 12px;
}

.score-value {
  font-size: 40px;
  line-height: 1;
  font-weight: 700;
  color: #409eff;
}

.score-label {
  margin-top: 8px;
  color: #909399;
}

.risk-description {
  margin: 12px 0 0;
  color: #606266;
  line-height: 1.7;
}

.prediction-details {
  margin-top: 16px;
}

.detail-item {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 0;
  border-bottom: 1px solid #f2f6fc;
}

.detail-label {
  color: #909399;
}

.detail-value {
  color: #2c3e50;
  font-weight: 600;
}

.prediction-warning {
  margin-top: 16px;
}

.contributors-section,
.unresolved-list {
  margin-top: 20px;
}

.contributors-section h5,
.unresolved-list h5 {
  margin: 0 0 12px;
  color: #2c3e50;
}

.empty-contributors {
  color: #909399;
  font-size: 13px;
}

.contributor-item {
  padding: 10px 12px;
  border-radius: 8px;
  background: #f8fafc;
  border: 1px solid #edf2f7;
  margin-bottom: 10px;
}

.contributor-name {
  color: #2c3e50;
  font-weight: 500;
  margin-bottom: 4px;
}

.contributor-meta {
  color: #606266;
  font-size: 13px;
}

.unresolved-list .el-tag {
  margin-right: 8px;
  margin-bottom: 8px;
}

@media (max-width: 1200px) {
  .evaluation-metrics {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .prediction-analysis {
    padding: 12px;
  }

  .database-status {
    flex-direction: column;
    align-items: center;
  }

  .selector-actions {
    flex-direction: column;
  }
}
</style>
