<template>
  <div class="classification-analysis">
    <!-- 头部区域保持不变 -->
    <div class="analysis-header">
      <h3>AD相关风险签名分类</h3>
      <p>基于数据库全量微生物特征的阿尔茨海默病方向性风险签名研究</p>
      <div class="database-status">
        <span class="status-badge" :class="databaseStatus">
          {{ databaseStatus === 'connected' ? '✅' : '❌' }}
          数据库: {{ databaseStatus === 'connected' ? '已连接' : '未连接' }}
        </span>
        <span class="record-count">总记录数: {{ totalRecords }}</span>
      </div>
    </div>

    <el-alert
        :title="warningMessage"
        :description="methodology"
        type="info"
        :closable="false"
        show-icon
        class="classification-alert"
    />

    <div class="model-controls">
      <!-- 控件部分保持不变 -->
      <el-row :gutter="20">
        <el-col :span="6">
            <el-select v-model="selectedModel" placeholder="选择分类模型" style="width: 100%">
              <el-option label="随机森林" value="random_forest"></el-option>
              <el-option label="支持向量机" value="svm"></el-option>
              <el-option label="梯度提升树" value="xgboost"></el-option>
              <el-option label="逻辑回归" value="logistic"></el-option>
            </el-select>
          </el-col>
        <el-col :span="6">
          <el-select v-model="featureSelection" placeholder="特征选择" style="width: 100%">
            <el-option label="全部特征" value="all"></el-option>
            <el-option label="前10个特征" value="top10"></el-option>
            <el-option label="前20个特征" value="top20"></el-option>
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
            <el-button type="primary" @click="trainModel" style="width: 100%" :loading="training" :disabled="!databaseConnected">
              <i class="el-icon-cpu"></i>
              {{ training ? '训练中...' : '训练签名模型' }}
            </el-button>
          </el-col>
        </el-row>

      <div class="data-controls" style="margin-top: 15px;">
        <el-row :gutter="20">
          <el-col :span="8">
            <el-input
                v-model="dataFilter.microorganism"
                placeholder="过滤微生物名称"
                clearable
                @clear="refreshData"
            >
              <template #prefix>
                <i class="el-icon-search"></i>
              </template>
            </el-input>
          </el-col>
          <el-col :span="8">
            <el-select
                v-model="dataFilter.significance"
                placeholder="显著性水平"
                clearable
                @change="refreshData"
                style="width: 100%"
            >
              <el-option label="高显著性" value="high"></el-option>
              <el-option label="中显著性" value="medium"></el-option>
              <el-option label="低显著性" value="low"></el-option>
              <el-option label="未知" value="unknown"></el-option>
            </el-select>
          </el-col>
          <el-col :span="8">
            <el-button-group>
              <el-button @click="refreshData" :loading="loadingData">
                <i class="el-icon-refresh"></i>
                刷新数据
              </el-button>
            </el-button-group>
          </el-col>
        </el-row>
      </div>
    </div>

    <div v-if="loadingData && microorganismData.length === 0" class="loading-container">
      <el-skeleton :rows="5" animated />
    </div>

    <div v-else class="analysis-content">
      <el-row :gutter="20">
        <el-col :span="16">
          <div class="performance-charts">
            <el-tabs v-model="activeChart" @tab-click="handleTabChange">
              <el-tab-pane label="ROC曲线" name="roc">
                <div ref="rocChart" style="height: 400px;"></div>
              </el-tab-pane>
              <el-tab-pane label="特征重要性" name="importance">
                <div ref="importanceChart" style="height: 400px;"></div>
              </el-tab-pane>
              <el-tab-pane label="混淆矩阵" name="confusion">
                <div class="confusion-matrix">
                  <div class="matrix-container">
                    <div class="matrix-header">
                      <div class="header-cell"></div>
                      <div class="header-cell">预测升高型</div>
                      <div class="header-cell">预测降低型</div>
                    </div>
                    <div class="matrix-row">
                      <div class="row-header">实际升高型</div>
                      <div class="matrix-cell tp">{{ modelPerformance.confusionMatrix?.tp || 0 }}</div>
                      <div class="matrix-cell fn">{{ modelPerformance.confusionMatrix?.fn || 0 }}</div>
                    </div>
                    <div class="matrix-row">
                      <div class="row-header">实际降低型</div>
                      <div class="matrix-cell fp">{{ modelPerformance.confusionMatrix?.fp || 0 }}</div>
                      <div class="matrix-cell tn">{{ modelPerformance.confusionMatrix?.tn || 0 }}</div>
                    </div>
                  </div>
                  <div class="matrix-metrics">
                    <div class="metric">
                      <span class="label">准确率:</span>
                      <span class="value">{{ (modelPerformance.accuracy * 100).toFixed(2) }}%</span>
                    </div>
                    <div class="metric">
                      <span class="label">精确率:</span>
                      <span class="value">{{ (modelPerformance.precision * 100).toFixed(2) }}%</span>
                    </div>
                    <div class="metric">
                      <span class="label">召回率:</span>
                      <span class="value">{{ (modelPerformance.recall * 100).toFixed(2) }}%</span>
                    </div>
                    <div class="metric">
                      <span class="label">F1分数:</span>
                      <span class="value">{{ modelPerformance.f1.toFixed(3) }}</span>
                    </div>
                  </div>
                </div>
              </el-tab-pane>
              <el-tab-pane label="数据分布" name="distribution">
                <div ref="distributionChart" style="height: 400px;"></div>
              </el-tab-pane>
            </el-tabs>
          </div>
        </el-col>

        <!-- 右侧模型性能区域保持不变 -->
        <el-col :span="8">
          <div class="model-performance">
            <h4>模型性能</h4>
            <div class="performance-metrics">
              <div class="metric-item">
                <div class="metric-label">准确率</div>
                <div class="metric-value">{{ (modelPerformance.accuracy * 100).toFixed(2) }}%</div>
                <el-progress
                    :percentage="getValidPercentage(modelPerformance.accuracy * 100)"
                    :color="getProgressColor(modelPerformance.accuracy)"
                    :show-text="false"
                ></el-progress>
              </div>
              <div class="metric-item">
                <div class="metric-label">AUC</div>
                <div class="metric-value">{{ modelPerformance.auc.toFixed(3) }}</div>
                <el-progress
                    :percentage="getValidPercentage(modelPerformance.auc * 100)"
                    :color="getProgressColor(modelPerformance.auc)"
                    :show-text="false"
                ></el-progress>
              </div>
              <div class="metric-item">
                <div class="metric-label">精确率</div>
                <div class="metric-value">{{ (modelPerformance.precision * 100).toFixed(2) }}%</div>
                <el-progress
                    :percentage="getValidPercentage(modelPerformance.precision * 100)"
                    :color="getProgressColor(modelPerformance.precision)"
                    :show-text="false"
                ></el-progress>
              </div>
              <div class="metric-item">
                <div class="metric-label">召回率</div>
                <div class="metric-value">{{ (modelPerformance.recall * 100).toFixed(2) }}%</div>
                <el-progress
                    :percentage="getValidPercentage(modelPerformance.recall * 100)"
                    :color="getProgressColor(modelPerformance.recall)"
                    :show-text="false"
                ></el-progress>
              </div>
              <div class="metric-item">
                <div class="metric-label">F1分数</div>
                <div class="metric-value">{{ modelPerformance.f1.toFixed(3) }}</div>
                <el-progress
                    :percentage="getValidPercentage(modelPerformance.f1 * 100)"
                    :color="getProgressColor(modelPerformance.f1)"
                    :show-text="false"
                ></el-progress>
              </div>
            </div>
            <div class="model-info">
              <div class="info-item">
                <span class="label">训练样本:</span>
                <span class="value">{{ modelPerformance.trainingSamples || 0 }}</span>
              </div>
              <div class="info-item">
                <span class="label">特征数量:</span>
                <span class="value">{{ modelPerformance.featureCount || 0 }}</span>
              </div>
              <div class="info-item">
                <span class="label">训练时间:</span>
                <span class="value">{{ modelPerformance.trainingTime || 0 }}秒</span>
              </div>
            </div>
          </div>

          <div class="top-features">
            <h4>重要判别特征</h4>
            <el-table
                :data="topFeatures"
                height="200"
                style="width: 100%"
                v-loading="loadingFeatures"
            >
              <el-table-column prop="microorganism" label="特征" width="140">
                <template #default="{ row }">
                  <el-tooltip :content="row.microorganism_id || '无ID'" placement="top">
                    <span>{{ row.microorganism }}</span>
                  </el-tooltip>
                </template>
              </el-table-column>
              <el-table-column prop="importance" label="重要性" width="80">
                <template #default="{ row }">
                  <span class="importance-value">{{ row.importance?.toFixed(3) || '0.000' }}</span>
                </template>
              </el-table-column>
              <el-table-column label="趋势" width="60">
                <template #default="{ row }">
                  <i :class="row.trend === 'increase' ? 'el-icon-top' : 'el-icon-bottom'"
                     :style="{
                       color: row.trend === 'increase' ? '#f56c6c' : '#67c23a',
                       fontWeight: 'bold'
                     }"></i>
                </template>
              </el-table-column>
              <el-table-column label="评分" width="80">
                <template #default="{ row }">
                  <el-rate
                      v-model="row.score"
                      disabled
                      show-score
                      text-color="#ff9900"
                      :max="10"
                      :score-template="`${row.relevance_score || 0}`"
                  >
                  </el-rate>
                </template>
              </el-table-column>
            </el-table>
            <div class="features-actions">
              <el-button size="small" @click="refreshTopFeatures" :loading="loadingFeatures">
                刷新特征
              </el-button>
              <el-button size="small" type="primary" @click="analyzeFeatures">
                详细分析
              </el-button>
            </div>
          </div>
        </el-col>
      </el-row>

      <!-- 数据表格部分保持不变 -->
      <div class="data-table-section">
        <h4>训练数据集 ({{ microorganismData.length }} 条记录)</h4>
        <el-table
            :data="paginatedMicroorganismData"
            height="300"
            style="width: 100%"
            stripe
            @row-click="handleRowClick"
            v-loading="loadingData && microorganismData.length > 0"
        >
          <el-table-column prop="microorganism" label="微生物" width="150" sortable>
            <template #default="{ row }">
              <el-tag size="small" :type="getMicroorganismTagType(row)">
                {{ row.microorganism || '未知' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="microorganism_id" label="微生物ID" width="120" sortable>
            <template #default="{ row }">
              {{ row.microorganism_id || 'N/A' }}
            </template>
          </el-table-column>
          <el-table-column prop="relative_abundance_change" label="丰度变化" width="100">
            <template #default="{ row }">
              <el-tag
                  size="small"
                  :type="row.relative_abundance_change === 'increase' ? 'danger' : 'success'"
              >
                {{ getAbundanceChangeText(row.relative_abundance_change) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="relevance_score" label="相关性评分" width="120" sortable>
            <template #default="{ row }">
              <el-progress
                  :percentage="getValidPercentage((row.relevance_score || 0) * 10)"
                  :show-text="false"
                  :color="getScoreColor(row.relevance_score)"
              />
              <span style="font-size: 12px; margin-left: 5px;">{{ row.relevance_score || 0 }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="significance_level" label="显著性水平" width="100" sortable>
            <template #default="{ row }">
              <el-tag
                  size="small"
                  :type="getSignificanceTagType(row.significance_level)"
              >
                {{ row.significance_level || 'unknown' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="main_pathway" label="主要代谢通路" width="200">
            <template #default="{ row }">
              {{ row.main_pathway || '未知' }}
            </template>
          </el-table-column>
          <el-table-column prop="main_metabolite" label="主要代谢产物" width="150">
            <template #default="{ row }">
              {{ row.main_metabolite || '未知' }}
            </template>
          </el-table-column>
          <el-table-column prop="experimental_evidence" label="实验依据" width="100">
            <template #default="{ row }">
              <el-tag
                  size="small"
                  :type="row.experimental_evidence === 'yes' ? 'success' : 'info'"
              >
                {{ getExperimentalEvidenceText(row.experimental_evidence) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="100">
            <template #default="{ row }">
              <el-button
                  size="mini"
                  type="primary"
                  @click.stop="addToPrediction(row)"
              >
                加入预测
              </el-button>
            </template>
          </el-table-column>
        </el-table>
        <div class="table-footer">
          <el-pagination
              v-model:current-page="currentPage"
              v-model:page-size="pageSize"
              :page-sizes="[10, 20, 50, 100]"
              layout="total, sizes, prev, pager, next, jumper"
              :total="totalRecords"
              @size-change="handleSizeChange"
              @current-change="handleCurrentChange"
              :disabled="loadingData"
          />
        </div>
      </div>

      <!-- 实时预测部分保持不变 -->
      <div class="prediction-section">
        <h4>风险签名预测</h4>
        <el-row :gutter="20">
          <el-col :span="18">
            <div class="feature-inputs">
              <div v-for="(feature, index) in selectedFeatures" :key="feature.id" class="feature-input">
                <div class="feature-header">
                  <span class="feature-label">{{ feature.microorganism }}</span>
                  <el-button
                      size="mini"
                      type="danger"
                      icon="el-icon-delete"
                      circle
                      @click="removeFeature(index)"
                  ></el-button>
                </div>
                <div class="feature-details">
                  <span class="detail-item">ID: {{ feature.microorganism_id }}</span>
                  <span class="detail-item">通路: {{ feature.main_pathway || '未知' }}</span>
                  <span class="detail-item">代谢物: {{ feature.main_metabolite || '未知' }}</span>
                </div>
                <div class="slider-container">
                  <el-slider
                      v-model="feature.abundance"
                      :min="0"
                      :max="100"
                      :step="1"
                      show-stops
                      show-input
                      :marks="{
                      0: '0%',
                      25: '25%',
                      50: '50%',
                      75: '75%',
                      100: '100%'
                    }"
                      @change="onFeatureChange(feature)"
                  ></el-slider>
                  <div class="abundance-info">
                    <span>丰度: {{ feature.abundance }}%</span>
                    <span class="trend">
                      趋势:
                      <i :class="feature.relative_abundance_change === 'increase' ? 'el-icon-top' : 'el-icon-bottom'"
                         :style="{
                           color: feature.relative_abundance_change === 'increase' ? '#f56c6c' : '#67c23a'
                         }"></i>
                      {{ getAbundanceChangeText(feature.relative_abundance_change) }}
                    </span>
                  </div>
                </div>
              </div>
              <div v-if="selectedFeatures.length === 0" class="empty-features">
                <el-empty description="请从数据表格中选择微生物加入预测">
                  <el-button type="primary" @click="addRandomFeatures">
                    加入高证据特征
                  </el-button>
                </el-empty>
              </div>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="prediction-result">
              <div class="result-card" :class="predictionResult.riskLevel">
                <div class="result-title">签名结果</div>
                <div class="result-probability">
                  {{ (predictionResult.probability * 100).toFixed(1) }}%
                </div>
                <div class="result-label">{{ predictionResult.label }}</div>
                <div class="result-confidence">
                  置信度: {{ (predictionResult.confidence * 100).toFixed(1) }}%
                </div>
                <div class="result-details">
                  <div class="detail-item">
                    <span class="label">模型:</span>
                    <span class="value">{{ modelDisplayName }}</span>
                  </div>
                  <div class="detail-item">
                    <span class="label">特征数:</span>
                    <span class="value">{{ selectedFeatures.length }}</span>
                  </div>
                  <div class="detail-item">
                    <span class="label">时间:</span>
                    <span class="value">{{ new Date().toLocaleTimeString() }}</span>
                  </div>
                </div>
              </div>
              <div class="prediction-actions">
                <el-button
                    type="primary"
                    @click="makePrediction"
                    style="width: 100%; margin-top: 10px;"
                    :disabled="!modelTrained || selectedFeatures.length === 0"
                    :loading="predicting"
                >
                  <i class="el-icon-position"></i>
                  计算签名
                </el-button>
                <el-button
                    type="warning"
                    @click="resetPrediction"
                    style="width: 100%; margin-top: 10px;"
                >
                  <i class="el-icon-refresh-left"></i>
                  重置预测
                </el-button>
              </div>
            </div>
          </el-col>
        </el-row>
      </div>
    </div>

    <!-- 微生物详情对话框保持不变 -->
    <el-dialog
        :visible.sync="detailDialogVisible"
        :title="`微生物详情 - ${selectedMicroorganism?.microorganism || ''}`"
        width="600px"
    >
      <div v-if="selectedMicroorganism" class="microorganism-detail">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="微生物ID">
            {{ selectedMicroorganism.microorganism_id || 'N/A' }}
          </el-descriptions-item>
          <el-descriptions-item label="丰度变化">
            <el-tag :type="selectedMicroorganism.relative_abundance_change === 'increase' ? 'danger' : 'success'">
              {{ getAbundanceChangeText(selectedMicroorganism.relative_abundance_change) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="相关性评分">
            <el-rate
                v-model="selectedMicroorganism.relevance_score"
                disabled
                show-score
                text-color="#ff9900"
                :max="10"
            />
          </el-descriptions-item>
          <el-descriptions-item label="显著性水平">
            <el-tag :type="getSignificanceTagType(selectedMicroorganism.significance_level)">
              {{ selectedMicroorganism.significance_level || 'unknown' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="主要代谢通路">
            {{ selectedMicroorganism.main_pathway || '未知' }}
          </el-descriptions-item>
          <el-descriptions-item label="主要代谢产物">
            {{ selectedMicroorganism.main_metabolite || '未知' }}
          </el-descriptions-item>
          <el-descriptions-item label="实验依据">
            <el-tag :type="selectedMicroorganism.experimental_evidence === 'yes' ? 'success' : 'info'">
              {{ getExperimentalEvidenceText(selectedMicroorganism.experimental_evidence) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="PubMed ID">
            <el-link
                v-if="selectedMicroorganism.pubmed_id"
                :href="`https://pubmed.ncbi.nlm.nih.gov/${selectedMicroorganism.pubmed_id}/`"
                target="_blank"
                type="primary"
            >
              {{ selectedMicroorganism.pubmed_id }}
            </el-link>
            <span v-else>无</span>
          </el-descriptions-item>
          <el-descriptions-item label="倍数变化">
            {{ selectedMicroorganism.fold_change || 'N/A' }}
          </el-descriptions-item>
          <el-descriptions-item label="P值">
            {{ selectedMicroorganism.p_value || 'N/A' }}
          </el-descriptions-item>
          <el-descriptions-item label="创建时间">
            {{ formatDate(selectedMicroorganism.created_at) }}
          </el-descriptions-item>
        </el-descriptions>
      </div>
    </el-dialog>
  </div>
</template>

<script>
import * as echarts from 'echarts'
import request from '@/utils/request'

export default {
  name: 'ClassificationAnalysis',
  data() {
    return {
      // 数据库连接状态
      databaseStatus: 'checking',
      databaseConnected: false,
      totalRecords: 0,

      // 模型配置
      selectedModel: 'random_forest',
      featureSelection: 'top10',
      testSize: 0.2,
      training: false,
      activeChart: 'roc',
      modelTrained: false,
      predicting: false,
      modelDisplayName: '随机森林',
      methodology: '数据库全量微生物方向性研究模型，不用于患者临床诊断。',
      warningMessage: '该模块输出的是基于数据库全量微生物的阿尔茨海默病相关风险签名方向，不是患者级疾病诊断。',
      rocCurveData: [],
      trainingDistribution: null,

      // 数据加载
      loadingData: true,
      loadingFeatures: false,
      chartsInitialized: false,
      currentPage: 1,
      pageSize: 20,

      // 数据筛选
      dataFilter: {
        microorganism: '',
        significance: ''
      },

      // 数据库数据
      microorganismData: [],

      // 模型性能
      modelPerformance: {
        accuracy: 0,
        auc: 0,
        precision: 0,
        recall: 0,
        f1: 0,
        trainingSamples: 0,
        featureCount: 0,
        trainingTime: 0,
        confusionMatrix: {
          tp: 0,
          fp: 0,
          fn: 0,
          tn: 0
        }
      },

      // 特征重要性
      topFeatures: [],

      // 预测特征
      selectedFeatures: [],

      // 预测结果
      predictionResult: {
        probability: 0,
        label: '未预测',
        confidence: 0,
        riskLevel: 'unknown'
      },

      // 图表实例
      rocChart: null,
      importanceChart: null,
      distributionChart: null,

      // 对话框
      detailDialogVisible: false,
      selectedMicroorganism: null,
    }
  },
  mounted() {
    console.log('ClassificationAnalysis mounted')
    this.checkDatabaseStatus()
  },
  watch: {
    activeChart(newVal) {
      if (newVal) {
        this.$nextTick(() => {
          this.resizeCurrentChart()
        })
      }
    },
    'dataFilter.microorganism': function(newVal) {
      if (newVal === '') {
        this.currentPage = 1
        this.fetchData()
      }
    }
  },
  computed: {
    paginatedMicroorganismData() {
      if (!Array.isArray(this.microorganismData) || this.pageSize <= 0) {
        return this.microorganismData
      }
      const start = (this.currentPage - 1) * this.pageSize
      return this.microorganismData.slice(start, start + this.pageSize)
    }
  },
  methods: {
    // ==================== 图表相关方法 ====================
    initCharts() {
      console.log('初始化图表...')

      // 初始化图表实例
      this.$nextTick(() => {
        try {
          if (this.$refs.rocChart) {
            this.rocChart = echarts.init(this.$refs.rocChart)
            console.log('ROC图表初始化成功')
          }

          if (this.$refs.importanceChart) {
            this.importanceChart = echarts.init(this.$refs.importanceChart)
            console.log('重要性图表初始化成功')
          }

          if (this.$refs.distributionChart) {
            this.distributionChart = echarts.init(this.$refs.distributionChart)
            console.log('分布图表初始化成功')
          }

          this.chartsInitialized = true

          // 更新所有图表
          this.updateCharts()

          // 添加窗口大小变化监听
          window.addEventListener('resize', this.resizeCharts)
        } catch (error) {
          console.error('初始化图表失败:', error)
        }
      })
    },

    updateCharts() {
      console.log('更新所有图表...')
      if (!this.chartsInitialized) {
        console.warn('图表未初始化，跳过更新')
        return
      }

      try {
        this.updateRocChart()
        this.updateImportanceChart()
        this.updateDistributionChart()
      } catch (error) {
        console.error('更新图表失败:', error)
      }
    },

    updateRocChart() {
      if (!this.rocChart) {
        console.warn('ROC图表实例不存在')
        return
      }

      try {
        console.log('更新ROC图表...')

        const option = {
          title: {
            text: 'ROC曲线 - AD相关风险签名模型',
            left: 'center',
            textStyle: {
              fontSize: 16,
              fontWeight: 'bold'
            }
          },
          tooltip: {
            trigger: 'axis',
            formatter: (params) => {
              const data = params[0]
              return `假阳性率: ${data.value[0].toFixed(3)}<br/>真阳性率: ${data.value[1].toFixed(3)}`
            }
          },
          legend: {
            data: ['模型ROC曲线', '随机分类线'],
            bottom: 10
          },
          grid: {
            left: '5%',
            right: '5%',
            bottom: '15%',
            top: '15%',
            containLabel: true
          },
          xAxis: {
            type: 'value',
            name: '假阳性率 (FPR)',
            min: 0,
            max: 1,
            axisLine: {
              lineStyle: {
                color: '#999'
              }
            },
            splitLine: {
              lineStyle: {
                type: 'dashed',
                color: '#eee'
              }
            }
          },
          yAxis: {
            type: 'value',
            name: '真阳性率 (TPR)',
            min: 0,
            max: 1,
            axisLine: {
              lineStyle: {
                color: '#999'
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
              name: '模型ROC曲线',
              type: 'line',
              data: this.generateROCData(),
              smooth: true,
              lineStyle: {
                color: '#1890ff',
                width: 3
              },
              itemStyle: {
                color: '#1890ff'
              },
              areaStyle: {
                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                  { offset: 0, color: 'rgba(24, 144, 255, 0.5)' },
                  { offset: 1, color: 'rgba(24, 144, 255, 0.1)' }
                ])
              },
              symbol: 'none'
            },
            {
              name: '随机分类线',
              type: 'line',
              data: [[0, 0], [1, 1]],
              lineStyle: {
                color: '#d9d9d9',
                type: 'dashed',
                width: 2
              },
              itemStyle: {
                color: '#d9d9d9'
              },
              symbol: 'none'
            }
          ],
          textStyle: {
            fontFamily: 'Arial, sans-serif'
          }
        }

        this.rocChart.setOption(option)
        console.log('ROC图表更新完成')
      } catch (error) {
        console.error('更新ROC图表失败:', error)
      }
    },

    updateImportanceChart() {
      if (!this.importanceChart) {
        console.warn('重要性图表实例不存在')
        return
      }

      try {
        console.log('更新重要性图表...')

        // 使用实际数据或示例数据
        const features = this.topFeatures.length > 0 ? this.topFeatures : this.getDefaultFeatures()

        console.log('特征数据:', features)

        const option = {
          title: {
            text: '微生物特征重要性排名',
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
              const data = params[0]
              return `${data.name}<br/>重要性: ${data.value.toFixed(3)}`
            }
          },
          grid: {
            left: '10%',
            right: '5%',
            bottom: '5%',
            top: '15%',
            containLabel: true
          },
          xAxis: {
            type: 'value',
            name: '重要性得分',
            axisLine: {
              lineStyle: {
                color: '#999'
              }
            },
            splitLine: {
              lineStyle: {
                type: 'dashed',
                color: '#eee'
              }
            }
          },
          yAxis: {
            type: 'category',
            data: features.map(f => f.microorganism).reverse(),
            axisLabel: {
              interval: 0,
              fontSize: 12
            },
            axisLine: {
              lineStyle: {
                color: '#999'
              }
            }
          },
          series: [
            {
              name: '重要性',
              type: 'bar',
              data: features.map(f => ({
                value: f.importance || 0.1,
                itemStyle: {
                  color: f.trend === 'increase' ? '#ff4d4f' : '#52c41a'
                }
              })).reverse(),
              label: {
                show: true,
                position: 'right',
                formatter: '{c}',
                fontSize: 12
              },
              barWidth: '60%'
            }
          ],
          textStyle: {
            fontFamily: 'Arial, sans-serif'
          }
        }

        this.importanceChart.setOption(option)
        console.log('重要性图表更新完成')
      } catch (error) {
        console.error('更新重要性图表失败:', error)
      }
    },

    updateDistributionChart() {
      if (!this.distributionChart) {
        console.warn('分布图表实例不存在')
        return
      }

      try {
        console.log('更新分布图表...')

        // 统计不同类别的数据分布
        const distributionData = this.getDistributionData()

        console.log('分布数据:', distributionData)

        const option = {
          title: {
            text: '微生物数据分布',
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
            }
          },
          grid: {
            left: '5%',
            right: '5%',
            bottom: '15%',
            top: '15%',
            containLabel: true
          },
          xAxis: {
            type: 'category',
            data: distributionData.categories,
            axisLabel: {
              rotate: 45,
              fontSize: 12
            },
            axisLine: {
              lineStyle: {
                color: '#999'
              }
            }
          },
          yAxis: {
            type: 'value',
            name: '数量',
            axisLine: {
              lineStyle: {
                color: '#999'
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
              data: distributionData.values,
              itemStyle: {
                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                  { offset: 0, color: '#83bff6' },
                  { offset: 0.5, color: '#188df0' },
                  { offset: 1, color: '#188df0' }
                ])
              },
              label: {
                show: true,
                position: 'top',
                fontSize: 12
              },
              barWidth: '40%'
            }
          ],
          textStyle: {
            fontFamily: 'Arial, sans-serif'
          }
        }

        this.distributionChart.setOption(option)
        console.log('分布图表更新完成')
      } catch (error) {
        console.error('更新分布图表失败:', error)
      }
    },

    getDefaultFeatures() {
      return []
    },

    getDistributionData() {
      if (
          this.trainingDistribution &&
          Array.isArray(this.trainingDistribution.categories) &&
          Array.isArray(this.trainingDistribution.values)
      ) {
        return {
          categories: [...this.trainingDistribution.categories],
          values: [...this.trainingDistribution.values]
        }
      }

      // 如果没有数据，返回示例数据
      if (!this.microorganismData || this.microorganismData.length === 0) {
        return {
          categories: ['高显著性', '中显著性', '低显著性', '未知'],
          values: [0, 0, 0, 0]
        }
      }

      // 统计显著性水平分布
      const significanceCounts = {
        high: 0,
        medium: 0,
        low: 0,
        unknown: 0
      }

      this.microorganismData.forEach(item => {
        const level = item.significance_level?.toLowerCase() || 'unknown'
        if (significanceCounts.hasOwnProperty(level)) {
          significanceCounts[level]++
        } else {
          significanceCounts.unknown++
        }
      })

      return {
        categories: ['高显著性', '中显著性', '低显著性', '未知'],
        values: [
          significanceCounts.high,
          significanceCounts.medium,
          significanceCounts.low,
          significanceCounts.unknown
        ]
      }
    },

    generateROCData() {
      return this.rocCurveData.length ? this.rocCurveData : [[0, 0], [1, 1]]
    },

    resizeCharts() {
      if (this.rocChart) {
        try {
          this.rocChart.resize()
        } catch (e) {
          console.warn('ROC图表resize失败:', e)
        }
      }
      if (this.importanceChart) {
        try {
          this.importanceChart.resize()
        } catch (e) {
          console.warn('重要性图表resize失败:', e)
        }
      }
      if (this.distributionChart) {
        try {
          this.distributionChart.resize()
        } catch (e) {
          console.warn('分布图表resize失败:', e)
        }
      }
    },

    resizeCurrentChart() {
      this.$nextTick(() => {
        switch (this.activeChart) {
          case 'roc':
            if (this.rocChart) this.rocChart.resize()
            break
          case 'importance':
            if (this.importanceChart) this.importanceChart.resize()
            break
          case 'distribution':
            if (this.distributionChart) this.distributionChart.resize()
            break
        }
      })
    },

    handleTabChange(tab) {
      console.log('切换到标签:', tab.name)
      this.$nextTick(() => {
        this.resizeCurrentChart()
      })
    },

    // ==================== 数据库相关方法 ====================
    async checkDatabaseStatus() {
      console.log('检查数据库状态...')
      try {
        const response = await request({
          url: '/api/health',
          method: 'get'
        })

        if (response.status === 'healthy') {
          this.databaseStatus = 'connected'
          this.databaseConnected = true
          console.log('数据库连接成功')

          await this.fetchData()

          // 数据加载完成后初始化图表
          this.$nextTick(() => {
            this.initCharts()
          })
        } else {
          throw new Error('数据库状态异常')
        }
      } catch (error) {
        console.error('数据库连接检查失败:', error)
        this.databaseStatus = 'disconnected'
        this.databaseConnected = false
        this.microorganismData = []
        this.totalRecords = 0
        this.topFeatures = []
        this.$message.error('数据库全量微生物数据不可用，无法进行研究级分类分析')
      }
    },

    async fetchData() {
      this.loadingData = true
      try {
        const params = { scope: 'full' }

        if (this.dataFilter.microorganism) {
          params.microorganism = this.dataFilter.microorganism
        }
        if (this.dataFilter.significance) {
          params.significance_level = this.dataFilter.significance
        }

        const response = await request({
          url: '/api/analysis/profile-dataset',
          method: 'get',
          params: {
            page_size: -1,
            ...params
          }
        })

        if (!response.success) {
          throw new Error(response.error || '画像数据加载失败')
        }

        this.microorganismData = Array.isArray(response.data) ? response.data : []
        this.totalRecords = response.pagination?.total || this.microorganismData.length || 0
        const totalPages = this.pageSize > 0 ? Math.max(1, Math.ceil(this.totalRecords / this.pageSize)) : 1
        if (this.currentPage > totalPages) {
          this.currentPage = totalPages
        }

        // 提取重要特征
        this.extractTopFeatures()

        // 更新图表
        if (this.chartsInitialized) {
          this.updateImportanceChart()
          this.updateDistributionChart()
        }
      } catch (error) {
        console.error('获取数据失败:', error)
        this.microorganismData = []
        this.totalRecords = 0
      } finally {
        this.loadingData = false
      }
    },

    extractTopFeatures() {
      if (!Array.isArray(this.microorganismData) || this.microorganismData.length === 0) {
        this.topFeatures = this.getDefaultFeatures()
        return
      }

      try {
        const sortedData = [...this.microorganismData]
            .filter(item => item && item.relevance_score != null)
            .sort((a, b) => (b.evidence_score || b.relevance_score || 0) - (a.evidence_score || a.relevance_score || 0))
            .slice(0, 5)

        this.topFeatures = sortedData.map(item => ({
          microorganism: item.microorganism || '未知',
          microorganism_id: item.microorganism_id || 'N/A',
          importance: (item.evidence_score || (item.relevance_score || 0) * 10) / 100,
          trend: item.relative_abundance_change === 'decrease' ? 'decrease' : 'increase',
          relevance_score: item.relevance_score || 0,
          score: Math.min(10, item.relevance_score || 0)
        }))
      } catch (error) {
        console.error('提取特征失败:', error)
        this.topFeatures = this.getDefaultFeatures()
      }
    },

    // ==================== 模型训练和预测方法 ====================
    async trainModel() {
      if (!this.databaseConnected) {
        this.$message.warning('数据库未连接')
        return
      }

      this.training = true
      try {
        const response = await request({
          url: '/api/analysis/classification/train',
          method: 'post',
          data: {
            model: this.selectedModel,
            feature_selection: this.featureSelection,
            test_size: this.testSize,
            scope: 'full'
          }
        })
        if (!response.success) {
          throw new Error('模型训练失败')
        }

        this.modelPerformance = response.data.metrics || this.modelPerformance
        this.rocCurveData = response.data.rocCurve || []
        this.topFeatures = response.data.topFeatures || []
        this.trainingDistribution = response.data.distribution || null
        this.modelDisplayName = response.data.model?.displayName || this.modelDisplayName
        this.methodology = response.data.methodology || this.methodology
        this.warningMessage = response.data.warning || this.warningMessage
        this.modelTrained = true

        this.updateCharts()
        this.$message.success('模型训练完成！')
      } catch (error) {
        console.error('模型训练失败:', error)
        this.$message.error('模型训练失败: ' + (error.message || '未知错误'))
      } finally {
        this.training = false
      }
    },

    // ==================== 工具方法 ====================
    getValidPercentage(value) {
      const num = Number(value)
      if (isNaN(num) || num < 0) return 0
      if (num > 100) return 100
      return Math.round(num)
    },

    getProgressColor(value) {
      if (!value && value !== 0) return '#909399'
      if (value > 0.8) return '#67c23a'
      if (value > 0.6) return '#e6a23c'
      return '#f56c6c'
    },

    getScoreColor(score) {
      if (!score && score !== 0) return '#909399'
      if (score >= 8) return '#f56c6c'
      if (score >= 6) return '#e6a23c'
      return '#67c23a'
    },

    getMicroorganismTagType(row) {
      if (!row || row.relevance_score == null) return ''
      if (row.relevance_score >= 8) return 'danger'
      if (row.relevance_score >= 6) return 'warning'
      return 'success'
    },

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
      if (change === 'increase') return '↑ 增加'
      if (change === 'decrease') return '↓ 减少'
      if (change === 'mixed') return '↕ 混合'
      return '未知'
    },

    getExperimentalEvidenceText(evidence) {
      if (!evidence) return '未知'
      if (evidence === 'yes') return '有'
      if (evidence === 'unclear') return '部分'
      return '无'
    },

    formatDate(dateString) {
      if (!dateString) return '未知'
      try {
        return new Date(dateString).toLocaleString('zh-CN')
      } catch {
        return dateString
      }
    },

    // ==================== 事件处理方法 ====================
    handleRowClick(row) {
      this.selectedMicroorganism = row
      this.detailDialogVisible = true
    },

    handleSizeChange(newSize) {
      this.pageSize = newSize
      this.currentPage = 1
    },

    handleCurrentChange(newPage) {
      this.currentPage = newPage
    },

    addToPrediction(row) {
      if (!row || !row.id) return

      if (this.selectedFeatures.some(f => f.id === row.id)) {
        this.$message.warning('该微生物已在预测列表中')
        return
      }

      this.selectedFeatures.push({
        id: row.id,
        microorganism: row.microorganism || '未知',
        microorganism_id: row.microorganism_id || 'N/A',
        relative_abundance_change: row.relative_abundance_change || 'unknown',
        relevance_score: row.relevance_score || 0,
        main_pathway: row.main_pathway || '未知',
        main_metabolite: row.main_metabolite || '未知',
        abundance: 50
      })

      this.$message.success('已添加到预测列表')
    },

    removeFeature(index) {
      if (index >= 0 && index < this.selectedFeatures.length) {
        this.selectedFeatures.splice(index, 1)
        this.$message.success('已移除特征')
      }
    },

    addRandomFeatures() {
      if (!Array.isArray(this.microorganismData) || this.microorganismData.length === 0) {
        this.$message.warning('没有可用的微生物数据')
        return
      }

      const selected = [...this.microorganismData]
          .filter(item => item != null)
          .sort((a, b) => (b.evidence_score || 0) - (a.evidence_score || 0))
          .slice(0, Math.min(3, this.microorganismData.length))

      this.selectedFeatures = selected.map(item => ({
        id: item.id,
        microorganism: item.microorganism || '未知',
        microorganism_id: item.microorganism_id || 'N/A',
        relative_abundance_change: item.relative_abundance_change || 'unknown',
        relevance_score: item.relevance_score || 0,
        main_pathway: item.main_pathway || '未知',
        main_metabolite: item.main_metabolite || '未知',
        abundance: 50
      }))

      this.$message.success(`已加入 ${this.selectedFeatures.length} 个高证据微生物特征`)
    },

    async makePrediction() {
      if (this.selectedFeatures.length === 0) {
        this.$message.warning('请先选择微生物特征')
        return
      }

      this.predicting = true
      try {
        const response = await request({
          url: '/api/analysis/classification/predict',
          method: 'post',
          data: {
            model: this.selectedModel,
            feature_selection: this.featureSelection,
            scope: 'full',
            selected_features: this.selectedFeatures
          }
        })
        if (!response.success) {
          throw new Error('风险签名计算失败')
        }
        this.predictionResult = {
          probability: response.data.probability,
          label: response.data.label,
          confidence: response.data.confidence,
          riskLevel: response.data.riskLevel
        }
        this.warningMessage = response.data.warning || this.warningMessage
        this.$message.success('风险签名计算完成！')
      } catch (error) {
        console.error('预测失败:', error)
        this.$message.error('预测失败: ' + (error.message || '未知错误'))
      } finally {
        this.predicting = false
      }
    },

    resetPrediction() {
      this.selectedFeatures = []
      this.predictionResult = {
        probability: 0,
        label: '未预测',
        confidence: 0,
        riskLevel: 'unknown'
      }
      this.$message.success('已重置预测')
    },

    refreshData() {
      this.currentPage = 1
      this.fetchData()
    },

    refreshTopFeatures() {
      this.extractTopFeatures()
      if (this.importanceChart) {
        this.updateImportanceChart()
      }
    },

    analyzeFeatures() {
      this.$message.info('特征分析功能开发中...')
    },

    exportData() {
      try {
        const dataStr = JSON.stringify(this.microorganismData, null, 2)
        const dataUri = 'data:application/json;charset=utf-8,' + encodeURIComponent(dataStr)

        const link = document.createElement('a')
        link.href = dataUri
        link.download = `microbiome_data_${new Date().toISOString().slice(0,10)}.json`
        link.click()

        this.$message.success('数据导出成功')
      } catch (error) {
        console.error('导出数据失败:', error)
        this.$message.error('导出数据失败')
      }
    },

    savePredictionResult() {
      if (!this.predictionResult.probability) {
        this.$message.warning('没有预测结果可保存')
        return
      }

      const result = {
        timestamp: new Date().toISOString(),
        model: this.selectedModel,
        features: this.selectedFeatures,
        result: this.predictionResult
      }

      console.log('预测结果:', result)
      this.$message.success('预测结果已保存（查看控制台）')
    },

    onFeatureChange(feature) {
      console.log('特征变化:', feature.microorganism, feature.abundance)
    }
  },

  beforeUnmount() {
    window.removeEventListener('resize', this.resizeCharts)

    if (this.rocChart) {
      this.rocChart.dispose()
      this.rocChart = null
    }
    if (this.importanceChart) {
      this.importanceChart.dispose()
      this.importanceChart = null
    }
    if (this.distributionChart) {
      this.distributionChart.dispose()
      this.distributionChart = null
    }
  }
}
</script>

<style scoped>
.classification-analysis {
  padding: 20px;
  background: linear-gradient(135deg, #f5f7fa 0%, #e4e7ed 100%);
  min-height: 100vh;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', 'Helvetica Neue', Helvetica, Arial, sans-serif;
}

/* ==================== 头部区域 ==================== */
.analysis-header {
  text-align: center;
  margin-bottom: 30px;
  padding: 30px 20px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 16px;
  box-shadow: 0 12px 32px rgba(102, 126, 234, 0.25);
  color: white;
  position: relative;
  overflow: hidden;
}

.analysis-header::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: url("data:image/svg+xml,%3Csvg width='100' height='100' viewBox='0 0 100 100' xmlns='http://www.w3.org/2000/svg'%3E%3Cpath d='M11 18c3.866 0 7-3.134 7-7s-3.134-7-7-7-7 3.134-7 7 3.134 7 7 7zm48 25c3.866 0 7-3.134 7-7s-3.134-7-7-7-7 3.134-7 7 3.134 7 7 7zm-43-7c1.657 0 3-1.343 3-3s-1.343-3-3-3-3 1.343-3 3 1.343 3 3 3zm63 31c1.657 0 3-1.343 3-3s-1.343-3-3-3-3 1.343-3 3 1.343 3 3 3zM34 90c1.657 0 3-1.343 3-3s-1.343-3-3-3-3 1.343-3 3 1.343 3 3 3zm56-76c1.657 0 3-1.343 3-3s-1.343-3-3-3-3 1.343-3 3 1.343 3 3 3zM12 86c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm28-65c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm23-11c2.76 0 5-2.24 5-5s-2.24-5-5-5-5 2.24-5 5 2.24 5 5 5zm-6 60c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm29 22c2.76 0 5-2.24 5-5s-2.24-5-5-5-5 2.24-5 5 2.24 5 5 5zM32 63c2.76 0 5-2.24 5-5s-2.24-5-5-5-5 2.24-5 5 2.24 5 5 5zm57-13c2.76 0 5-2.24 5-5s-2.24-5-5-5-5 2.24-5 5 2.24 5 5 5zm-9-21c1.105 0 2-.895 2-2s-.895-2-2-2-2 .895-2 2 .895 2 2 2zM60 91c1.105 0 2-.895 2-2s-.895-2-2-2-2 .895-2 2 .895 2 2 2zM35 41c1.105 0 2-.895 2-2s-.895-2-2-2-2 .895-2 2 .895 2 2 2zM12 60c1.105 0 2-.895 2-2s-.895-2-2-2-2 .895-2 2 .895 2 2 2z' fill='%23ffffff' fill-opacity='0.05' fill-rule='evenodd'/%3E%3C/svg%3E");
  opacity: 0.15;
}

.analysis-header h3 {
  color: white;
  margin-bottom: 12px;
  font-size: 32px;
  font-weight: 700;
  position: relative;
  z-index: 1;
  text-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
}

.analysis-header p {
  color: rgba(255, 255, 255, 0.9);
  margin-bottom: 25px;
  font-size: 16px;
  line-height: 1.6;
  position: relative;
  z-index: 1;
  max-width: 800px;
  margin-left: auto;
  margin-right: auto;
}

.database-status {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 20px;
  margin-top: 25px;
  flex-wrap: wrap;
  position: relative;
  z-index: 1;
}

.status-badge {
  padding: 10px 20px;
  border-radius: 50px;
  font-size: 14px;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 8px;
  backdrop-filter: blur(10px);
  border: 1px solid rgba(255, 255, 255, 0.2);
  background: rgba(255, 255, 255, 0.1);
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
  transition: all 0.3s ease;
}

.status-badge:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.15);
}

.status-badge.connected {
  background: rgba(103, 194, 58, 0.15);
  color: #67c23a;
  border-color: rgba(103, 194, 58, 0.3);
}

.status-badge.disconnected {
  background: rgba(245, 108, 108, 0.15);
  color: #f56c6c;
  border-color: rgba(245, 108, 108, 0.3);
}

.status-badge.checking {
  background: rgba(230, 162, 60, 0.15);
  color: #e6a23c;
  border-color: rgba(230, 162, 60, 0.3);
}

.record-count {
  padding: 10px 20px;
  background: rgba(255, 255, 255, 0.15);
  color: white;
  border-radius: 50px;
  font-size: 14px;
  font-weight: 600;
  border: 1px solid rgba(255, 255, 255, 0.3);
  backdrop-filter: blur(10px);
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
  transition: all 0.3s ease;
}

.record-count:hover {
  transform: translateY(-2px);
  background: rgba(255, 255, 255, 0.2);
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.15);
}

/* ==================== 模型控制区域 ==================== */
.model-controls {
  margin-bottom: 30px;
  padding: 25px;
  background: white;
  border-radius: 16px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.08);
  border: 1px solid rgba(232, 237, 250, 0.6);
  transition: all 0.3s ease;
}

.model-controls:hover {
  box-shadow: 0 12px 48px rgba(0, 0, 0, 0.12);
  transform: translateY(-2px);
}

.model-controls .el-row {
  margin-bottom: 15px;
}

.model-controls .el-col {
  margin-bottom: 10px;
}

.data-controls {
  padding-top: 20px;
  border-top: 1px solid #f0f2f5;
}

.data-controls .el-row {
  margin-bottom: 0;
}

/* ==================== 加载状态 ==================== */
.loading-container {
  padding: 60px 40px;
  background: white;
  border-radius: 16px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.08);
  margin-bottom: 20px;
}

/* ==================== 主内容区域 ==================== */
.analysis-content {
  opacity: 0;
  animation: fadeIn 0.6s ease-out forwards;
  animation-delay: 0.1s;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* ==================== 性能图表区域 ==================== */
.performance-charts {
  background: white;
  padding: 25px;
  border-radius: 16px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.08);
  border: 1px solid rgba(232, 237, 250, 0.6);
  min-height: 460px;
  transition: all 0.3s ease;
}

.performance-charts:hover {
  box-shadow: 0 12px 48px rgba(0, 0, 0, 0.12);
}

.performance-charts ::v-deep(.el-tabs__header) {
  margin-bottom: 25px;
  border-bottom: 2px solid #f0f2f5;
}

.performance-charts ::v-deep(.el-tabs__item) {
  font-size: 15px;
  font-weight: 600;
  color: #606266;
  padding: 0 20px;
  height: 48px;
  line-height: 48px;
  transition: all 0.3s ease;
}

.performance-charts ::v-deep(.el-tabs__item:hover) {
  color: #409eff;
}

.performance-charts ::v-deep(.el-tabs__item.is-active) {
  color: #409eff;
}

.performance-charts ::v-deep(.el-tabs__active-bar) {
  background-color: #409eff;
  height: 3px;
  border-radius: 2px;
}

/* ==================== 图表容器 ==================== */
.performance-charts > div > div {
  border-radius: 12px;
  overflow: hidden;
}

/* ==================== 混淆矩阵 ==================== */
.confusion-matrix {
  padding: 40px 20px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 400px;
  background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
  border-radius: 12px;
}

.matrix-container {
  display: grid;
  grid-template-rows: auto 1fr 1fr;
  border: 2px solid #e2e8f0;
  border-radius: 12px;
  overflow: hidden;
  margin-bottom: 30px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.05);
  background: white;
  transition: all 0.3s ease;
}

.matrix-container:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 24px rgba(0, 0, 0, 0.08);
}

.matrix-header, .matrix-row {
  display: grid;
  grid-template-columns: 120px 120px 120px;
}

.header-cell, .row-header, .matrix-cell {
  padding: 20px;
  text-align: center;
  border: 1px solid #e2e8f0;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 600;
  font-size: 14px;
  transition: all 0.3s ease;
}

.header-cell {
  background: linear-gradient(135deg, #f8fafc 0%, #e2e8f0 100%);
  color: #2d3748;
  font-size: 15px;
  font-weight: 700;
}

.row-header {
  background: linear-gradient(135deg, #f8fafc 0%, #e2e8f0 100%);
  color: #2d3748;
  font-size: 15px;
  font-weight: 700;
}

.matrix-cell {
  font-weight: 700;
  font-size: 18px;
  color: #2d3748;
}

.tp {
  background: linear-gradient(135deg, #ebf8ff 0%, #bee3f8 100%);
  color: #2b6cb0;
}
.fp {
  background: linear-gradient(135deg, #fff5f5 0%, #fed7d7 100%);
  color: #c53030;
}
.fn {
  background: linear-gradient(135deg, #fffaf0 0%, #feebc8 100%);
  color: #ed8936;
}
.tn {
  background: linear-gradient(135deg, #f0fff4 0%, #c6f6d5 100%);
  color: #276749;
}

.matrix-metrics {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 20px;
  margin-top: 30px;
  width: 100%;
  max-width: 500px;
}

.metric {
  background: white;
  padding: 20px;
  border-radius: 12px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.05);
  border: 1px solid #e2e8f0;
  transition: all 0.3s ease;
  position: relative;
  overflow: hidden;
}

.metric::before {
  content: '';
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 4px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.metric:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 24px rgba(0, 0, 0, 0.08);
}

.metric .label {
  color: #718096;
  font-size: 14px;
  font-weight: 600;
}

.metric .value {
  color: #2d3748;
  font-weight: 700;
  font-size: 20px;
}

/* ==================== 模型性能区域 ==================== */
.model-performance {
  background: white;
  padding: 25px;
  border-radius: 16px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.08);
  border: 1px solid rgba(232, 237, 250, 0.6);
  margin-bottom: 20px;
  transition: all 0.3s ease;
}

.model-performance:hover {
  box-shadow: 0 12px 48px rgba(0, 0, 0, 0.12);
  transform: translateY(-2px);
}

.model-performance h4 {
  color: #2d3748;
  margin-bottom: 25px;
  border-bottom: 3px solid #667eea;
  padding-bottom: 12px;
  font-size: 20px;
  font-weight: 700;
  display: flex;
  align-items: center;
  gap: 10px;
}

.model-performance h4::before {
  content: '';
  display: block;
  width: 24px;
  height: 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 6px;
  mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M22 11.08V12a10 10 0 1 1-5.93-9.14'%3E%3C/path%3E%3Cpolyline points='22 4 12 14.01 9 11.01'%3E%3C/polyline%3E%3C/svg%3E");
  mask-size: 16px;
  mask-repeat: no-repeat;
  mask-position: center;
  -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M22 11.08V12a10 10 0 1 1-5.93-9.14'%3E%3C/path%3E%3Cpolyline points='22 4 12 14.01 9 11.01'%3E%3C/polyline%3E%3C/svg%3E");
  -webkit-mask-size: 16px;
  -webkit-mask-repeat: no-repeat;
  -webkit-mask-position: center;
}

.performance-metrics {
  margin-bottom: 20px;
}

.metric-item {
  margin-bottom: 20px;
  position: relative;
  padding-left: 8px;
}

.metric-item::before {
  content: '';
  position: absolute;
  left: 0;
  top: 4px;
  bottom: 4px;
  width: 3px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 2px;
  opacity: 0.6;
}

.metric-label {
  color: #718096;
  font-size: 13px;
  margin-bottom: 8px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.metric-value {
  color: #2d3748;
  font-weight: 700;
  font-size: 18px;
  margin-bottom: 10px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.model-performance ::v-deep(.el-progress) {
  margin-top: 8px;
}

.model-performance ::v-deep(.el-progress-bar) {
  padding-right: 0;
}

.model-info {
  margin-top: 25px;
  padding-top: 20px;
  border-top: 2px dashed #e2e8f0;
}

.info-item {
  display: flex;
  justify-content: space-between;
  margin-bottom: 12px;
  font-size: 14px;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px solid #f7fafc;
  transition: all 0.3s ease;
}

.info-item:hover {
  background: #f7fafc;
  padding: 8px 12px;
  border-radius: 8px;
  transform: translateX(4px);
}

.info-item .label {
  color: #718096;
  font-weight: 500;
}

.info-item .value {
  color: #2d3748;
  font-weight: 600;
  background: #edf2f7;
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 13px;
  min-width: 60px;
  text-align: center;
}

/* ==================== 重要特征区域 ==================== */
.top-features {
  background: white;
  padding: 25px;
  border-radius: 16px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.08);
  border: 1px solid rgba(232, 237, 250, 0.6);
  transition: all 0.3s ease;
}

.top-features:hover {
  box-shadow: 0 12px 48px rgba(0, 0, 0, 0.12);
  transform: translateY(-2px);
}

.top-features h4 {
  color: #2d3748;
  margin-bottom: 20px;
  border-bottom: 3px solid #667eea;
  padding-bottom: 12px;
  font-size: 20px;
  font-weight: 700;
  display: flex;
  align-items: center;
  gap: 10px;
}

.top-features h4::before {
  content: '';
  display: block;
  width: 24px;
  height: 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 6px;
  mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2'%3E%3C/path%3E%3Ccircle cx='9' cy='7' r='4'%3E%3C/circle%3E%3Cpath d='M23 21v-2a4 4 0 0 0-3-3.87'%3E%3C/path%3E%3Cpath d='M16 3.13a4 4 0 0 1 0 7.75'%3E%3C/path%3E%3C/svg%3E");
  mask-size: 16px;
  mask-repeat: no-repeat;
  mask-position: center;
  -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2'%3E%3C/path%3E%3Ccircle cx='9' cy='7' r='4'%3E%3C/circle%3E%3Cpath d='M23 21v-2a4 4 0 0 0-3-3.87'%3E%3C/path%3E%3Cpath d='M16 3.13a4 4 0 0 1 0 7.75'%3E%3C/path%3E%3C/svg%3E");
  -webkit-mask-size: 16px;
  -webkit-mask-repeat: no-repeat;
  -webkit-mask-position: center;
}

.top-features ::v-deep(.el-table) {
  border-radius: 12px;
  overflow: hidden;
  border: 1px solid #e2e8f0;
}

.top-features ::v-deep(.el-table__header) {
  background: linear-gradient(135deg, #f8fafc 0%, #e2e8f0 100%);
}

.top-features ::v-deep(.el-table__header th) {
  background: transparent;
  color: #2d3748;
  font-weight: 700;
  font-size: 13px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  border-bottom: 2px solid #cbd5e0;
}

.top-features ::v-deep(.el-table__row) {
  transition: all 0.3s ease;
}

.top-features ::v-deep(.el-table__row:hover) {
  background: #f7fafc;
  transform: scale(1.01);
}

.top-features ::v-deep(.el-table__cell) {
  padding: 12px 10px;
  border-bottom: 1px solid #edf2f7;
}

.importance-value {
  font-weight: 700;
  color: #667eea;
  font-size: 14px;
  background: #f0f4ff;
  padding: 4px 10px;
  border-radius: 20px;
  display: inline-block;
  min-width: 60px;
  text-align: center;
}

.features-actions {
  display: flex;
  justify-content: space-between;
  margin-top: 20px;
  padding-top: 20px;
  border-top: 2px dashed #e2e8f0;
}

.features-actions .el-button {
  flex: 1;
  margin: 0 5px;
  height: 36px;
  border-radius: 8px;
  font-weight: 600;
  transition: all 0.3s ease;
}

.features-actions .el-button:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
}

/* ==================== 数据表格区域 ==================== */
.data-table-section {
  background: white;
  padding: 25px;
  border-radius: 16px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.08);
  border: 1px solid rgba(232, 237, 250, 0.6);
  margin: 25px 0;
  transition: all 0.3s ease;
}

.data-table-section:hover {
  box-shadow: 0 12px 48px rgba(0, 0, 0, 0.12);
  transform: translateY(-2px);
}

.data-table-section h4 {
  color: #2d3748;
  margin-bottom: 20px;
  border-bottom: 3px solid #667eea;
  padding-bottom: 12px;
  font-size: 20px;
  font-weight: 700;
  display: flex;
  align-items: center;
  gap: 10px;
}

.data-table-section h4::before {
  content: '';
  display: block;
  width: 24px;
  height: 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 6px;
  mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z'%3E%3C/path%3E%3Cpolyline points='3.27 6.96 12 12.01 20.73 6.96'%3E%3C/polyline%3E%3Cline x1='12' y1='22.08' x2='12' y2='12'%3E%3C/line%3E%3C/svg%3E");
  mask-size: 16px;
  mask-repeat: no-repeat;
  mask-position: center;
  -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z'%3E%3C/path%3E%3Cpolyline points='3.27 6.96 12 12.01 20.73 6.96'%3E%3C/polyline%3E%3Cline x1='12' y1='22.08' x2='12' y2='12'%3E%3C/line%3E%3C/svg%3E");
  -webkit-mask-size: 16px;
  -webkit-mask-repeat: no-repeat;
  -webkit-mask-position: center;
}

.data-table-section ::v-deep(.el-table) {
  border-radius: 12px;
  overflow: hidden;
  border: 1px solid #e2e8f0;
}

.data-table-section ::v-deep(.el-table__header) {
  background: linear-gradient(135deg, #f8fafc 0%, #e2e8f0 100%);
}

.data-table-section ::v-deep(.el-table__header th) {
  background: transparent;
  color: #2d3748;
  font-weight: 700;
  font-size: 13px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  border-bottom: 2px solid #cbd5e0;
}

.data-table-section ::v-deep(.el-table__row) {
  transition: all 0.3s ease;
}

.data-table-section ::v-deep(.el-table__row:hover) {
  background: #f7fafc;
  transform: scale(1.005);
}

.data-table-section ::v-deep(.el-table__row--striped) {
  background: #fafcfe;
}

.data-table-section ::v-deep(.el-table__row--striped:hover) {
  background: #f1f7ff;
}

.data-table-section ::v-deep(.el-table__cell) {
  padding: 14px 12px;
  border-bottom: 1px solid #edf2f7;
  vertical-align: middle;
}

.data-table-section ::v-deep(.el-tag) {
  font-weight: 600;
  border: none;
  padding: 6px 12px;
  border-radius: 20px;
  font-size: 12px;
  min-width: 70px;
  text-align: center;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.08);
}

.data-table-section ::v-deep(.el-progress) {
  display: inline-block;
  width: 80px;
  vertical-align: middle;
}

.table-footer {
  margin-top: 25px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 20px;
  border-top: 2px dashed #e2e8f0;
}

.table-footer ::v-deep(.el-pagination) {
  padding: 0;
}

.table-footer ::v-deep(.el-pagination__total) {
  color: #718096;
  font-weight: 500;
}

.table-footer ::v-deep(.el-pagination__jump) {
  color: #718096;
}

.table-footer ::v-deep(.el-pager li) {
  background: transparent;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  margin: 0 4px;
  min-width: 36px;
  height: 36px;
  line-height: 34px;
  transition: all 0.3s ease;
}

.table-footer ::v-deep(.el-pager li:hover) {
  color: #409eff;
  border-color: #409eff;
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.2);
}

.table-footer ::v-deep(.el-pager li.active) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-color: transparent;
  color: white;
  font-weight: 700;
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
}

.table-footer ::v-deep(.el-pagination__sizes) {
  margin-right: 20px;
}

.table-footer ::v-deep(.el-select) {
  width: 100px;
}

.table-footer ::v-deep(.el-input__inner) {
  border-radius: 8px;
  border: 1px solid #e2e8f0;
  transition: all 0.3s ease;
}

.table-footer ::v-deep(.el-input__inner:hover) {
  border-color: #409eff;
}

.table-footer ::v-deep(.el-input__inner:focus) {
  border-color: #409eff;
  box-shadow: 0 0 0 3px rgba(64, 158, 255, 0.1);
}

/* ==================== 预测区域 ==================== */
.prediction-section {
  background: white;
  padding: 25px;
  border-radius: 16px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.08);
  border: 1px solid rgba(232, 237, 250, 0.6);
  margin-top: 25px;
  transition: all 0.3s ease;
}

.prediction-section:hover {
  box-shadow: 0 12px 48px rgba(0, 0, 0, 0.12);
  transform: translateY(-2px);
}

.prediction-section h4 {
  color: #2d3748;
  margin-bottom: 25px;
  border-bottom: 3px solid #667eea;
  padding-bottom: 12px;
  font-size: 20px;
  font-weight: 700;
  display: flex;
  align-items: center;
  gap: 10px;
}

.prediction-section h4::before {
  content: '';
  display: block;
  width: 24px;
  height: 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 6px;
  mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='10'%3E%3C/circle%3E%3Cline x1='2' y1='12' x2='22' y2='12'%3E%3C/line%3E%3Cpath d='M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z'%3E%3C/path%3E%3C/svg%3E");
  mask-size: 16px;
  mask-repeat: no-repeat;
  mask-position: center;
  -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='10'%3E%3C/circle%3E%3Cline x1='2' y1='12' x2='22' y2='12'%3E%3C/line%3E%3Cpath d='M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z'%3E%3C/path%3E%3C/svg%3E");
  -webkit-mask-size: 16px;
  -webkit-mask-repeat: no-repeat;
  -webkit-mask-position: center;
}

/* 特征输入区域 */
.feature-inputs {
  max-height: 600px;
  overflow-y: auto;
  padding-right: 10px;
}

.feature-inputs::-webkit-scrollbar {
  width: 6px;
}

.feature-inputs::-webkit-scrollbar-track {
  background: #f1f5f9;
  border-radius: 3px;
}

.feature-inputs::-webkit-scrollbar-thumb {
  background: #cbd5e0;
  border-radius: 3px;
}

.feature-inputs::-webkit-scrollbar-thumb:hover {
  background: #a0aec0;
}

.feature-input {
  margin-bottom: 25px;
  padding: 20px;
  border: 2px solid #e2e8f0;
  border-radius: 16px;
  background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
  transition: all 0.3s ease;
  position: relative;
  overflow: hidden;
}

.feature-input:hover {
  border-color: #667eea;
  transform: translateY(-2px);
  box-shadow: 0 8px 32px rgba(102, 126, 234, 0.15);
}

.feature-input::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 4px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  opacity: 0.8;
}

.feature-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.feature-label {
  font-weight: 700;
  color: #2d3748;
  font-size: 18px;
  display: flex;
  align-items: center;
  gap: 10px;
}

.feature-label::before {
  content: '';
  display: block;
  width: 8px;
  height: 8px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 50%;
}

.feature-details {
  display: flex;
  gap: 15px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}

.detail-item {
  background: white;
  padding: 6px 16px;
  border-radius: 20px;
  font-size: 12px;
  color: #718096;
  font-weight: 600;
  border: 1px solid #e2e8f0;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.05);
  transition: all 0.3s ease;
}

.detail-item:hover {
  background: #667eea;
  color: white;
  border-color: #667eea;
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.2);
}

