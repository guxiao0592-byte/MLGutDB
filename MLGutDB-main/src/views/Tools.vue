<template>
  <div class="tools-page">
    <Header />
    <div class="main-content">
      <!-- 页面头部 -->
      <div class="page-header">
        <div class="container">
          <h1 class="page-title">计算分析平台</h1>
          <p class="page-subtitle">专业的阿尔茨海默病肠道微生物数据分析与探索工具</p>
        </div>
      </div>

      <div class="tools-section">
        <div class="container">
          <div class="tools-category rag-category">
            <h2 class="category-title">知识图谱智能问答</h2>
            <p class="category-description">接入 project-graph 的 GraphRAG，可直接基于知识图谱证据进行提问</p>
            <div class="rag-panel">
              <div class="rag-panel-main">
                <div class="rag-toolbar">
                  <div class="rag-status" :class="{ online: ragHealth.online, offline: !ragHealth.online }">
                    <i class="mdi" :class="ragHealth.online ? 'mdi-check-decagram' : 'mdi-alert-circle-outline'"></i>
                    <span>{{ ragHealth.statusText }}</span>
                  </div>
                  <div class="rag-switch">
                    <span>调用外部大模型</span>
                    <el-switch v-model="ragForm.useLlm" />
                  </div>
                </div>

                <el-input
                  v-model.trim="ragForm.question"
                  type="textarea"
                  :rows="5"
                  resize="none"
                  placeholder="例如：Bacteroides fragilis 是否可能通过代谢物或炎症通路促进阿尔茨海默病？"
                />

                <div class="rag-actions">
                  <el-button type="primary" :loading="ragLoading" @click="submitRagQuestion">
                    开始问答
                  </el-button>
                  <el-button plain @click="fillExampleQuestion(ragExamples[0])">
                    使用示例
                  </el-button>
                  <span class="rag-helper-text">若未配置 LLM，将自动返回图谱证据摘要。</span>
                </div>

                <div class="rag-examples">
                  <button
                    v-for="example in ragExamples"
                    :key="example"
                    type="button"
                    class="example-chip"
                    @click="fillExampleQuestion(example)"
                  >
                    {{ example }}
                  </button>
                </div>

                <div v-if="ragResult" class="rag-result">
                  <div class="result-header">
                    <h3>问答结果</h3>
                    <span class="result-badge">{{ ragResult.llm_used ? 'LLM 已调用' : '图谱摘要模式' }}</span>
                  </div>

                  <div class="answer-card">
                    <p
                      v-for="(line, index) in ragAnswerLines"
                      :key="`answer-${index}`"
                      class="answer-line"
                    >
                      {{ line }}
                    </p>
                  </div>

                  <div class="result-meta">
                    <div class="meta-block">
                      <span class="meta-label">命中实体</span>
                      <div class="meta-tags">
                        <span
                          v-for="item in ragSelectedTargets"
                          :key="`${item.entity_type}-${item.name}`"
                          class="meta-tag"
                        >
                          {{ formatTargetLabel(item) }}
                        </span>
                        <span v-if="!ragSelectedTargets.length" class="meta-empty">暂无命中</span>
                      </div>
                    </div>

                    <div v-if="ragAdviceSummaries.length" class="meta-block">
                      <span class="meta-label">证据摘要</span>
                      <div class="advice-list">
                        <div
                          v-for="(summary, index) in ragAdviceSummaries"
                          :key="`advice-${index}`"
                          class="advice-item"
                        >
                          {{ summary }}
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- 快速分析工具 -->
          <div class="tools-category">
            <h2 class="category-title">快速分析工具</h2>
            <p class="category-description">一键式分析工具，快速获取洞察</p>
            <div class="tools-grid">
              <div class="tool-card" @click="openQuickAnalysis('abundance')">
                <div class="tool-icon">
                  <i class="mdi mdi-chart-bar"></i>
                </div>
                <h3>丰度分析</h3>
                <p>快速查看微生物丰度分布和变化趋势</p>
                <div class="tool-stats">
                  <div class="stat">
                    <span class="stat-value">{{ quickStats.abundanceChanged }}</span>
                    <span class="stat-label">丰度变化</span>
                  </div>
                </div>
              </div>

              <div class="tool-card" @click="openQuickAnalysis('correlation')">
                <div class="tool-icon">
                  <i class="mdi mdi-chart-scatter-plot"></i>
                </div>
                <h3>相关性探索</h3>
                <p>探索微生物与临床指标的相关关系</p>
                <div class="tool-stats">
                  <div class="stat">
                    <span class="stat-value">{{ quickStats.significantCorr }}</span>
                    <span class="stat-label">显著相关</span>
                  </div>
                </div>
              </div>

              <div class="tool-card" @click="openQuickAnalysis('pathway')">
                <div class="tool-icon">
                  <i class="mdi mdi-chart-bubble"></i>
                </div>
                <h3>代谢通路</h3>
                <p>分析关键代谢通路和功能富集</p>
                <div class="tool-stats">
                  <div class="stat">
                    <span class="stat-value">{{ quickStats.pathways }}</span>
                    <span class="stat-label">代谢通路</span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- 高级分析工具 -->
          <div class="tools-category">
            <h2 class="category-title">高级分析工具</h2>
            <p class="category-description">专业的统计分析工具</p>
            <div class="tools-grid">


              <div class="tool-card advanced" @click="openAdvancedAnalysis('enrichment')">
                <div class="tool-icon">
                  <i class="mdi mdi-chart-timeline"></i>
                </div>
                <h3>富集分析</h3>
                <p>基于标准化机制主题的富集分析</p>
                <div class="tool-features">
                  <span>Fisher检验</span>
                  <span>FDR校正</span>
                  <span>可视化</span>
                </div>
                <div class="tool-action">
                  <button class="analysis-btn">开始分析</button>
                </div>
              </div>

              <div class="tool-card advanced" @click="openAdvancedAnalysis('network')">
                <div class="tool-icon">
                  <i class="mdi mdi-graphql"></i>
                </div>
                <h3>网络分析</h3>
                <p>构建机制相似性与证据强度加权网络</p>
                <div class="tool-features">
                  <span>机制相似度</span>
                  <span>模块检测</span>
                  <span>可视化</span>
                </div>
                <div class="tool-action">
                  <button class="analysis-btn">开始分析</button>
                </div>
              </div>
            </div>
          </div>

          <!-- 机器学习工具 -->
          <div class="tools-category">
            <h2 class="category-title">机器学习模型</h2>
            <p class="category-description">基于数据库全量微生物画像的分类与预测工具</p>
            <div class="tools-grid">
              <div class="tool-card ml" @click="openMLAnalysis('classification')">
                <div class="tool-icon">
                  <i class="mdi mdi-brain"></i>
                </div>
                <h3>疾病分类</h3>
                <p>基于全库微生物特征的 AD 相关风险签名分类</p>
                <div class="model-performance">
                  <div class="performance-item">
                    <span class="performance-label">准确率</span>
                    <span class="performance-value">{{ classificationPreview.accuracyText }}</span>
                  </div>
                  <div class="performance-item">
                    <span class="performance-label">AUC</span>
                    <span class="performance-value">{{ classificationPreview.aucText }}</span>
                  </div>
                </div>
                <div class="tool-action">
                  <button class="ml-btn">运行模型</button>
                </div>
              </div>

              <div class="tool-card ml" @click="openMLAnalysis('clustering')">
                <div class="tool-icon">
                  <i class="mdi mdi-chart-tree"></i>
                </div>
                <h3>聚类分析</h3>
                <p>发现阿尔茨海默病相关微生物特征亚型</p>
                <div class="model-performance">
                  <div class="performance-item">
                    <span class="performance-label">轮廓系数</span>
                    <span class="performance-value">{{ clusteringPreview.silhouetteText }}</span>
                  </div>
                  <div class="performance-item">
                    <span class="performance-label">亚型数</span>
                    <span class="performance-value">{{ clusteringPreview.clusterCountText }}</span>
                  </div>
                </div>
                <div class="tool-action">
                  <button class="ml-btn">运行模型</button>
                </div>
              </div>
            </div>
          </div>

          <!-- 数据探索工具 -->
          <div class="tools-category">
            <h2 class="category-title">数据探索</h2>
            <p class="category-description">交互式数据探索和可视化</p>
            <div class="exploration-tools">

              <div class="exploration-card" @click="openDataExplorer('custom')">
                <div class="exploration-content">
                  <h3>自定义分析</h3>
                  <p>上传自有样本数据进行预处理与探索性分析</p>
                  <ul class="feature-list">
                    <li>支持多种数据格式</li>
                    <li>个性化报告生成</li>
                    <li>批量分析功能</li>
                  </ul>
                </div>
                <div class="exploration-action">
                  <button class="upload-btn" @click.stop="handleFileUpload">
                    <i class="mdi mdi-cloud-upload"></i>
                    <span>上传数据文件</span>
                    <div class="upload-hint">支持 CSV, Excel</div>
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>


    <!--分析对话框 - 修复组件渲染 -->
    <el-dialog
        :title="currentAnalysis.title"
        :visible.sync="analysisDialogVisible"
        width="90%"
        top="2vh"
        @closed="handleDialogClosed"
        custom-class="analysis-dialog"
    >
      <div class="analysis-content-wrapper">
        <div v-if="isLoading" class="loading-container">
          <el-skeleton :rows="10" animated />
        </div>
        <div v-else-if="currentAnalysis.component" class="analysis-component-container">
          <!-- 使用动态组件，传递必要的属性 -->
          <component
              :is="currentAnalysis.component"
              :key="currentAnalysis.type + Date.now()"
          />
        </div>
        <div v-else class="no-component">
          <el-empty description="分析组件加载失败，请重试">
            <el-button type="primary" @click="retryLoadComponent">重试加载</el-button>
          </el-empty>
        </div>
      </div>
    </el-dialog>
  </div>

