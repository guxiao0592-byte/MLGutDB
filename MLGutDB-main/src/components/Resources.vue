<template>
  <section class="resources-section">
    <div class="container">
      <div class="section-header">
        <div>
          <div class="eyebrow">Curated Resources</div>
          <h2>标准化菌种索引与来源审查</h2>
          <p>首页只展示已完成标准化映射的菌种与权威来源，不再混用模糊术语和占位资源。</p>
        </div>
        <div class="header-actions">
          <router-link to="/microorganisms" class="action-link">查看菌种索引</router-link>
          <router-link to="/standards" class="action-link secondary">查看审查与交集</router-link>
        </div>
      </div>

      <div class="summary-strip" v-if="summary">
        <div class="summary-item">
          <span class="summary-value">{{ summary.high_confidence_names }}</span>
          <span class="summary-label">高可信标准菌</span>
        </div>
        <div class="summary-item">
          <span class="summary-value">{{ summary.mapped_names }}</span>
          <span class="summary-label">已映射 NCBI</span>
        </div>
        <div class="summary-item">
          <span class="summary-value">{{ summary.strict_food_intersection_names }}</span>
          <span class="summary-label">严格食品交集</span>
        </div>
      </div>

      <div class="content-grid">
        <div class="card-panel">
          <div class="panel-header">
            <h3>优先推荐查看的高可信菌</h3>
            <span class="panel-meta">按文献记录量排序</span>
          </div>

          <div v-if="loading" class="loading-state">
            <el-skeleton :rows="6" animated />
          </div>

          <div v-else-if="topMicrobes.length" class="microbe-list">
            <article
              v-for="microbe in topMicrobes"
              :key="microbe.original_name"
              class="microbe-card"
            >
              <div class="microbe-head">
                <div>
                  <h4>
                    <router-link
                      :to="{ name: 'MicroorganismProfile', query: { name: microbe.original_name } }"
                      class="microbe-link"
                    >
                      {{ microbe.original_name }}
                    </router-link>
                  </h4>
                  <p>{{ microbe.canonical_name || '未映射标准名' }}</p>
                </div>
                <el-tag size="mini" type="success">{{ getStatusText(microbe.curation_status) }}</el-tag>
              </div>
              <div class="microbe-metrics">
                <span>TaxID {{ microbe.taxid || '-' }}</span>
                <span>{{ microbe.rank || '未定级' }}</span>
                <span>{{ microbe.source_record_count }} 条记录</span>
              </div>
              <div class="microbe-metrics secondary">
                <span>{{ microbe.source_pubmed_count }} 篇文献</span>
                <span>{{ formatCount(microbe.assembly_count) }} 个 Assembly</span>
                <span>{{ formatCount(microbe.nuccore_16s_count) }} 条 16S 记录</span>
              </div>
              <div class="microbe-actions">
                <router-link
                  :to="{ name: 'MicroorganismProfile', query: { name: microbe.original_name } }"
                  class="microbe-action-link"
                >
                  站内详情
                </router-link>
                <AuthorityLinksDropdown
                  :taxid="microbe.taxid"
                  :canonical-name="microbe.canonical_name"
                  :original-name="microbe.original_name"
                  text="权威入口"
                  size="mini"
                />
              </div>
              <div v-if="microbe.food_sources && microbe.food_sources.length" class="source-tags">
                <el-tag
                  v-for="source in microbe.food_sources"
                  :key="source"
                  size="mini"
                  effect="plain"
                >
                  {{ source }}
                </el-tag>
              </div>
            </article>
          </div>

          <el-empty v-else description="标准化索引尚未构建完成" />
        </div>

        <div class="card-panel sources-panel">
          <div class="panel-header">
            <h3>当前使用的权威来源</h3>
            <span class="panel-meta">带版本与发布日期</span>
          </div>

          <div v-if="loading" class="loading-state">
            <el-skeleton :rows="6" animated />
          </div>

          <div v-else-if="sources.length" class="source-list">
            <article
              v-for="source in sources"
              :key="`${source.source_name}-${source.source_version}`"
              class="source-card"
            >
              <div class="source-card-head">
                <h4>{{ source.source_name }}</h4>
                <el-tag size="mini" effect="plain">{{ source.regulatory_category }}</el-tag>
              </div>
              <p>{{ source.source_version }}</p>
              <div class="source-meta">
                <span>发布日期 {{ source.source_publication_date || 'live' }}</span>
                <a :href="source.source_url" target="_blank" rel="noopener noreferrer">打开来源</a>
              </div>
            </article>
          </div>

          <el-empty v-else description="来源清单尚未生成" />
        </div>
      </div>
    </div>
  </section>
</template>

<script>
import AuthorityLinksDropdown from '@/components/AuthorityLinksDropdown.vue'
import { curationApi } from '@/api/curation'