.slider-container {
  margin-top: 10px;
}

.feature-input ::v-deep(.el-slider) {
  margin-top: 10px;
}

.feature-input ::v-deep(.el-slider__runway) {
  height: 8px;
  background: #e2e8f0;
  border-radius: 4px;
}

.feature-input ::v-deep(.el-slider__bar) {
  height: 8px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 4px;
}

.feature-input ::v-deep(.el-slider__button) {
  width: 20px;
  height: 20px;
  border: 3px solid white;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.4);
  transition: all 0.3s ease;
}

.feature-input ::v-deep(.el-slider__button:hover) {
  transform: scale(1.2);
  box-shadow: 0 4px 16px rgba(102, 126, 234, 0.6);
}

.feature-input ::v-deep(.el-slider__stop) {
  height: 8px;
  width: 4px;
  background: white;
  border-radius: 2px;
}

.abundance-info {
  display: flex;
  justify-content: space-between;
  margin-top: 15px;
  font-size: 14px;
  color: #718096;
  font-weight: 600;
  padding: 10px 0;
  border-top: 1px dashed #e2e8f0;
}

.trend {
  display: flex;
  align-items: center;
  gap: 8px;
}

.empty-features {
  text-align: center;
  padding: 60px 40px;
  border: 2px dashed #cbd5e0;
  border-radius: 16px;
  background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
  transition: all 0.3s ease;
}