</template>

<script>
import { ragApi } from '@/api/rag'

// 使用异步导入避免循环依赖
const Header = () => import('@/components/Header.vue')
const Footer = () => import('@/components/Footer.vue')

export default {
  name: 'Tools',
  components: {
    Header,
    Footer
  },
  data() {
    return {
      quickStats: {
        abundanceChanged: 0,
        significantCorr: 0,
        pathways: 0
      },
      classificationPreview: {
        accuracyText: '--',
        aucText: '--'
      },
      clusteringPreview: {
        silhouetteText: '--',
        clusterCountText: '--'
      },
      ragForm: {
        question: '',
        useLlm: true
      },
      ragExamples: [
        'Bacteroides fragilis 和阿尔茨海默病之间可能是什么关系？',
        '哪些微生物可能通过 LPC 和 ferroptosis 影响阿尔茨海默病？',
        'butyrate 相关代谢物对应的关键微生物有哪些？'
      ],
      ragLoading: false,
      ragResult: null,
      ragHealth: {
        online: false,
        statusText: '正在检查 RAG 服务状态...'
      },
      analysisDialogVisible: false,
      currentAnalysis: {
        type: '',
        title: '',
        component: null
      },
      isLoading: false,
      componentLoadAttempts: 0
    }
  },
  computed: {
    ragAnswerLines() {
      const answer = this.ragResult?.answer || ''
      return answer
        .split('\n')
        .map(line => line.trim())
        .filter(Boolean)
    },

    ragSelectedTargets() {
      return Array.isArray(this.ragResult?.selected_targets) ? this.ragResult.selected_targets : []
    },

    ragAdviceSummaries() {
      const adviceResults = Array.isArray(this.ragResult?.advice_results) ? this.ragResult.advice_results : []
      return adviceResults
        .map(item => item?.summary?.summary_text)
        .filter(Boolean)
    }
  },
  methods: {
    async loadQuickStats() {
      try {
        const { curationApi } = await import('@/api/curation')
        const response = await curationApi.getSummary()
        if (response.success) {
          const data = response.data
          this.quickStats.abundanceChanged = data.total_records || 0
          this.quickStats.significantCorr = data.high_confidence_names || 0
          this.quickStats.pathways = data.strict_food_intersection_names || 0
          const classificationMetrics = data.analysis_preview?.classification?.metrics || {}
          const clusteringResults = data.analysis_preview?.clustering?.results || {}
          this.classificationPreview = {
            accuracyText: this.formatPercent(classificationMetrics.accuracy),
            aucText: this.formatDecimal(classificationMetrics.auc)
          }
          this.clusteringPreview = {
            silhouetteText: this.formatDecimal(clusteringResults.silhouetteScore),
            clusterCountText: this.formatInteger(clusteringResults.clusterCount)
          }
        }
      } catch (error) {
        console.error('加载快速统计失败:', error)
      }
    },

    async loadRagHealth() {
      try {
        const response = await ragApi.getHealth()
        const data = response.data || {}
        const neo4jOnline = Boolean(data.neo4j)
        this.ragHealth = {
          online: neo4jOnline,
          statusText: neo4jOnline
            ? `RAG 服务在线，Neo4j 已连接${data.llm_available ? '，LLM 可用' : '，当前使用图谱摘要兜底'}`
            : 'RAG 服务可访问，但 Neo4j 未连通'
        }
      } catch (error) {
        this.ragHealth = {
          online: false,
          statusText: 'RAG 服务暂不可用，请检查后端或 Neo4j 配置'
        }
      }
    },

    fillExampleQuestion(question) {
      this.ragForm.question = question
    },

    formatTargetLabel(target) {
      const typeMap = {
        microorganism: '微生物',
        pathway: '通路',
        metabolite: '代谢物'
      }
      return `${typeMap[target.entity_type] || target.entity_type}: ${target.name}`
    },

    async submitRagQuestion() {
      if (!this.ragForm.question) {
        this.$message.warning('请输入问题后再提交')
        return
      }

      this.ragLoading = true
      try {
        const response = await ragApi.askQuestion({
          question: this.ragForm.question,
          use_llm: this.ragForm.useLlm
        })
        this.ragResult = response.data || null
        if (!this.ragResult?.ok) {
          throw new Error(this.ragResult?.message || 'RAG 问答失败')
        }
      } catch (error) {
        console.error('RAG 问答失败:', error)
      } finally {
        this.ragLoading = false
      }
    },

    formatPercent(value) {
      return Number.isFinite(Number(value)) ? `${(Number(value) * 100).toFixed(1)}%` : '--'
    },

    formatDecimal(value) {
      return Number.isFinite(Number(value)) ? Number(value).toFixed(3) : '--'
    },

    formatInteger(value) {
      return Number.isFinite(Number(value)) ? `${Math.round(Number(value))}` : '--'
    },

    async  openQuickAnalysis(type) {
      console.log('点击分析工具:', type)

      // 设置加载状态
      this.isLoading = true
      this.analysisDialogVisible = true
      this.componentLoadAttempts = 0

      // 跳转到相应页面
      if (type === 'abundance') {
        this.$router.push({ name: 'AbundanceAnalysis' })  // 跳转到丰度分析页面
      } else if (type === 'correlation') {
        this.$router.push({ name: 'CorrelationAnalysis' })  // 跳转到相关性探索页面
      } else if (type === 'pathway') {
        this.$router.push({ name: 'PathwayAnalysis' })  // 跳转到代谢通路分析页面
      } else {
        this.$message.info('该功能尚未开发...')
        this.isLoading = false
        this.analysisDialogVisible = false
      }
    },

    async loadAnalysisComponent(type) {
      try {
        this.componentLoadAttempts++
        console.log(`第 ${this.componentLoadAttempts} 次尝试加载组件:`, type)

        let componentModule = null

        if (type === 'abundance') {
          componentModule = await import('@/components/analysis/AbundanceAnalysis.vue')
        } else if (type === 'correlation') {
          componentModule = await import('@/components/analysis/CorrelationAnalysis.vue')
        } else if (type === 'pathway') {
          this.$message.info('代谢通路分析功能开发中...')
          this.analysisDialogVisible = false
          this.isLoading = false
          return
        }

        if (componentModule && componentModule.default) {
          console.log('组件模块加载成功:', componentModule)
          this.currentAnalysis.component = componentModule.default
          console.log('组件已设置到 currentAnalysis.component')

          // 确保组件渲染
          this.$nextTick(() => {
            console.log('nextTick 执行，组件应该渲染了')
            // 强制更新
            this.$forceUpdate()
          })
        } else {
          throw new Error('组件模块格式不正确')
        }
      } catch (error) {
        console.error('加载分析组件失败:', error)
        console.error('错误堆栈:', error.stack)

        if (this.componentLoadAttempts < 3) {
          console.log(`重试加载组件，尝试次数: ${this.componentLoadAttempts}`)
          setTimeout(() => {
            this.loadAnalysisComponent(type)
          }, 1000)
        } else {
          this.$message.error(`加载分析工具失败: ${error.message}`)
        }
      } finally {
        this.isLoading = false
      }
    },

    retryLoadComponent() {
      if (this.currentAnalysis.type) {
        this.loadAnalysisComponent(this.currentAnalysis.type)
      }
    },

    // 高级分析工具跳转
    async openAdvancedAnalysis(type) {
      console.log('点击高级分析工具:', type)

      // 跳转到相应页面
      if (type === 'enrichment') {
        this.$router.push({ name: 'EnrichmentAnalysis' })  // 跳转到富集分析页面
      } else if (type === 'network') {
        this.$router.push({ name: 'NetworkAnalysis' })  // 跳转到网络分析页面
      }
    },

    // 机器学习分析工具跳转
    openMLAnalysis(type) {
      console.log('点击机器学习工具:', type)

      if (type === 'classification') {
        this.$router.push({ name: 'ClassificationAnalysis' })  // 跳转到疾病分类页面
      } else if (type === 'clustering') {
        this.$router.push({ name: 'ClusteringAnalysis' })  // 跳转到聚类分析页面
      } else if (type === 'prediction') {
        this.$router.push({ name: 'PredictionAnalysis' })  // 跳转到风险预测页面
      }
    },

    // 数据探索工具跳转
    openDataExplorer(type) {
      if (type === 'interactive') {
        this.$router.push({ name: 'InteractiveVisualization' })  // 跳转到交互式可视化页面
      } else if (type === 'custom') {
        this.$router.push({ name: 'CustomAnalysis' })  // 跳转到自定义分析页面
      }
    },

    handleDialogClosed() {
      // 对话框关闭时重置状态
      this.currentAnalysis = {
        type: '',
        title: '',
        component: null
      }
      this.isLoading = false
      this.componentLoadAttempts = 0
    }
  },
  mounted() {
    this.loadQuickStats()
    this.loadRagHealth()
  }
}
</script>

