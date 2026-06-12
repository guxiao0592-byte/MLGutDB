<template>
  <div class="microorganisms-page">
    <SimpleHeader />

    <main class="main-content">
      <section class="page-header">
        <div class="container">
          <div class="title-block">
            <span class="eyebrow">Integrated Index</span>
            <h1>阿尔茨海默病相关微生物数据库</h1>
            <p>
              这个页面同时保留原始文献记录和标准化后的菌种索引。原始记录用于回溯证据，标准化索引用于跨数据库检索、
              TaxID 对齐和官方目录交集筛选。菌株级条目只有在菌株签名与官方目录一致时才会进入严格交集。
            </p>
          </div>
        </div>
      </section>

      <section class="content-section">
        <div class="container">
          <el-card class="tab-card">
            <el-tabs v-model="activeTab" @tab-click="handleTabSwitch">
              <el-tab-pane label="原始文献记录" name="records">
                <el-form :inline="true" :model="recordFilters" class="filter-form">
                  <el-form-item label="微生物名称">
                    <el-input
                      v-model="recordFilters.microorganism"
                      clearable
                      placeholder="输入数据库中的原始名称"
                      @keyup.enter.native="loadRecordData"
                    />
                  </el-form-item>
                  <el-form-item label="丰度变化">
                    <el-select v-model="recordFilters.relative_abundance_change" clearable placeholder="全部">
                      <el-option label="增加" value="increased" />
                      <el-option label="减少" value="decreased" />
                    </el-select>
                  </el-form-item>
                  <el-form-item label="显著性">
                    <el-select v-model="recordFilters.significance_level" clearable placeholder="全部">
                      <el-option label="显著" value="significant" />
                      <el-option label="不显著" value="not_significant" />
                      <el-option label="未知" value="unknown" />
                    </el-select>
                  </el-form-item>
                  <el-form-item label="实验依据">
                    <el-select v-model="recordFilters.experimental_evidence" clearable placeholder="全部">
                      <el-option label="有实验支持" value="yes" />
                      <el-option label="无实验支持" value="no" />
                    </el-select>
                  </el-form-item>
                  <el-form-item label="最小评分">
                    <el-input-number v-model="recordFilters.min_score" :min="0" :max="100" />
                  </el-form-item>
                  <el-form-item>
                    <el-button type="primary" @click="applyRecordFilters" :loading="recordLoading">筛选</el-button>
                    <el-button @click="resetRecordFilters">重置</el-button>
                  </el-form-item>
                </el-form>

                <el-table
                  :data="recordTable"
                  v-loading="recordLoading"
                  style="width: 100%"
                  @sort-change="handleRecordSort"
                >
                  <template #empty>
                    <el-empty description="暂无符合条件的微生物记录" />
                  </template>
                  <el-table-column prop="microorganism" label="原始菌名" min-width="180" sortable>
                    <template #default="scope">
                      <div class="name-link-group">
                        <el-button type="text" class="name-link" @click="goToProfile(scope.row.microorganism)">
                          {{ scope.row.microorganism }}
                        </el-button>
                        <AuthorityLinksDropdown
                          :original-name="scope.row.microorganism"
                          icon-only
                          text="打开权威数据库入口"
                        />
                      </div>
                    </template>
                  </el-table-column>
                  <el-table-column prop="microorganism_id" label="原始ID" width="130" />
                  <el-table-column prop="relative_abundance_change" label="丰度变化" width="110">
                    <template #default="scope">
                      <el-tag :type="scope.row.relative_abundance_change === 'increased' ? 'danger' : 'success'" size="mini">
                        {{ getChangeText(scope.row.relative_abundance_change) }}
                      </el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column prop="relevance_score" label="评分" width="100" sortable />
                  <el-table-column prop="significance_level" label="显著性" width="110">
                    <template #default="scope">
                      <el-tag size="mini" :type="getSignificanceType(scope.row.significance_level)">
                        {{ getSignificanceText(scope.row.significance_level) }}
                      </el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column prop="experimental_evidence" label="实验依据" width="110">
                    <template #default="scope">
                      {{ scope.row.experimental_evidence === 'yes' ? '有支持' : scope.row.experimental_evidence === 'no' ? '无支持' : '未说明' }}
                    </template>
                  </el-table-column>
                  <el-table-column prop="country" label="国家/地区" width="140" />
                  <el-table-column prop="main_pathway" label="机制摘要" min-width="260" show-overflow-tooltip />
                  <el-table-column label="操作" width="150" fixed="right">
                    <template #default="scope">
                      <el-button type="text" size="small" @click="openDoiUrl(scope.row.doi_url)">原文</el-button>
                      <el-button type="text" size="small" @click="goToProfile(scope.row.microorganism)">整合详情</el-button>
                    </template>
                  </el-table-column>
                </el-table>

                <div class="pagination-wrap">
                  <el-pagination
                    @current-change="handleRecordPageChange"
                    @size-change="handleRecordPageSizeChange"
                    :current-page="recordPagination.currentPage"
                    :page-sizes="[20, 50, 100]"
                    :page-size="recordPagination.pageSize"
                    layout="total, sizes, prev, pager, next"
                    :total="recordPagination.total"
                  />
                </div>
              </el-tab-pane>

              <el-tab-pane label="标准化菌种索引" name="index">
                <el-form :inline="true" :model="indexFilters" class="filter-form">
                  <el-form-item label="关键词">
                    <el-input
                      v-model="indexFilters.q"
                      clearable
                      placeholder="原始名、标准名或 TaxID"
                      @keyup.enter.native="loadIndexData"
                    />
                  </el-form-item>
                  <el-form-item label="审查等级">
                    <el-select v-model="indexFilters.curation_status" clearable placeholder="全部">
                      <el-option label="高可信" value="high_confidence" />
                      <el-option label="中等可信" value="moderate_confidence" />
                      <el-option label="需人工复核" value="needs_manual_review" />
                      <el-option label="已排除" value="excluded_from_rigorous_core" />
                    </el-select>
                  </el-form-item>
                  <el-form-item label="肠道相关性">
                    <el-select v-model="indexFilters.gut_relevance" clearable placeholder="全部">
                      <el-option label="肠道相关" value="gut_related" />
                      <el-option label="低分辨率但肠道相关" value="gut_related_but_low_resolution" />
                      <el-option label="疑似非肠道来源" value="possible_non_gut_origin" />
                      <el-option label="不是标准分类单元" value="not_a_standard_taxon" />
                    </el-select>
                  </el-form-item>
                  <el-form-item>
                    <el-checkbox v-model="indexFilters.mapped_only">仅看已映射 NCBI</el-checkbox>
                  </el-form-item>
                  <el-form-item>
                    <el-checkbox v-model="indexFilters.food_use_only">仅看官方目录交集</el-checkbox>
                  </el-form-item>
                  <el-form-item>
                    <el-button type="primary" @click="applyIndexFilters" :loading="indexLoading">筛选</el-button>
                    <el-button @click="resetIndexFilters">重置</el-button>
                  </el-form-item>
                </el-form>

                <el-table :data="indexTable" v-loading="indexLoading" style="width: 100%">
                  <el-table-column prop="original_name" label="原始菌名" min-width="180" fixed>
                    <template #default="scope">
                      <div class="name-link-group">
                        <el-button type="text" class="name-link" @click="goToProfile(scope.row.original_name)">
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
                  <el-table-column prop="taxid" label="TaxID" width="110" />
                  <el-table-column prop="rank" label="分类等级" width="100" />
                  <el-table-column prop="curation_status" label="审查等级" width="120">
                    <template #default="scope">
                      <el-tag :type="getCurationType(scope.row.curation_status)" size="mini">
                        {{ getCurationText(scope.row.curation_status) }}
                      </el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column prop="gut_relevance" label="肠道相关性" width="150">
                    <template #default="scope">
                      {{ getGutRelevanceText(scope.row.gut_relevance) }}
                    </template>
                  </el-table-column>
                  <el-table-column label="证据量" width="140">
                    <template #default="scope">
                      {{ scope.row.source_record_count }} 记录 / {{ scope.row.source_pubmed_count }} PMID
                    </template>
                  </el-table-column>
                  <el-table-column label="测序库覆盖" min-width="180">
                    <template #default="scope">
                      Assembly {{ formatCount(scope.row.assembly_count) }} / 16S {{ formatCount(scope.row.nuccore_16s_count) }}
                    </template>
                  </el-table-column>
                  <el-table-column label="官方目录来源" min-width="180">
                    <template #default="scope">
                      <div class="source-tag-wrap" v-if="scope.row.food_sources && scope.row.food_sources.length">
                        <el-tag
                          v-for="source in scope.row.food_sources"
                          :key="source"
                          size="mini"
                          effect="plain"
                        >
                          {{ source }}
                        </el-tag>
                      </div>
                      <span v-else class="muted-text">无严格交集</span>
                    </template>
                  </el-table-column>
                </el-table>

                <div class="pagination-wrap">
                  <el-pagination
                    @current-change="handleIndexPageChange"
                    :current-page="indexPagination.page"
                    :page-size="indexPagination.page_size"
                    layout="total, prev, pager, next"
                    :total="indexPagination.total"
                  />
                </div>
              </el-tab-pane>
            </el-tabs>
          </el-card>
        </div>
      </section>
    </main>

    <el-drawer
      :visible.sync="enrichmentVisible"
      size="44%"
      direction="rtl"
      :with-header="false"
    >
      <div class="drawer-body">
        <div class="drawer-head">
          <div>
            <span class="eyebrow">Integrated Detail</span>
            <h2>{{ enrichmentData.record?.microorganism || '整合详情' }}</h2>
            <p>查看该条记录在 NCBI 分类/序列库中的映射结果，以及与官方食品目录的严格交集。</p>
          </div>
        </div>

        <div v-if="enrichmentLoading" class="drawer-loading">
          <el-skeleton :rows="10" animated />
        </div>

        <template v-else-if="enrichmentData.record">
          <el-card class="drawer-card">
            <h3>原始记录</h3>
            <el-descriptions :column="1" border>
              <el-descriptions-item label="原始菌名">{{ enrichmentData.record.microorganism }}</el-descriptions-item>
              <el-descriptions-item label="PubMed ID">{{ enrichmentData.record.pubmed_id }}</el-descriptions-item>
              <el-descriptions-item label="丰度变化">{{ getChangeText(enrichmentData.record.relative_abundance_change) }}</el-descriptions-item>
              <el-descriptions-item label="机制摘要">{{ enrichmentData.record.main_pathway || '-' }}</el-descriptions-item>
            </el-descriptions>
          </el-card>

          <el-card class="drawer-card">
            <h3>标准化索引</h3>
            <template v-if="enrichmentData.index">
              <el-descriptions :column="1" border>
                <el-descriptions-item label="标准名">{{ enrichmentData.index.canonical_name || '-' }}</el-descriptions-item>
                <el-descriptions-item label="TaxID">{{ enrichmentData.index.taxid || '-' }}</el-descriptions-item>
                <el-descriptions-item label="分类等级">{{ enrichmentData.index.rank || '-' }}</el-descriptions-item>
                <el-descriptions-item label="审查等级">{{ getCurationText(enrichmentData.index.curation_status) }}</el-descriptions-item>
                <el-descriptions-item label="肠道相关性">{{ getGutRelevanceText(enrichmentData.index.gut_relevance) }}</el-descriptions-item>
                <el-descriptions-item label="测序库覆盖">
                  Assembly {{ formatCount(enrichmentData.index.assembly_count) }} / 16S {{ formatCount(enrichmentData.index.nuccore_16s_count) }}
                </el-descriptions-item>
                <el-descriptions-item label="测序数据库链接">
                  <div class="source-tag-wrap" v-if="enrichmentData.index.taxid">
                    <el-button size="mini" type="primary" plain @click="openAssemblyPage(enrichmentData.index.taxid)">
                      打开 Assembly
                    </el-button>
                    <el-button size="mini" plain @click="openNuccore16sPage(enrichmentData.index.taxid)">
                      打开 16S 检索
                    </el-button>
                  </div>
                  <span v-else>-</span>
                </el-descriptions-item>
                <el-descriptions-item label="问题标记">
                  <div class="source-tag-wrap" v-if="enrichmentData.index.issue_flags && enrichmentData.index.issue_flags.length">
                    <el-tag
                      v-for="flag in enrichmentData.index.issue_flags"
                      :key="flag"
                      size="mini"
                      effect="plain"
                    >
                      {{ flag }}
                    </el-tag>
                  </div>
                  <span v-else>无</span>
                </el-descriptions-item>
              </el-descriptions>
            </template>
            <el-empty v-else description="该记录尚未映射到标准化索引" />
          </el-card>

          <el-card class="drawer-card">
            <h3>官方目录交集</h3>
            <el-table
              v-if="enrichmentData.food_intersections && enrichmentData.food_intersections.length"
              :data="enrichmentData.food_intersections"
              size="small"
            >
              <el-table-column prop="source_name" label="来源" min-width="150" />
              <el-table-column prop="application_scope" label="类型" width="130">
                <template #default="scope">
                  {{ getScopeText(scope.row.application_scope) }}
                </template>
              </el-table-column>
              <el-table-column prop="match_level" label="命中级别" width="150">
                <template #default="scope">
                  {{ getMatchLevelText(scope.row.match_level) }}
                </template>
              </el-table-column>
              <el-table-column prop="official_name" label="官方目录名" min-width="180" />
              <el-table-column prop="qualification" label="限制条件" min-width="220" show-overflow-tooltip />
            </el-table>
            <el-empty v-else description="该记录当前没有严格的官方目录交集" />
          </el-card>
        </template>
      </div>
    </el-drawer>
  </div>