.empty-features:hover {
  border-color: #667eea;
  background: linear-gradient(135deg, #f0f4ff 0%, #e6edff 100%);
  transform: translateY(-2px);
  box-shadow: 0 8px 32px rgba(102, 126, 234, 0.1);
}

.empty-features ::v-deep(.el-empty__description) {
  color: #718096;
  font-weight: 600;
  margin-bottom: 20px;
}

.empty-features ::v-deep(.el-button) {
  border-radius: 8px;
  padding: 12px 30px;
  font-weight: 600;
  transition: all 0.3s ease;
}

.empty-features ::v-deep(.el-button:hover) {
  transform: translateY(-2px);
  box-shadow: 0 8px 25px rgba(64, 158, 255, 0.3);
}

/* 预测结果区域 */
.prediction-result {
  position: sticky;
  top: 20px;
}

.result-card {
  padding: 40px 30px;
  border-radius: 20px;
  color: white;
  box-shadow: 0 16px 48px rgba(0, 0, 0, 0.2);
  text-align: center;
  position: relative;
  overflow: hidden;
  transition: all 0.3s ease;
  animation: pulse 2s infinite;
}

@keyframes pulse {
  0% {
    box-shadow: 0 16px 48px rgba(0, 0, 0, 0.2);
  }
  50% {
    box-shadow: 0 16px 48px rgba(0, 0, 0, 0.3);
  }
  100% {
    box-shadow: 0 16px 48px rgba(0, 0, 0, 0.2);
  }
}

.result-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  animation: none;
}