<style scoped>
/* 原有的样式保持不变 */
.tools-page {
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

.tools-section {
  padding: 3rem 0;
  background: #f8f9fa;
}

.tools-category {
  margin-bottom: 4rem;
}

.rag-category {
  margin-bottom: 3rem;
}

.category-title {
  font-size: 2rem;
  font-weight: 600;
  color: #2c3e50;
  margin-bottom: 0.5rem;
  text-align: center;
}

.category-description {
  text-align: center;
  color: #6c757d;
  margin-bottom: 2rem;
  font-size: 1.1rem;
}

.rag-panel {
  background: linear-gradient(145deg, #ffffff 0%, #f4f8ff 100%);
  border: 1px solid rgba(70, 110, 180, 0.12);
  border-radius: 24px;
  box-shadow: 0 24px 60px rgba(33, 62, 120, 0.08);
  overflow: hidden;
}

.rag-panel-main {
  padding: 2rem;
}

.rag-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  margin-bottom: 1.25rem;
  flex-wrap: wrap;
}

.rag-status {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.65rem 1rem;
  border-radius: 999px;
  font-weight: 600;
  font-size: 0.95rem;
}

.rag-status.online {
  color: #0c6b45;
  background: rgba(38, 181, 107, 0.12);
}

.rag-status.offline {
  color: #9f2f2f;
  background: rgba(225, 86, 86, 0.12);
}

.rag-switch {
  display: inline-flex;
  align-items: center;
  gap: 0.75rem;
  color: #38506b;
  font-weight: 500;
}

.rag-actions {
  margin-top: 1rem;
  display: flex;
  align-items: center;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.rag-helper-text {
  color: #6b7785;
  font-size: 0.95rem;
}

.rag-examples {
  margin-top: 1rem;
  display: flex;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.example-chip {
  border: none;
  background: #edf3ff;
  color: #24446d;
  padding: 0.65rem 1rem;
  border-radius: 999px;
  cursor: pointer;
  transition: all 0.25s ease;
  font-size: 0.95rem;
}

.example-chip:hover {
  background: #dbe8ff;
  transform: translateY(-1px);
}

.rag-result {
  margin-top: 1.75rem;
  border-top: 1px solid rgba(56, 80, 107, 0.12);
  padding-top: 1.5rem;
}

.result-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  margin-bottom: 1rem;
  flex-wrap: wrap;
}

.result-header h3 {
  margin: 0;
  font-size: 1.25rem;
  color: #22364d;
}

.result-badge {
  display: inline-flex;
  align-items: center;
  padding: 0.45rem 0.85rem;
  border-radius: 999px;
  background: #22364d;
  color: white;
  font-size: 0.85rem;
}

.answer-card {
  padding: 1.25rem;
  background: white;
  border-radius: 18px;
  border: 1px solid rgba(56, 80, 107, 0.08);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.6);
}

.answer-line {
  margin: 0 0 0.75rem;
  line-height: 1.75;
  color: #2b3d52;
}

.answer-line:last-child {
  margin-bottom: 0;
}

.result-meta {
  margin-top: 1.25rem;
  display: grid;
  gap: 1rem;
}

.meta-block {
  background: rgba(237, 243, 255, 0.68);
  border-radius: 18px;
  padding: 1rem 1.1rem;
}

.meta-label {
  display: block;
  font-size: 0.92rem;
  font-weight: 700;
  color: #24446d;
  margin-bottom: 0.75rem;
}

.meta-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
}

