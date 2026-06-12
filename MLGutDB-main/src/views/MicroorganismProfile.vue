<template>
  <div class="microorganism-profile-page">
    <SimpleHeader />

    <main class="main-content">
      <section class="hero-section">
        <div class="container">
          <div class="hero-head">
            <div>
              <span class="eyebrow">Microorganism Profile</span>
              <h1>{{ originalName || '微生物详情' }}</h1>
              <p>
                详情页以原始数据库菌名为入口，同时展示标准化 TaxID、文献证据特征、
                以及整合自 NCBI Taxonomy、Assembly、Nucleotide、BioSample、BioProject 的官方数据。
              </p>
            </div>
            <el-button @click="$router.push('/microorganisms')" icon="el-icon-back">返回列表</el-button>
          </div>

          <div v-if="profileData.index" class="hero-tags">
            <el-tag size="medium" type="success">{{ getCurationText(profileData.index.curation_status) }}</el-tag>
            <el-tag size="medium" effect="plain">{{ profileData.index.canonical_name || '未映射标准名' }}</el-tag>
            <el-tag size="medium" effect="plain">TaxID {{ profileData.index.taxid || '-' }}</el-tag>
            <el-tag size="medium" effect="plain">{{ profileData.index.rank || '未定级' }}</el-tag>
          </div>
        </div>
      </section>

      <section class="content-section">
        <div class="container">
          <div v-if="loading" class="loading-wrap">
            <el-skeleton :rows="12" animated />
          </div>

          <el-alert
            v-else-if="error"
            :title="error"
            type="error"
            :closable="false"
            show-icon
          />

          <template v-else>
            <div class="metrics-grid" v-if="profileData.profile">
              <article class="metric-card">
                <span class="metric-label">文献记录</span>
                <span class="metric-value">{{ (profileData.profile.record_ids && profileData.profile.record_ids.length) || 0 }}</span>
              </article>
              <article class="metric-card">
                <span class="metric-label">PubMed 文献</span>
                <span class="metric-value">{{ (profileData.profile.pubmed_ids && profileData.profile.pubmed_ids.length) || 0 }}</span>
              </article>
              <article class="metric-card">
                <span class="metric-label">显著性比例</span>
                <span class="metric-value">{{ formatRatio(profileData.profile.significant_ratio) }}</span>
              </article>
              <article class="metric-card">
                <span class="metric-label">实验支持比例</span>
                <span class="metric-value">{{ formatRatio(profileData.profile.evidence_ratio) }}</span>
              </article>
              <article class="metric-card">
                <span class="metric-label">官方交集命中</span>
                <span class="metric-value">
                  {{ (profileData.profile.direct_food_use_hits || 0) + (profileData.profile.infant_food_use_hits || 0) + (profileData.profile.qps_reference_hits || 0) }}
                </span>
              </article>
              <article class="metric-card">
                <span class="metric-label">共识方向</span>
                <span class="metric-value">{{ getConsensusText(profileData.profile.consensus_direction) }}</span>
              </article>
            </div>

            <div class="page-grid">
              <div class="main-column">
                <el-card class="panel-card">
                  <div slot="header" class="panel-head">
                    <span>标准化结果</span>
                  </div>
                  <el-descriptions :column="2" border v-if="profileData.index">
                    <el-descriptions-item label="原始菌名">{{ originalName }}</el-descriptions-item>
                    <el-descriptions-item label="标准名">{{ profileData.index.canonical_name || '-' }}</el-descriptions-item>
                    <el-descriptions-item label="TaxID">{{ profileData.index.taxid || '-' }}</el-descriptions-item>
                    <el-descriptions-item label="分类等级">{{ profileData.index.rank || '-' }}</el-descriptions-item>
                    <el-descriptions-item label="权威数据库入口" :span="2">
                      <AuthorityLinksDropdown
                        v-if="profileData.index.taxid || profileData.index.canonical_name || originalName"
                        :taxid="profileData.index.taxid"
                        :canonical-name="profileData.index.canonical_name"
                        :original-name="originalName"
                        text="打开权威数据库入口"
                        size="mini"
                      />
                      <span v-else>-</span>
                    </el-descriptions-item>
                    <el-descriptions-item label="审查等级">{{ getCurationText(profileData.index.curation_status) }}</el-descriptions-item>
                    <el-descriptions-item label="肠道相关性">{{ getGutRelevanceText(profileData.index.gut_relevance) }}</el-descriptions-item>
                    <el-descriptions-item label="匹配方式">{{ getMatchStatusText(profileData.index.match_status) }}</el-descriptions-item>
                    <el-descriptions-item label="匹配查询">{{ profileData.index.matched_query || '-' }}</el-descriptions-item>
                    <el-descriptions-item label="审查说明" :span="2">{{ profileData.index.review_note || '-' }}</el-descriptions-item>
                  </el-descriptions>
                  <el-empty v-else description="当前没有标准化结果" />
                </el-card>

                <el-card class="panel-card">
                  <div slot="header" class="panel-head">
                    <span>研究特征档案</span>
                  </div>
                  <template v-if="profileData.profile">
                    <el-descriptions :column="2" border>
                      <el-descriptions-item label="平均相关评分">{{ formatScore(profileData.profile.mean_relevance_score) }}</el-descriptions-item>
                      <el-descriptions-item label="最高相关评分">{{ formatScore(profileData.profile.max_relevance_score) }}</el-descriptions-item>
                      <el-descriptions-item label="主要通路">{{ profileData.profile.primary_pathway || '-' }}</el-descriptions-item>
                      <el-descriptions-item label="主要代谢物">{{ profileData.profile.primary_metabolite || '-' }}</el-descriptions-item>
                      <el-descriptions-item label="国家数">{{ profileData.profile.country_count || 0 }}</el-descriptions-item>
                      <el-descriptions-item label="期刊数">{{ profileData.profile.journal_count || 0 }}</el-descriptions-item>
                    </el-descriptions>

                    <div class="distribution-grid">
                      <div class="distribution-block">
                        <h3>国家分布</h3>
                        <div class="tag-wrap">
                          <el-tag
                            v-for="item in profileData.profile.country_distribution"
                            :key="`country-${item.label}`"
                            size="mini"
                            effect="plain"
                          >
                            {{ item.label }} · {{ item.count }}
                          </el-tag>
                        </div>
                      </div>
                      <div class="distribution-block">
                        <h3>期刊分布</h3>
                        <div class="tag-wrap">
                          <el-tag
                            v-for="item in profileData.profile.journal_distribution"
                            :key="`journal-${item.label}`"
                            size="mini"
                            effect="plain"
                          >
                            {{ item.label }} · {{ item.count }}
                          </el-tag>
                        </div>
                      </div>
                      <div class="distribution-block">
                        <h3>通路分布</h3>
                        <div class="tag-wrap">
                          <el-tag
                            v-for="item in profileData.profile.pathway_distribution"
                            :key="`pathway-${item.label}`"
                            size="mini"
                            effect="plain"
                          >
                            {{ item.count }}
                          </el-tag>
                          <div
                            v-for="item in profileData.profile.pathway_distribution"
                            :key="`pathway-text-${item.label}`"
                            class="distribution-text"
                          >
                            {{ item.label }}
                          </div>
                        </div>
                      </div>
                      <div class="distribution-block">
                        <h3>代谢物分布</h3>
                        <div class="tag-wrap">
                          <el-tag
                            v-for="item in profileData.profile.metabolite_distribution"
                            :key="`metabolite-${item.label}`"
                            size="mini"
                            effect="plain"
                          >
                            {{ item.label }} · {{ item.count }}
                          </el-tag>
                        </div>
                      </div>
                    </div>
                  </template>
                  <el-empty v-else description="当前没有特征档案" />
                </el-card>

                <el-card class="panel-card">
                  <div slot="header" class="panel-head">
                    <span>官方数据库整合</span>
                  </div>
                  <template v-if="profileData.external_profile">
                    <div class="metrics-grid compact">
                      <article class="metric-card subtle">
                        <span class="metric-label">Assembly</span>
                        <span class="metric-value">{{ profileData.external_profile.assembly_count || 0 }}</span>
                      </article>
                      <article class="metric-card subtle">
                        <span class="metric-label">Nucleotide</span>
                        <span class="metric-value">{{ profileData.external_profile.nuccore_total_count || 0 }}</span>
                      </article>
                      <article class="metric-card subtle">
                        <span class="metric-label">16S / marker</span>
                        <span class="metric-value">{{ profileData.external_profile.nuccore_16s_count || 0 }}</span>
                      </article>
                      <article class="metric-card subtle">
                        <span class="metric-label">BioSample</span>
                        <span class="metric-value">{{ profileData.external_profile.biosample_count || 0 }}</span>
                      </article>
                      <article class="metric-card subtle">
                        <span class="metric-label">BioProject</span>
                        <span class="metric-value">{{ profileData.external_profile.bioproject_count || 0 }}</span>
                      </article>
                    </div>

                    <div class="external-link-row">
                      <AuthorityLinksDropdown
                        :taxid="profileData.external_profile.taxid || profileData.index?.taxid"
                        :canonical-name="profileData.index?.canonical_name"
                        :original-name="originalName"
                        text="打开权威数据库入口"
                        size="mini"
                      />
                      <el-button
                        v-if="markerSequenceUrl"
                        size="mini"
                        plain
                        @click="openLink(markerSequenceUrl)"
                      >
                        16S / marker 快速检索
                      </el-button>
                    </div>

                    <div class="subsection">
                      <h3>代表性 Assembly 记录</h3>
                      <el-table :data="profileData.external_profile.representative_assemblies" size="small">
                        <el-table-column prop="assembly_accession" label="Accession" width="150" />
                        <el-table-column prop="assembly_name" label="Assembly 名称" min-width="180" />
                        <el-table-column prop="assembly_status" label="状态" width="140" />
                        <el-table-column prop="submitter" label="提交机构" min-width="220" show-overflow-tooltip />
                      </el-table>
                    </div>

                    <div class="subsection">
                      <h3>代表性 16S / 核酸记录</h3>
                      <el-table :data="profileData.external_profile.representative_16s_sequences" size="small">
                        <el-table-column prop="accession_version" label="Accession" width="150" />
                        <el-table-column prop="title" label="标题" min-width="260" show-overflow-tooltip />
                        <el-table-column prop="host" label="宿主" width="140" />
                        <el-table-column prop="country" label="国家/地区" width="140" />
                        <el-table-column prop="isolation_source" label="分离来源" min-width="160" show-overflow-tooltip />
                      </el-table>
                    </div>

                    <div class="subsection">
                      <h3>代表性 BioSample</h3>
                      <el-table :data="profileData.external_profile.representative_biosamples" size="small">
                        <el-table-column prop="accession" label="BioSample" width="150" />
                        <el-table-column prop="host" label="宿主" width="140" />
                        <el-table-column prop="geo_loc_name" label="地理来源" width="140" />
                        <el-table-column prop="isolation_source" label="分离来源" min-width="160" show-overflow-tooltip />
                        <el-table-column prop="sample_type" label="样本类型" width="140" />
                      </el-table>
                    </div>

                    <div class="subsection">
                      <h3>代表性 BioProject</h3>
                      <el-table :data="profileData.external_profile.representative_bioprojects" size="small">
                        <el-table-column prop="project_accession" label="BioProject" width="150" />
                        <el-table-column prop="title" label="标题" min-width="280" show-overflow-tooltip />
                        <el-table-column prop="project_data_type" label="数据类型" width="140" />
                        <el-table-column prop="submitter_organization" label="提交机构" min-width="220" show-overflow-tooltip />
                      </el-table>
                    </div>
                  </template>
                  <el-empty v-else description="尚未生成官方数据库整合结果" />
                </el-card>
              </div>

              <div class="side-column">
                <el-card class="panel-card">
                  <div slot="header" class="panel-head">
                    <span>官方目录交集</span>
                  </div>
                  <div class="tag-wrap" v-if="profileData.food_intersections && profileData.food_intersections.length">
                    <el-tag
                      v-for="item in profileData.food_intersections"
                      :key="`${item.source_key}-${item.official_name}`"
                      size="mini"
                      effect="plain"
                    >
                      {{ item.source_name }} · {{ getMatchLevelText(item.match_level) }}
                    </el-tag>
                    <div
                      v-for="item in profileData.food_intersections"
                      :key="`${item.source_key}-${item.official_name}-detail`"
                      class="distribution-text"
                    >
                      {{ item.official_name }} | {{ getScopeText(item.application_scope) }}
                    </div>
                  </div>
                  <el-empty v-else description="没有严格的官方目录交集" />
                </el-card>

                <el-card class="panel-card">
                  <div slot="header" class="panel-head">
                    <span>支持记录</span>
                  </div>
                  <el-table :data="profileData.supporting_records" size="small">
                    <el-table-column prop="pubmed_id" label="PubMed" width="110">
                      <template #default="scope">
                        <el-link
                          v-if="scope.row.pubmed_id"
                          :href="`https://pubmed.ncbi.nlm.nih.gov/${scope.row.pubmed_id}/`"
                          target="_blank"
                          type="primary"
                        >
                          {{ scope.row.pubmed_id }}
                        </el-link>
                        <span v-else>-</span>
                      </template>
                    </el-table-column>
                    <el-table-column prop="relative_abundance_change" label="方向" width="90">
                      <template #default="scope">
                        {{ getChangeText(scope.row.relative_abundance_change) }}
                      </template>
                    </el-table-column>
                    <el-table-column prop="relevance_score" label="评分" width="80" />
                    <el-table-column prop="main_pathway" label="机制摘要" min-width="180" show-overflow-tooltip />
                  </el-table>
                </el-card>
              </div>
            </div>
          </template>
        </div>
      </section>
    </main>
  </div>
