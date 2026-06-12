<template>
  <div class="standards-page">
    <Header />
    <div class="main-content">
      <section class="hero-section">
        <div class="container">
          <div class="hero-copy">
            <span class="eyebrow">Scientific Audit</span>
            <h1>科学审查与官方目录交集</h1>
            <p>
              这个页面只展示可追溯的审查结果：现有数据库里哪些条目适合进入论文级核心分析，哪些条目只是社区层级或需人工复核，
              以及哪些标准化菌种能与官方食品/安全评估目录形成严格交集。
            </p>
          </div>
        </div>
      </section>

      <section class="summary-section">
        <div class="container">
          <div class="summary-grid" v-if="summary">
            <article class="summary-card">
              <span class="summary-number">{{ summary.total_records }}</span>
              <span class="summary-title">原始文献记录</span>
            </article>
            <article class="summary-card accent">
              <span class="summary-number">{{ summary.high_confidence_names }}</span>
              <span class="summary-title">高可信标准菌</span>
            </article>
            <article class="summary-card warning">
              <span class="summary-number">{{ summary.needs_manual_review_names }}</span>
              <span class="summary-title">需人工复核条目</span>
            </article>
            <article class="summary-card success">
              <span class="summary-number">{{ summary.strict_food_intersection_names }}</span>
              <span class="summary-title">严格食品交集菌</span>
            </article>
          </div>
        </div>
      </section>

      <section class="issues-section">
        <div class="container">
          <div class="section-head">
            <h2>数据库审查摘要</h2>
            <p>这里直接回答“当前筛选是否合理”。如果问题计数高，说明现库不能直接被当作严格的物种级证据集使用。</p>
          </div>

          <div class="issues-grid" v-if="summary">
            <article
              v-for="issue in issueCards"
              :key="issue.key"
              class="issue-card"
            >
              <div class="issue-top">
                <h3>{{ issue.title }}</h3>
                <span class="issue-count">{{ issue.count }}</span>
              </div>
              <p>{{ issue.description }}</p>
              <div v-if="issue.examples.length" class="example-tags">
                <el-tag
                  v-for="example in issue.examples"
                  :key="example"
                  size="mini"
                  effect="plain"
                >
                  {{ example }}
                </el-tag>
              </div>
            </article>
          </div>

          <div class="sources-panel" v-if="summary && summary.sources && summary.sources.length">
            <div class="section-head compact">
              <h2>来源版本</h2>
              <p>来源和版本会直接决定审查结论能否复现。</p>
            </div>
            <div class="source-list">
              <article
                v-for="source in summary.sources"
                :key="`${source.source_name}-${source.source_version}`"
                class="source-card"
              >
                <div>
                  <h3>{{ source.source_name }}</h3>
                  <p>{{ source.source_version }}</p>
                </div>
                <div class="source-meta">
                  <span>{{ source.source_publication_date || 'live' }}</span>
                  <a :href="source.source_url" target="_blank" rel="noopener noreferrer">来源链接</a>
                </div>
              </article>
            </div>
          </div>
        </div>
      </section>

      <section class="intersection-section">
        <div class="container">
          <div class="section-head">
            <h2>官方目录严格交集</h2>
            <p>默认只保留严格的 TaxID 级别交集；若官方目录是菌株级批准，还必须菌株签名一致。QPS 仅作为安全评估参考，不等同于市场准入或具体产品批准。</p>
          </div>

          <el-card class="filter-card">
            <el-form :inline="true" :model="filters">
              <el-form-item label="关键词">
                <el-input
                  v-model="filters.q"
                  placeholder="菌名、标准名或官方目录名"
                  clearable
                  @keyup.enter.native="loadIntersections"
                />
              </el-form-item>
              <el-form-item label="来源">
                <el-select v-model="filters.source_key" clearable placeholder="全部来源">
                  <el-option label="EFSA QPS PS23" value="EFSA_QPS_2025" />
                  <el-option label="NHC 食品名单 2022" value="NHC_FOOD_2022" />
                  <el-option label="NHC 食品新增 2023" value="NHC_FOOD_2023" />
                  <el-option label="NHC 食品新增 2025" value="NHC_FOOD_2025" />
                  <el-option label="NHC 婴幼儿名单 2022" value="NHC_INFANT_2022" />
                </el-select>
              </el-form-item>
              <el-form-item label="目录类型">
                <el-select v-model="filters.application_scope" clearable placeholder="全部类型">
                  <el-option label="直接食品使用" value="direct_food_use" />
                  <el-option label="婴幼儿食品使用" value="infant_food_use" />
                  <el-option label="QPS 安全评估参考" value="qps_safety_reference" />
                  <el-option label="仅生产用途" value="production_purpose_only" />
                </el-select>
              </el-form-item>
              <el-form-item label="审查等级">
                <el-select v-model="filters.curation_status" clearable placeholder="全部等级">
                  <el-option label="高可信" value="high_confidence" />
                  <el-option label="中等可信" value="moderate_confidence" />
                  <el-option label="需人工复核" value="needs_manual_review" />
                </el-select>
              </el-form-item>
              <el-form-item>
                <el-button type="primary" @click="loadIntersections" :loading="loading">筛选</el-button>
                <el-button @click="resetFilters">重置</el-button>
              </el-form-item>
            </el-form>
          </el-card>

          <el-card class="table-card">
            <el-table
              :data="intersections"
              v-loading="loading"
              style="width: 100%"
            >
              <el-table-column prop="original_name" label="数据库菌名" min-width="190" fixed>
                <template #default="scope">
                  <div class="name-link-group">
                    <el-button
                      type="text"
                      class="name-link"
                      @click="$router.push({ name: 'MicroorganismProfile', query: { name: scope.row.original_name } })"
                    >
                      {{ scope.row.original_name }}
                    </el-button>
                    <AuthorityLinksDropdown
                      :taxid="scope.row.taxid"
                      :canonical-name="scope.row.canonical_name"
                      :original-name="scope.row.original_name"
                      icon-only
                      text="打开权威数据库入口"
                    />
                  </div>
                </template>
              </el-table-column>
              <el-table-column prop="canonical_name" label="标准名" min-width="190" />
              <el-table-column prop="source_name" label="来源" min-width="180" />
              <el-table-column prop="application_scope" label="目录类型" width="140">
                <template #default="scope">
                  <el-tag size="mini" effect="plain">{{ getScopeText(scope.row.application_scope) }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="curation_status" label="审查等级" width="120">
                <template #default="scope">
                  <el-tag :type="getStatusType(scope.row.curation_status)" size="mini">
                    {{ getStatusText(scope.row.curation_status) }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column label="证据量" width="130">
                <template #default="scope">
                  {{ scope.row.source_record_count }} 记录 / {{ scope.row.source_pubmed_count }} PMID
                </template>
              </el-table-column>
              <el-table-column prop="match_level" label="命中级别" width="150">
                <template #default="scope">
                  <el-tag size="mini" effect="plain">
                    {{ getMatchLevelText(scope.row.match_level) }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="qualification" label="限制条件" min-width="260" show-overflow-tooltip />
              <el-table-column label="来源链接" width="110" fixed="right">
                <template #default="scope">
                  <el-button
                    type="text"
                    size="small"
                    @click="openSource(scope.row.source_url)"
                  >
                    打开
                  </el-button>
                </template>
              </el-table-column>
            </el-table>

            <div class="pagination-wrap">
              <el-pagination
                @current-change="handlePageChange"
                :current-page="pagination.page"
                :page-size="pagination.page_size"
                layout="total, prev, pager, next"
                :total="pagination.total"
              />
            </div>
          </el-card>
        </div>
      </section>
    </div>
  </div>
</template>

<script>
import Header from '@/components/Header.vue'
import AuthorityLinksDropdown from '@/components/AuthorityLinksDropdown.vue'
import { curationApi } from '@/api/curation'

export default {
  name: 'Standards',
  components: {
    Header,
    AuthorityLinksDropdown
  },
  data() {
    return {
      loading: false,
      summary: null,
      intersections: [],
      pagination: {
        page: 1,
        page_size: 20,
        total: 0
      },
      filters: {
        q: '',
        source_key: '',
        application_scope: '',
        curation_status: ''
      }
    }
  },
  computed: {
    issueCards() {
      if (!this.summary) return []
      const issueCounts = this.summary.issue_counts || {}
      const examples = this.summary.issue_examples || {}
      const config = [
        {
          key: 'non_taxonomic_or_generic_name',
          title: '非标准菌名或社区术语',
          description: '这类条目常见于 gut microbiota、probiotics 等术语，不适合直接做物种级结论。'
        },
        {
          key: 'higher_than_genus_resolution',
          title: '分辨率高于属级',
          description: '只到门、纲、目、科级别的结果可以反映趋势，但不适合拿来直接做食品或菌株交叉。'
        },
        {
          key: 'genus_level_resolution',
          title: '仅到属级',
          description: '属级结果能用于综述，但不能直接外推到该属任意菌株都安全或可食用。'
        },
        {
          key: 'possible_non_gut_origin',
          title: '疑似非肠道来源',
          description: '例如口腔或牙周相关菌，这类记录需要确认是否真的属于肠道菌群证据。'
        },
        {
          key: 'requires_manual_taxonomy_review',
          title: '需要人工分类学复核',
          description: '自动标准化未能稳定落到 NCBI Taxonomy，需要回到原文核对命名。'
        }
      ]
      return config
        .map(item => ({
          ...item,
          count: issueCounts[item.key] || 0,
          examples: examples[item.key] || []
        }))
        .filter(item => item.count > 0)
    }
  },
  methods: {
    async loadSummary() {
      const response = await curationApi.getSummary()
      if (response.success) {
        this.summary = response.data
      } else {
        this.$message.error(`加载审查摘要失败: ${response.error}`)
      }
    },

    async loadIntersections() {
      this.loading = true
      try {
        const response = await curationApi.getFoodIntersections({
          ...this.filters,
          page: this.pagination.page,
          page_size: this.pagination.page_size
        })
        if (response.success) {
          this.intersections = response.data
          this.pagination = response.pagination
        } else {
          this.$message.error(`加载交集失败: ${response.error}`)
        }
      } catch (error) {
        console.error('加载交集失败:', error)
        this.$message.error('加载交集失败')
      } finally {
        this.loading = false
      }
    },

    resetFilters() {
      this.filters = {
        q: '',
        source_key: '',
        application_scope: '',
        curation_status: ''
      }
      this.pagination.page = 1
      this.loadIntersections()
    },

    handlePageChange(page) {
      this.pagination.page = page
      this.loadIntersections()
    },

    getScopeText(scope) {
      const map = {
        direct_food_use: '直接食品使用',
        infant_food_use: '婴幼儿食品',
        qps_safety_reference: 'QPS 安全参考',
        production_purpose_only: '仅生产用途'
      }
      return map[scope] || scope
    },

    getStatusText(status) {
      const map = {
        high_confidence: '高可信',
        moderate_confidence: '中等可信',
        needs_manual_review: '需复核',
        excluded_from_rigorous_core: '排除'
      }
      return map[status] || status
    },

    getStatusType(status) {
      const map = {
        high_confidence: 'success',
        moderate_confidence: 'warning',
        needs_manual_review: 'info'
      }
      return map[status] || 'info'
    },

    getMatchLevelText(level) {
      const map = {
        exact_taxid: 'TaxID 一致',
        taxid_and_strain_signature: 'TaxID + 菌株签名'
      }
      return map[level] || level || '-'
    },

    openSource(url) {
      if (url) {
        window.open(url, '_blank')
      }
    },

  },
  async mounted() {
    await this.loadSummary()
    await this.loadIntersections()
  }
}
</script>

<style scoped>
.standards-page {
  min-height: 100vh;
  background: #f4f7fb;
}

.main-content {
  padding-top: 76px;
}

.hero-section {
  padding: 3.2rem 0 2.2rem;
  background:
    radial-gradient(circle at top left, rgba(26, 116, 153, 0.18), transparent 28%),
    linear-gradient(135deg, #15344d 0%, #1f5d8b 48%, #e9f1f8 160%);
  color: #fff;
}

.eyebrow {
  display: inline-block;
  margin-bottom: 1rem;
  text-transform: uppercase;
  letter-spacing: 0.12em;
  font-weight: 700;
  color: rgba(255, 255, 255, 0.75);
}

.hero-copy h1 {
  margin: 0 0 1rem;
  font-size: 2.4rem;
}

.hero-copy p {
  max-width: 820px;
  line-height: 1.8;
  margin: 0;
  color: rgba(255, 255, 255, 0.9);
}

.summary-section,
.issues-section,
.intersection-section {
  padding: 2rem 0;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 1rem;
}

.summary-card {
  padding: 1.5rem;
  border-radius: 22px;
  background: #fff;
  box-shadow: 0 16px 40px rgba(17, 46, 72, 0.08);
}

.summary-card.accent {
  background: linear-gradient(135deg, #1d5f8c, #2f8ac0);
  color: #fff;
}

.summary-card.warning {
  background: linear-gradient(135deg, #f4a340, #f6bf72);
  color: #fff;
}

.summary-card.success {
  background: linear-gradient(135deg, #2a8b6f, #51c0a0);
  color: #fff;
}

.summary-number {
  display: block;
  font-size: 2.1rem;
  font-weight: 800;
  margin-bottom: 0.45rem;
}

.summary-title {
  font-weight: 600;
}

.section-head {
  margin-bottom: 1.2rem;
}

.section-head.compact {
  margin-top: 2rem;
}

.section-head h2 {
  margin: 0 0 0.5rem;
  font-size: 1.45rem;
  color: #203241;
}

.section-head p {
  margin: 0;
  color: #607384;
  line-height: 1.7;
}

.issues-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1rem;
}

.issue-card,
.source-card {
  background: #fff;
  border-radius: 22px;
  padding: 1.25rem 1.35rem;
  box-shadow: 0 14px 36px rgba(17, 46, 72, 0.07);
}

.issue-top {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  align-items: center;
}

.issue-top h3,
.source-card h3 {
  margin: 0;
  font-size: 1.08rem;
  color: #1d2f3d;
}

.issue-count {
  min-width: 42px;
  height: 42px;
  border-radius: 999px;
  background: #e7f0f7;
  color: #1f5d8b;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-weight: 800;
}

.issue-card p,
.source-card p {
  margin: 0.85rem 0 0;
  color: #627688;
  line-height: 1.7;
}

.example-tags {
  margin-top: 0.9rem;
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
}

.name-link {
  padding: 0;
  white-space: normal;
  text-align: left;
}

.name-link-group {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
}

.source-list {
  display: flex;
  flex-direction: column;
  gap: 0.8rem;
}

.source-card {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  align-items: center;
}

.source-meta {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 0.35rem;
  color: #708392;
}

.source-meta a {
  color: #1f5d8b;
  text-decoration: none;
  font-weight: 700;
}

.filter-card,
.table-card {
  border-radius: 24px;
  border: none;
  box-shadow: 0 14px 38px rgba(17, 46, 72, 0.08);
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
  margin-top: 1rem;
}

@media (max-width: 1024px) {
  .summary-grid,
  .issues-grid {
    grid-template-columns: 1fr 1fr;
  }
}

@media (max-width: 768px) {
  .hero-copy h1 {
    font-size: 1.85rem;
  }

  .summary-grid,
  .issues-grid {
    grid-template-columns: 1fr;
  }

  .source-card {
    flex-direction: column;
    align-items: flex-start;
  }

  .source-meta {
    align-items: flex-start;
  }
}
</style>