.meta-tag {
  display: inline-flex;
  align-items: center;
  padding: 0.45rem 0.8rem;
  border-radius: 999px;
  background: white;
  color: #22364d;
  font-size: 0.9rem;
}

.meta-empty {
  color: #6b7785;
}

.advice-list {
  display: grid;
  gap: 0.7rem;
}

.advice-item {
  padding: 0.85rem 1rem;
  background: white;
  border-radius: 14px;
  color: #31465d;
  line-height: 1.65;
}

.tools-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(350px, 1fr));
  gap: 2rem;
  margin-bottom: 2rem;
}

/* 基础工具卡片 */
.tool-card {
  background: white;
  border-radius: 16px;
  padding: 2rem;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
  transition: all 0.3s ease;
  cursor: pointer;
  border: 1px solid transparent;
  position: relative;
  overflow: hidden;
}

.tool-card:hover {
  transform: translateY(-8px);
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.15);
}

.tool-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 4px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

@media (max-width: 768px) {
  .rag-panel-main {
    padding: 1.25rem;
  }

  .rag-actions {
    align-items: stretch;
  }

  .rag-actions .el-button {
    margin-left: 0;
  }
}

/* 高级分析卡片 */
.tool-card.advanced::before {
  background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
}

/* 机器学习卡片 */
.tool-card.ml::before {
  background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
}