</template>

<script>
import SimpleHeader from '@/components/SimpleHeader.vue'
import AuthorityLinksDropdown from '@/components/AuthorityLinksDropdown.vue'
import { microorganismsApi } from '@/api/microorganisms'

export default {
  name: 'MicroorganismProfile',
  components: {
    SimpleHeader,
    AuthorityLinksDropdown
  },
  data() {
    return {
      loading: false,
      error: '',
      profileData: {
        index: null,
        profile: null,
        external_profile: null,
        food_intersections: [],
        supporting_records: []
      }
    }
  },
  computed: {
    originalName() {
      return this.$route.query.name || ''
    },

    markerSequenceUrl() {
      const taxid = this.profileData.external_profile?.taxid || this.profileData.index?.taxid
      if (!taxid) {
        return ''
      }

      return `https://www.ncbi.nlm.nih.gov/nuccore/?term=${encodeURIComponent(`txid${taxid}[Organism:exp] AND 16S[All Fields]`)}`
    }
  },
  watch: {
    '$route.query.name': {
      immediate: true,
      handler() {
        this.loadProfile()
      }
    }
  },
  methods: {
    async loadProfile() {
      this.profileData = {
        index: null,
        profile: null,
        external_profile: null,
        food_intersections: [],
        supporting_records: []
      }
      if (!this.originalName) {
        this.error = '缺少微生物名称参数'
        return
      }
      this.loading = true
      this.error = ''
      try {
        const response = await microorganismsApi.getProfile(this.originalName)
        if (response.success) {
          this.profileData = response.data
        } else {
          this.error = response.error || '加载微生物详情失败'
        }
      } catch (error) {
        console.error('加载微生物详情失败:', error)
        this.error = error.message || '加载微生物详情失败'
      } finally {
        this.loading = false
      }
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

    getMatchStatusText(value) {
      const map = {
        preferred_taxid_exact: '原始 ID 校验后精确命中',
        preferred_taxid_synonym: '原始 ID 校验后同义名命中',
        exact_scientific_name: '标准学名精确命中',
        exact_or_synonym_name: '标准名/同义名检索命中',
        exact_synonym_name: '同义名精确命中',
        not_mapped: '未映射'
      }
      return map[value] || value || '-'
    },

    getConsensusText(value) {
      const map = {
        increased_only: '仅增加',
        decreased_only: '仅减少',
        mixed_direction: '增加和减少均有',
        unclear: '不明确'
      }
      return map[value] || value || '-'
    },

    getMatchLevelText(value) {
      const map = {
        exact_taxid: 'TaxID 一致',
        taxid_and_strain_signature: 'TaxID + 菌株签名'
      }
      return map[value] || value || '-'
    },

    getScopeText(value) {
      const map = {
        direct_food_use: '直接食品使用',
        infant_food_use: '婴幼儿食品',
        qps_safety_reference: 'QPS 安全参考',
        production_purpose_only: '仅生产用途'
      }
      return map[value] || value || '-'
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

    formatRatio(value) {
      if (value === null || value === undefined) return '-'
      return `${(value * 100).toFixed(1)}%`
    },

    formatScore(value) {
      if (value === null || value === undefined) return '-'
      return Number(value).toFixed(1)
    },

    openLink(url) {
      if (url) {
        window.open(url, '_blank')
      }
    }
  }
}
</script>

<style scoped>
.microorganism-profile-page {
  min-height: 100vh;
  background: #f4f7fb;
}

.main-content {
  padding-top: 74px;
}

.hero-section {
  padding: 3rem 0 2rem;
  background:
    radial-gradient(circle at top left, rgba(28, 107, 140, 0.2), transparent 30%),
    linear-gradient(135deg, #17354b 0%, #236790 45%, #eef4f8 160%);
  color: #fff;
}

.hero-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 1rem;
}

.eyebrow {
  display: inline-block;
  margin-bottom: 0.8rem;
  text-transform: uppercase;
  letter-spacing: 0.12em;
  font-size: 0.82rem;
  font-weight: 700;
  color: rgba(255, 255, 255, 0.76);
}

.hero-head h1 {
  margin: 0 0 0.8rem;
  font-size: 2.4rem;
}

.hero-head p {
  margin: 0;
  max-width: 860px;
  line-height: 1.8;
  color: rgba(255, 255, 255, 0.9);
}

.hero-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
  margin-top: 1.2rem;
}

.content-section {
  padding: 2rem 0 3rem;
}

.loading-wrap {
  background: #fff;
  border-radius: 20px;
  padding: 1.5rem;
}

.metrics-grid {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 1rem;
  margin-bottom: 1.2rem;
}

.metrics-grid.compact {
  grid-template-columns: repeat(5, minmax(0, 1fr));
}

.metric-card {
  background: #fff;
  border-radius: 18px;
  padding: 1.1rem 1rem;
  box-shadow: 0 12px 28px rgba(18, 47, 72, 0.06);
}

.metric-card.subtle {
  background: #f8fbfe;
}

.metric-label {
  display: block;
  color: #688090;
  font-size: 0.92rem;
}

.metric-value {
  display: block;
  margin-top: 0.45rem;
  font-size: 1.35rem;
  font-weight: 800;
  color: #1e3342;
}

.page-grid {
  display: grid;
  grid-template-columns: minmax(0, 2fr) minmax(320px, 1fr);
  gap: 1rem;
}

.panel-card {
  border: none;
  border-radius: 20px;
  margin-bottom: 1rem;
  box-shadow: 0 14px 34px rgba(18, 47, 72, 0.07);
}

.panel-head {
  font-weight: 700;
  color: #1f3443;
}

.distribution-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1rem;
  margin-top: 1rem;
}

.distribution-block h3,
.subsection h3 {
  margin: 0 0 0.8rem;
  font-size: 1rem;
  color: #223645;
}

.tag-wrap {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.distribution-text {
  width: 100%;
  color: #5e7383;
  line-height: 1.6;
  font-size: 0.92rem;
}

.subsection {
  margin-top: 1rem;
}

.external-link-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
  margin: 1rem 0 0.4rem;
}

@media (max-width: 1200px) {
  .metrics-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .metrics-grid.compact {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 960px) {
  .page-grid {
    grid-template-columns: 1fr;
  }

  .distribution-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .hero-head {
    flex-direction: column;
  }

  .hero-head h1 {
    font-size: 1.9rem;
  }

  .metrics-grid,
  .metrics-grid.compact {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