.result-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: radial-gradient(circle at 30% 30%, rgba(255, 255, 255, 0.1) 0%, transparent 70%);
  pointer-events: none;
}

.result-card.high-risk {
  background: linear-gradient(135deg, #f56565 0%, #c53030 100%);
}

.result-card.medium-risk {
  background: linear-gradient(135deg, #ed8936 0%, #dd6b20 100%);
}

.result-card.low-risk {
  background: linear-gradient(135deg, #48bb78 0%, #38a169 100%);
}

.result-card.unknown {
  background: linear-gradient(135deg, #a0aec0 0%, #718096 100%);
}

.result-title {
  font-size: 18px;
  margin-bottom: 20px;
  opacity: 0.9;
  font-weight: 600;
  letter-spacing: 1px;
  text-transform: uppercase;
  position: relative;
  z-index: 1;
}

.result-probability {
  font-size: 48px;
  font-weight: 900;
  margin-bottom: 10px;
  text-shadow: 0 4px 8px rgba(0, 0, 0, 0.2);
  position: relative;
  z-index: 1;
  letter-spacing: 2px;
}

.result-label {
  font-size: 24px;
  font-weight: 800;
  margin-bottom: 20px;
  text-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
  position: relative;
  z-index: 1;
}

.result-confidence {
  font-size: 16px;
  opacity: 0.9;
  margin-bottom: 25px;
  font-weight: 500;
  position: relative;
  z-index: 1;
}

.result-details {
  margin-top: 25px;
  padding-top: 25px;
  border-top: 1px solid rgba(255, 255, 255, 0.3);
  font-size: 14px;
  position: relative;
  z-index: 1;
}

.detail-item {
  display: flex;
  justify-content: space-between;
  margin-bottom: 10px;
  align-items: center;
}

.detail-item:last-child {
  margin-bottom: 0;
}

.detail-item .label {
  opacity: 0.8;
  font-weight: 500;
}

.detail-item .value {
  font-weight: 700;
  background: rgba(255, 255, 255, 0.1);
  padding: 4px 12px;
  border-radius: 20px;
  min-width: 70px;
  text-align: center;
  backdrop-filter: blur(10px);
}

.prediction-actions {
  margin-top: 25px;
}

.prediction-actions .el-button {
  width: 100%;
  margin-top: 15px;
  height: 48px;
  border-radius: 12px;
  font-size: 15px;
  font-weight: 700;
  letter-spacing: 0.5px;
  transition: all 0.3s ease;
  position: relative;
  overflow: hidden;
}

.prediction-actions .el-button::before {
  content: '';
  position: absolute;
  top: 0;
  left: -100%;
  width: 100%;
  height: 100%;
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.2), transparent);
  transition: left 0.5s ease;
}

.prediction-actions .el-button:hover::before {
  left: 100%;
}

.prediction-actions .el-button:hover {
  transform: translateY(-3px);
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.2);
}

.prediction-actions .el-button:active {
  transform: translateY(-1px);
}

/* ==================== 微生物详情对话框 ==================== */
.microorganism-detail {
  padding: 10px;
}

.microorganism-detail ::v-deep(.el-descriptions) {
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
}

.microorganism-detail ::v-deep(.el-descriptions__header) {
  padding: 20px;
  background: linear-gradient(135deg, #f8fafc 0%, #e2e8f0 100%);
}

.microorganism-detail ::v-deep(.el-descriptions__title) {
  color: #2d3748;
  font-weight: 700;
  font-size: 18px;
}

.microorganism-detail ::v-deep(.el-descriptions__label) {
  background: #f7fafc;
  color: #4a5568;
  font-weight: 600;
  width: 140px;
}

.microorganism-detail ::v-deep(.el-descriptions__content) {
  background: white;
  color: #2d3748;
  font-weight: 500;
}

.microorganism-detail ::v-deep(.el-tag) {
  border: none;
  font-weight: 600;
  padding: 6px 16px;
  border-radius: 20px;
  min-width: 80px;
  text-align: center;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.microorganism-detail ::v-deep(.el-link) {
  font-weight: 600;
}

/* ==================== 响应式设计 ==================== */
@media (max-width: 1200px) {
  .analysis-header h3 {
    font-size: 28px;
  }

  .matrix-header, .matrix-row {
    grid-template-columns: 100px 100px 100px;
  }

  .header-cell, .row-header, .matrix-cell {
    padding: 15px;
    font-size: 13px;
  }

  .matrix-cell {
    font-size: 16px;
  }
}

@media (max-width: 992px) {
  .el-col {
    margin-bottom: 20px;
  }

  .performance-charts {
    margin-bottom: 20px;
  }

  .analysis-header {
    padding: 25px 15px;
  }

  .analysis-header h3 {
    font-size: 24px;
  }

  .matrix-metrics {
    grid-template-columns: 1fr;
    gap: 15px;
  }

  .feature-details {
    flex-direction: column;
    gap: 10px;
  }
}

@media (max-width: 768px) {
  .classification-analysis {
    padding: 15px;
  }

  .analysis-header {
    padding: 20px 15px;
    border-radius: 12px;
  }

  .analysis-header h3 {
    font-size: 22px;
  }

  .model-controls,
  .performance-charts,
  .model-performance,
  .top-features,
  .data-table-section,
  .prediction-section {
    padding: 20px;
    border-radius: 12px;
  }

  .database-status {
    flex-direction: column;
    gap: 15px;
  }

  .matrix-header, .matrix-row {
    grid-template-columns: 80px 80px 80px;
  }

  .header-cell, .row-header, .matrix-cell {
    padding: 12px;
    font-size: 12px;
  }

  .matrix-cell {
    font-size: 14px;
  }

  .prediction-result {
    position: static;
    margin-top: 20px;
  }
}

@media (max-width: 576px) {
  .analysis-header h3 {
    font-size: 20px;
  }

  .analysis-header p {
    font-size: 14px;
  }

  .model-controls .el-col {
    margin-bottom: 15px;
  }

  .data-controls .el-col {
    margin-bottom: 15px;
  }

  .matrix-header, .matrix-row {
    grid-template-columns: 70px 70px 70px;
  }

  .header-cell, .row-header, .matrix-cell {
    padding: 10px 8px;
    font-size: 11px;
  }

  .matrix-cell {
    font-size: 13px;
  }

  .metric {
    padding: 15px;
  }

  .metric .value {
    font-size: 18px;
  }

  .result-probability {
    font-size: 36px;
  }

  .result-label {
    font-size: 20px;
  }
}

/* ==================== 自定义滚动条 ==================== */
::-webkit-scrollbar {
  width: 8px;
  height: 8px;
}

::-webkit-scrollbar-track {
  background: #f1f5f9;
  border-radius: 4px;
}

::-webkit-scrollbar-thumb {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 4px;
  transition: all 0.3s ease;
}

::-webkit-scrollbar-thumb:hover {
  background: linear-gradient(135deg, #764ba2 0%, #667eea 100%);
}

/* ==================== 动画效果 ==================== */
@keyframes slideInUp {
  from {
    opacity: 0;
    transform: translateY(30px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes slideInLeft {
  from {
    opacity: 0;
    transform: translateX(-30px);
  }
  to {
    opacity: 1;
    transform: translateX(0);
  }
}

@keyframes slideInRight {
  from {
    opacity: 0;
    transform: translateX(30px);
  }
  to {
    opacity: 1;
    transform: translateX(0);
  }
}

.model-performance {
  animation: slideInLeft 0.5s ease-out forwards;
}

.top-features {
  animation: slideInRight 0.5s ease-out forwards;
  animation-delay: 0.1s;
}

.data-table-section {
  animation: slideInUp 0.6s ease-out forwards;
  animation-delay: 0.2s;
}

.prediction-section {
  animation: slideInUp 0.7s ease-out forwards;
  animation-delay: 0.3s;
}

/* ==================== 悬停效果 ==================== */
.el-button,
.el-select,
.el-input,
.el-tag,
.el-progress {
  transition: all 0.3s ease;
}

.el-button:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
}

.el-button:active {
  transform: translateY(0);
}

.el-tag:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

/* ==================== 工具类 ==================== */
.text-gradient {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.box-shadow-soft {
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
}

.box-shadow-medium {
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.12);
}

.box-shadow-strong {
  box-shadow: 0 12px 48px rgba(0, 0, 0, 0.16);
}

.gradient-purple {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.gradient-blue {
  background: linear-gradient(135deg, #4299e1 0%, #3182ce 100%);
}

.gradient-green {
  background: linear-gradient(135deg, #48bb78 0%, #38a169 100%);
}

.gradient-red {
  background: linear-gradient(135deg, #f56565 0%, #c53030 100%);
}

/* ==================== 状态指示器 ==================== */
.status-indicator {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 8px;
  vertical-align: middle;
}

.status-indicator.connected {
  background: #48bb78;
  box-shadow: 0 0 0 2px rgba(72, 187, 120, 0.3);
}

.status-indicator.disconnected {
  background: #f56565;
  box-shadow: 0 0 0 2px rgba(245, 101, 101, 0.3);
}

.status-indicator.checking {
  background: #ed8936;
  box-shadow: 0 0 0 2px rgba(237, 137, 54, 0.3);
  animation: pulse 1.5s infinite;
}

/* ==================== 加载动画 ==================== */
@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}

.loading-spinner {
  display: inline-block;
  width: 20px;
  height: 20px;
  border: 3px solid rgba(102, 126, 234, 0.3);
  border-top-color: #667eea;
  border-radius: 50%;
  animation: spin 1s linear infinite;
  vertical-align: middle;
  margin-right: 8px;
}

/* ==================== 工具提示增强 ==================== */
.el-tooltip__popper {
  background: linear-gradient(135deg, #2d3748 0%, #4a5568 100%) !important;
  color: white !important;
  border: none !important;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.2) !important;
  border-radius: 8px !important;
  padding: 12px 16px !important;
  font-size: 13px !important;
  font-weight: 500 !important;
}

.el-tooltip__popper .popper__arrow {
  border-color: #2d3748 transparent transparent transparent !important;
}

/* ==================== 分割线效果 ==================== */
.divider {
  height: 1px;
  background: linear-gradient(to right, transparent, #e2e8f0, transparent);
  margin: 25px 0;
}

.divider-dashed {
  height: 1px;
  background: repeating-linear-gradient(to right, #e2e8f0, #e2e8f0 4px, transparent 4px, transparent 8px);
  margin: 25px 0;
}

/* ==================== 卡片悬浮效果 ==================== */
.hover-lift {
  transition: all 0.3s ease;
}

.hover-lift:hover {
  transform: translateY(-5px);
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.15);
}

/* ==================== 发光效果 ==================== */
.glow-effect {
  position: relative;
}

.glow-effect::after {
  content: '';
  position: absolute;
  top: -2px;
  left: -2px;
  right: -2px;
  bottom: -2px;
  background: linear-gradient(135deg, #667eea, #764ba2, #667eea);
  border-radius: inherit;
  z-index: -1;
  opacity: 0;
  transition: opacity 0.3s ease;
}

.glow-effect:hover::after {
  opacity: 0.6;
  filter: blur(10px);
}

/* ==================== 响应式字体 ==================== */
@media (max-width: 768px) {
  h1, h2, h3, h4 {
    line-height: 1.3;
  }

  .analysis-header h3 {
    font-size: 22px;
  }

  .metric-value {
    font-size: 16px;
  }

  .result-probability {
    font-size: 36px;
  }
}

@media (max-width: 480px) {
  .analysis-header h3 {
    font-size: 20px;
  }

  .metric-value {
    font-size: 15px;
  }

  .result-probability {
    font-size: 32px;
  }
}
</style>