.tool-icon {
  width: 70px;
  height: 70px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 2rem;
  margin-bottom: 1.5rem;
}

.tool-card.advanced .tool-icon {
  background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
}

.tool-card.ml .tool-icon {
  background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
}

.tool-card h3 {
  font-size: 1.4rem;
  font-weight: 600;
  color: #2c3e50;
  margin-bottom: 1rem;
}

.tool-card p {
  color: #6c757d;
  line-height: 1.6;
  margin-bottom: 1.5rem;
}

/* 快速分析统计 */
.tool-stats {
  display: flex;
  gap: 1.5rem;
}

.stat {
  text-align: center;
}

.stat-value {
  display: block;
  font-size: 1.8rem;
  font-weight: 700;
  color: #667eea;
  margin-bottom: 0.25rem;
}

.stat-label {
  font-size: 0.9rem;
  color: #6c757d;
}

/* 功能标签 */
.tool-features {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin-bottom: 1.5rem;
}

.tool-features span {
  background: #f8f9fa;
  padding: 0.4rem 0.8rem;
  border-radius: 20px;
  font-size: 0.85rem;
  color: #495057;
  font-weight: 500;
  border: 1px solid #e9ecef;
}

/* 模型性能 */
.model-performance {
  display: flex;
  gap: 1.5rem;
  margin-bottom: 1.5rem;
}