export default {
  name: 'Resources',
  components: {
    AuthorityLinksDropdown
  },
  data() {
    return {
      loading: false,
      summary: null,
      topMicrobes: [],
      sources: []
    }
  },
  methods: {
    async loadResources() {
      this.loading = true
      try {
        const [summaryResp, indexResp] = await Promise.all([
          curationApi.getSummary(),
          curationApi.getIndex({
            curation_status: 'high_confidence',
            mapped_only: true,
            page_size: 6
          })
        ])

        if (summaryResp.success) {
          this.summary = summaryResp.data
          this.sources = summaryResp.data.sources || []
        }

        if (indexResp.success) {
          this.topMicrobes = indexResp.data || []
        }
      } catch (error) {
        console.error('加载标准化资源失败:', error)
      } finally {
        this.loading = false
      }
    },

    getStatusText(status) {
      const textMap = {
        high_confidence: '高可信',
        moderate_confidence: '中等可信',
        needs_manual_review: '需人工复核',
        excluded_from_rigorous_core: '排除'
      }
      return textMap[status] || status
    },

    formatCount(value) {
      return value === null || value === undefined ? '-' : value
    }
  },
  mounted() {
    this.loadResources()
  }
}
</script>

<style scoped>
.resources-section {
  padding: 4rem 0 5rem;
  background:
    radial-gradient(circle at top right, rgba(41, 128, 185, 0.12), transparent 30%),
    linear-gradient(180deg, #f4f7fb 0%, #ffffff 100%);
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 2rem;
  margin-bottom: 2rem;
}

.eyebrow {
  text-transform: uppercase;
  letter-spacing: 0.12em;
  font-size: 0.8rem;
  color: #2f6c9f;
  margin-bottom: 0.75rem;
  font-weight: 700;
}

.section-header h2 {
  margin: 0 0 0.75rem;
  font-size: 2rem;
  color: #1d2b38;
}

.section-header p {
  margin: 0;
  color: #5f7180;
  max-width: 700px;
  line-height: 1.7;
}

.header-actions {
  display: flex;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.action-link {
  text-decoration: none;
  padding: 0.9rem 1.25rem;
  border-radius: 999px;
  background: #1f5d8b;
  color: #fff;
  font-weight: 600;
}

.action-link.secondary {
  background: #e8f0f7;
  color: #1f5d8b;
}

.summary-strip {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 1rem;
  margin-bottom: 2rem;
}

.summary-item {
  padding: 1.4rem 1.5rem;
  border-radius: 18px;
  background: #fff;
  border: 1px solid rgba(31, 93, 139, 0.08);
  box-shadow: 0 10px 30px rgba(31, 60, 91, 0.08);
}

.summary-value {
  display: block;
  font-size: 2rem;
  font-weight: 800;
  color: #1c527c;
  margin-bottom: 0.4rem;
}

.summary-label {
  color: #617487;
  font-weight: 600;
}

.content-grid {
  display: grid;
  grid-template-columns: 1.35fr 1fr;
  gap: 1.5rem;
}

.card-panel {
  background: #fff;
  border-radius: 24px;
  padding: 1.5rem;
  box-shadow: 0 18px 50px rgba(31, 60, 91, 0.08);
  border: 1px solid rgba(31, 93, 139, 0.08);
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 1rem;
  margin-bottom: 1.25rem;
}

.panel-header h3 {
  margin: 0;
  font-size: 1.2rem;
  color: #22313f;
}

.panel-meta {
  color: #6f8495;
  font-size: 0.9rem;
}

.microbe-list,
.source-list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.microbe-card,
.source-card {
  padding: 1rem 1.1rem;
  border-radius: 18px;
  background: #f8fbfe;
  border: 1px solid rgba(31, 93, 139, 0.08);
}

.microbe-head,
.source-card-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 1rem;
}

.microbe-head h4,
.source-card-head h4 {
  margin: 0 0 0.35rem;
  font-size: 1.05rem;
  color: #1f2e3b;
}

.microbe-link {
  color: #1f2e3b;
  text-decoration: none;
}

.microbe-link:hover {
  color: #256999;
}

.microbe-head p,
.source-card p {
  margin: 0;
  color: #607384;
}

.microbe-metrics {
  display: flex;
  gap: 0.85rem;
  flex-wrap: wrap;
  margin-top: 0.75rem;
  color: #36546e;
  font-size: 0.9rem;
  font-weight: 600;
}

.microbe-metrics.secondary {
  color: #6f8495;
  font-weight: 500;
}

.microbe-actions {
  display: flex;
  gap: 0.9rem;
  margin-top: 0.8rem;
}

.microbe-action-link {
  color: #1f5d8b;
  text-decoration: none;
  font-weight: 700;
}

.microbe-action-link.external {
  color: #2f6c9f;
}

.source-tags {
  margin-top: 0.8rem;
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.source-meta {
  margin-top: 0.75rem;
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
  color: #607384;
  font-size: 0.9rem;
}

.source-meta a {
  color: #1f5d8b;
  text-decoration: none;
  font-weight: 700;
}

.loading-state {
  padding: 0.75rem 0;
}

@media (max-width: 992px) {
  .content-grid {
    grid-template-columns: 1fr;
  }

  .section-header {
    flex-direction: column;
    align-items: flex-start;
  }

  .summary-strip {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .resources-section {
    padding: 3rem 0 4rem;
  }

  .section-header h2 {
    font-size: 1.6rem;
  }

  .card-panel {
    padding: 1.1rem;
  }
}
</style>