</template>

<script>
import SimpleHeader from '@/components/SimpleHeader.vue'
import AuthorityLinksDropdown from '@/components/AuthorityLinksDropdown.vue'
import { microorganismsApi } from '@/api/microorganisms'
import { curationApi } from '@/api/curation'

export default {
  name: 'Microorganisms',
  components: {
    SimpleHeader,
    AuthorityLinksDropdown
  },
  data() {
    return {
      activeTab: 'records',
      recordLoading: false,
      indexLoading: false,
      enrichmentLoading: false,
      recordTable: [],
      indexTable: [],
      enrichmentVisible: false,
      enrichmentData: {
        record: null,
        index: null,
        food_intersections: []
      },
      recordFilters: {
        microorganism: '',
        relative_abundance_change: '',
        significance_level: '',
        experimental_evidence: '',
        min_score: 0
      },
      recordPagination: {
        currentPage: 1,
        pageSize: 20,
        total: 0
      },
      recordSort: {
        prop: 'relevance_score',
        order: 'descending'
      },
      indexFilters: {
        q: '',
        curation_status: '',
        gut_relevance: '',
        mapped_only: true,
        food_use_only: false
      },
      indexPagination: {
        page: 1,
        page_size: 20,
        total: 0
      }
    }
  },
  methods: {
    async loadRecordData() {
      this.recordLoading = true
      try {
        const response = await microorganismsApi.getList({
          page: this.recordPagination.currentPage,
          page_size: this.recordPagination.pageSize,
          ...this.recordFilters,
          sort_by: this.recordSort.prop,
          sort_order: this.recordSort.order
        })
        if (response.success) {
          this.recordTable = response.data
          this.recordPagination.total = response.pagination.total
        } else {
          this.$message.error(`加载文献记录失败: ${response.error}`)
        }
      } catch (error) {
        console.error('加载文献记录失败:', error)
        this.$message.error('加载文献记录失败')
      } finally {
        this.recordLoading = false
      }
    },

    async loadIndexData() {
      this.indexLoading = true
      try {
        const response = await curationApi.getIndex({
          ...this.indexFilters,
          page: this.indexPagination.page,
          page_size: this.indexPagination.page_size
        })
        if (response.success) {
          this.indexTable = response.data
          this.indexPagination = response.pagination
        } else {
          this.$message.error(`加载标准化索引失败: ${response.error}`)
        }
      } catch (error) {
        console.error('加载标准化索引失败:', error)
        this.$message.error('加载标准化索引失败')
      } finally {
        this.indexLoading = false
      }
    },

    handleTabSwitch() {
      if (this.activeTab === 'index' && !this.indexTable.length) {
        this.loadIndexData()
      }
    },

    applyRecordFilters() {
      this.recordPagination.currentPage = 1
      this.loadRecordData()
    },

    resetRecordFilters() {
      this.recordFilters = {
        microorganism: '',
        relative_abundance_change: '',
        significance_level: '',
        experimental_evidence: '',
        min_score: 0
      }
      this.recordPagination.currentPage = 1
      this.loadRecordData()
    },

    applyIndexFilters() {
      this.indexPagination.page = 1
      this.loadIndexData()
    },

    resetIndexFilters() {
      this.indexFilters = {
        q: '',
        curation_status: '',
        gut_relevance: '',
        mapped_only: true,
        food_use_only: false
      }
      this.indexPagination.page = 1
      this.loadIndexData()
    },

    handleRecordPageChange(page) {
      this.recordPagination.currentPage = page
      this.loadRecordData()
    },

    handleRecordPageSizeChange(size) {
      this.recordPagination.pageSize = size
      this.recordPagination.currentPage = 1
      this.loadRecordData()
    },

    handleRecordSort({ prop, order }) {
      this.recordSort.prop = prop || 'relevance_score'
      this.recordSort.order = order || 'descending'
      this.loadRecordData()
    },

    handleIndexPageChange(page) {
      this.indexPagination.page = page
      this.loadIndexData()
    },

    goToProfile(name) {
      this.$router.push({
        name: 'MicroorganismProfile',
        query: { name }
      })
    },

    openDoiUrl(url) {
      if (url) {
        window.open(url, '_blank')
      } else {
        this.$message.warning('该记录暂无原文链接')
      }
    },

    openAssemblyPage(taxid) {
      if (taxid) {
        window.open(`https://www.ncbi.nlm.nih.gov/assembly/?term=txid${taxid}[Organism:exp]`, '_blank')
      }
    },

    openNuccore16sPage(taxid) {
      if (taxid) {
        window.open(`https://www.ncbi.nlm.nih.gov/nuccore/?term=txid${taxid}[Organism:exp]+AND+16S[All+Fields]`, '_blank')
      }
    },

    getChangeText(change) {
      const map = {
        increased: '增加',
        decreased: '减少',
        no_change: '无明显变化',
        unknown: '未知'
      }
      return map[change] || change || '-'
    },

    getSignificanceText(level) {
      const map = {
        significant: '显著',
        not_significant: '不显著',
        unknown: '未知',
        unclear: '不明确'
      }
      return map[level] || level || '-'
    },

    getSignificanceType(level) {
      const map = {
        significant: 'success',
        not_significant: 'warning',
        unknown: 'info',
        unclear: 'info'
      }
      return map[level] || 'info'
    },

    getCurationText(status) {
      const map = {
        high_confidence: '高可信',
        moderate_confidence: '中等可信',
        needs_manual_review: '需人工复核',
        excluded_from_rigorous_core: '排除'
      }
      return map[status] || status || '-'
    },

    getCurationType(status) {
      const map = {
        high_confidence: 'success',
        moderate_confidence: 'warning',
        needs_manual_review: 'info',
        excluded_from_rigorous_core: 'danger'
      }
      return map[status] || 'info'
    },

    getGutRelevanceText(value) {
      const map = {
        gut_related: '肠道相关',
        gut_related_but_low_resolution: '肠道相关但分辨率低',
        possible_non_gut_origin: '疑似非肠道来源',
        not_a_standard_taxon: '不是标准分类单元',
        uncertain: '待确认'
      }
      return map[value] || value || '-'
    },

    getScopeText(scope) {
      const map = {
        direct_food_use: '直接食品使用',
        infant_food_use: '婴幼儿食品',
        qps_safety_reference: 'QPS 安全参考',
        production_purpose_only: '仅生产用途'
      }
      return map[scope] || scope || '-'
    },

    getMatchLevelText(level) {
      const map = {
        exact_taxid: 'TaxID 一致',
        taxid_and_strain_signature: 'TaxID + 菌株签名'
      }
      return map[level] || level || '-'
    },

    formatCount(value) {
      return value === null || value === undefined ? '-' : value
    }
  },
  async mounted() {
    await this.loadRecordData()
  }
}
</script>