.performance-item {
  text-align: center;
  flex: 1;
}

.performance-label {
  display: block;
  font-size: 0.85rem;
  color: #6c757d;
  margin-bottom: 0.25rem;
}

.performance-value {
  display: block;
  font-size: 1.2rem;
  font-weight: 600;
  color: #28a745;
}

/* 操作按钮 */
.tool-action {
  margin-top: auto;
}

.analysis-btn, .ml-btn {
  width: 100%;
  padding: 0.75rem 1.5rem;
  border: none;
  border-radius: 8px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s ease;
}

.analysis-btn {
  background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
  color: white;
}

.ml-btn {
  background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
  color: white;
}

.analysis-btn:hover, .ml-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
}

/* 数据探索工具 */
.exploration-tools {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(450px, 1fr));
  gap: 2rem;
}

.exploration-card {
  background: white;
  border-radius: 16px;
  padding: 2rem;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
  transition: all 0.3s ease;
  cursor: pointer;
  border: 1px solid transparent;
  display: flex;
  flex-direction: column;
}

.exploration-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.12);
  border-color: #667eea;
}

.exploration-card h3 {
  font-size: 1.4rem;
  font-weight: 600;
  color: #2c3e50;
  margin-bottom: 1rem;
}

.exploration-card p {
  color: #6c757d;
  line-height: 1.6;
  margin-bottom: 1.5rem;
}

.feature-list {
  list-style: none;
  padding: 0;
  margin-bottom: 2rem;
}

.feature-list li {
  padding: 0.5rem 0;
  color: #495057;
  position: relative;
  padding-left: 1.5rem;
}

.feature-list li::before {
  content: '✓';
  position: absolute;
  left: 0;
  color: #28a745;
  font-weight: bold;
}

.preview-chart {
  height: 120px;
  background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
  border-radius: 12px;
  margin-bottom: 1rem;
  display: flex;
  align-items: center;
  justify-content: space-around;
  padding: 1rem;
  border: 2px dashed #dee2e6;
  position: relative;
  overflow: hidden;
}
.preview-chart::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background:
      radial-gradient(circle at 20% 80%, rgba(102, 126, 234, 0.1) 0%, transparent 50%),
      radial-gradient(circle at 80% 20%, rgba(250, 112, 154, 0.1) 0%, transparent 50%);
}
.chart-placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.5rem;
  color: #6c757d;
  transition: all 0.3s ease;
}

.chart-placeholder i {
  font-size: 2rem;
  color: #667eea;
  transition: all 0.3s ease;
}

.chart-placeholder span {
  font-size: 0.8rem;
  font-weight: 500;
}

.exploration-card:hover .chart-placeholder i {
  transform: scale(1.1);
  color: #764ba2;
}

.exploration-card:hover .chart-placeholder {
  color: #495057;
}
.upload-btn {
  width: 100%;
  padding: 1.5rem;
  background: linear-gradient(135deg, #d6c2ff 0%, #ffcfe1 100%);
  color: #5a4b81;
  border: none;
  border-radius: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s ease;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.5rem;
  position: relative;
  overflow: hidden;
  border: 1px solid rgba(214, 194, 255, 0.3);
}

.upload-btn::before {
  content: '';
  position: absolute;
  top: 0;
  left: -100%;
  width: 100%;
  height: 100%;
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.4), transparent);
  transition: left 0.6s ease;
}

.upload-btn:hover::before {
  left: 100%;
}

.upload-btn:hover {
  transform: translateY(-3px);
  box-shadow: 0 8px 25px rgba(214, 194, 255, 0.5);
  background: linear-gradient(135deg, #e0d4ff 0%, #ffd9e8 100%);
}
.upload-btn:active {
  transform: translateY(-1px);
  box-shadow: 0 4px 15px rgba(214, 194, 255, 0.4);
}

.upload-btn i {
  font-size: 2rem;
  margin-bottom: 0.5rem;
  color: #8b7cb3;
  transition: all 0.3s ease;
}

.upload-btn:hover i {
  color: #6a5b9a;
  transform: scale(1.1);
}

.upload-btn span {
  font-size: 1.1rem;
  color: #5a4b81;
  font-weight: 600;
}

.upload-hint {
  font-size: 0.85rem;
  opacity: 0.8;
  font-weight: normal;
  color: #7a6ba3;
}

/* 分析对话框样式 */
.analysis-content-wrapper {
  min-height: 500px;
  max-height: 70vh;
  overflow-y: auto;
}

.loading-container {
  padding: 20px;
}

.analysis-component-container {
  width: 100%;
  height: 100%;
}

.no-component {
  text-align: center;
  padding: 50px;
  color: #6c757d;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .tools-grid {
    grid-template-columns: 1fr;
  }

  .exploration-tools {
    grid-template-columns: 1fr;
  }

  .tool-card {
    padding: 1.5rem;
  }

  .page-title {
    font-size: 2rem;
  }

  .category-title {
    font-size: 1.6rem;
  }

  .tool-stats {
    flex-direction: column;
    gap: 1rem;
  }
}

/* 对话框全局样式 */
:deep(.analysis-dialog) {
  .el-dialog__body {
    padding: 20px;
    max-height: 70vh;
    overflow: hidden;
  }
}
</style>