<style scoped>
.microorganisms-page {
  min-height: 100vh;
  background: #f4f7fb;
}

.main-content {
  padding-top: 74px;
}

.page-header {
  padding: 3rem 0 2rem;
  background:
    radial-gradient(circle at top left, rgba(18, 102, 141, 0.2), transparent 26%),
    linear-gradient(135deg, #163851 0%, #22638f 52%, #e6eff6 160%);
  color: #fff;
}

.eyebrow {
  display: inline-block;
  margin-bottom: 0.9rem;
  text-transform: uppercase;
  letter-spacing: 0.12em;
  font-size: 0.82rem;
  font-weight: 700;
  color: rgba(255, 255, 255, 0.78);
}

.title-block h1 {
  margin: 0 0 0.9rem;
  font-size: 2.3rem;
}

.title-block p {
  max-width: 860px;
  line-height: 1.8;
  margin: 0;
  color: rgba(255, 255, 255, 0.9);
}

.content-section {
  padding: 2rem 0 3rem;
}

.tab-card {
  border: none;
  border-radius: 24px;
  box-shadow: 0 16px 40px rgba(15, 41, 64, 0.08);
}

.filter-form {
  margin-bottom: 1rem;
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
  margin-top: 1rem;
}

.source-tag-wrap {
  display: flex;
  gap: 0.4rem;
  flex-wrap: wrap;
}

.muted-text {
  color: #7a8d9d;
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

.drawer-body {
  padding: 1.5rem;
  background: #f8fbfe;
  min-height: 100%;
}

.drawer-head h2 {
  margin: 0.3rem 0 0.6rem;
  font-size: 1.75rem;
  color: #1d2e3c;
}

.drawer-head p {
  margin: 0 0 1rem;
  line-height: 1.7;
  color: #607384;
}

.drawer-card {
  margin-bottom: 1rem;
  border: none;
  border-radius: 20px;
  box-shadow: 0 14px 32px rgba(17, 46, 72, 0.07);
}

.drawer-card h3 {
  margin: 0 0 1rem;
  color: #203241;
}

.drawer-loading {
  padding-top: 1rem;
}

@media (max-width: 768px) {
  .title-block h1 {
    font-size: 1.8rem;
  }
}
</style>
