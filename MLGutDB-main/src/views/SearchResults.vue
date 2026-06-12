<template>
  <div class="search-results-page">
    <Header />

    <main class="main-content">
      <!-- 搜索栏区域 -->
      <section class="search-section">
        <div class="container">
          <div class="search-header">
            <h1 class="search-title">微生物数据搜索</h1>
            <p class="search-subtitle">探索阿尔茨海默病相关的肠道微生物数据</p>
          </div>

          <!-- 搜索框 -->
          <div class="search-box-container">
            <div class="search-box">
              <div class="search-input">
                <input
                    v-model="searchQuery"
                    type="text"
                    placeholder="搜索微生物名称、代谢通路、代谢产物等..."
                    @keyup.enter="performSearch"
                >
                <button class="search-btn" @click="performSearch">
                  <i class="el-icon-search"></i>
                  搜索
                </button>
              </div>
            </div>
          </div>

          <!-- 快速筛选 -->
          <div class="quick-filters">
            <button
                v-for="filter in quickFilters"
                :key="filter.id"
                class="quick-filter-btn"
                :class="{ active: quickFilter === filter.id }"
                @click="setQuickFilter(filter.id)"
            >
              {{ filter.name }}
            </button>
          </div>

          <!-- 搜索统计 -->
          <div class="search-stats" v-if="searchQuery">
            <span class="stats-text">找到 {{ totalResults }} 条相关结果</span>
            <span class="query-text">搜索词: "{{ searchQuery }}"</span>
          </div>
        </div>
      </section>

      <!-- 搜索结果内容 -->
      <section class="results-section">
        <div class="container">
          <!-- 筛选器 -->
          <div class="filters-section" v-if="hasResults">
            <div class="filter-group">
              <span class="filter-label">丰度变化:</span>
              <button
                  v-for="filter in abundanceFilters"
                  :key="filter.id"
                  class="filter-btn"
                  :class="{ active: abundanceFilter === filter.id }"
                  @click="setAbundanceFilter(filter.id)"
              >
                {{ filter.name }}
              </button>
            </div>

            <div class="filter-group">
              <span class="filter-label">显著性:</span>
              <button
                  v-for="filter in significanceFilters"
                  :key="filter.id"
                  class="filter-btn"
                  :class="{ active: significanceFilter === filter.id }"
                  @click="setSignificanceFilter(filter.id)"
              >
                {{ filter.name }}
              </button>
            </div>

            <div class="sort-group">
              <span class="sort-label">排序:</span>
              <select v-model="sortBy" class="sort-select" @change="performSearch">
                <option value="relevance_score">相关性评分</option>
                <option value="microorganism">微生物名称</option>
              </select>
            </div>
          </div>

          <!-- 结果列表 -->
          <div class="results-list" v-if="hasResults">
            <div
                v-for="result in paginatedResults"
                :key="result.id"
                class="result-item"
                @click="viewMicroorganismDetail(result)"
            >
              <div class="result-icon">
                <i :class="getMicroorganismIcon(result.relative_abundance_change)"></i>
              </div>
              <div class="result-content">
                <h3 class="result-title">{{ result.microorganism }}</h3>
                <p class="result-description">
                  <span v-if="result.main_pathway">代谢通路: {{ result.main_pathway }}</span>
                  <span v-if="result.main_metabolite"> | 代谢产物: {{ result.main_metabolite }}</span>
                </p>
                <div class="result-meta">
                  <span class="meta-item">
                    <i class="el-icon-trend-charts"></i>
                    {{ result.relative_abundance_change === 'increased' ? '丰度增加' : '丰度减少' }}
                  </span>
                  <span class="meta-item">
                    <i class="el-icon-star"></i>
                    评分: {{ result.relevance_score }}
                  </span>
                  <span class="meta-item" :class="getSignificanceClass(result.significance_level)">
                    <i class="el-icon-warning"></i>
                    {{ getSignificanceText(result.significance_level) }}
                  </span>
                  <span class="meta-item">
                    <i class="el-icon-document"></i>
                    {{ result.experimental_evidence === 'yes' ? '有实验支持' : '无实验支持' }}
                  </span>
                </div>
                <div v-if="result.microorganism_id" class="result-id">
                  微生物ID: {{ result.microorganism_id }}
                </div>
              </div>
              <div class="result-arrow">
                <i class="el-icon-arrow-right"></i>
              </div>
            </div>
          </div>

          <!-- 分页 -->
          <div class="pagination" v-if="totalPages > 1 && hasResults">
            <button
                class="page-btn"
                :disabled="currentPage === 1"
                @click="changePage(currentPage - 1)"
            >
              <i class="el-icon-arrow-left"></i>
            </button>

            <button
                v-for="page in visiblePages"
                :key="page"
                class="page-btn"
                :class="{ active: currentPage === page }"
                @click="changePage(page)"
            >
              {{ page }}
            </button>

            <button
                class="page-btn"
                :disabled="currentPage === totalPages"
                @click="changePage(currentPage + 1)"
            >
              <i class="el-icon-arrow-right"></i>
            </button>
          </div>

          <!-- 无结果提示 -->
          <div v-if="searchQuery && !hasResults" class="no-results">
            <div class="no-results-icon">
              <i class="el-icon-search"></i>
            </div>
            <h3>未找到相关微生物数据</h3>
            <p>请尝试使用其他关键词或调整搜索条件</p>
            <button class="back-btn" @click="resetSearch">
              重新搜索
            </button>
          </div>

          <!-- 初始状态提示 -->
          <div v-if="!searchQuery" class="initial-state">
            <div class="initial-icon">
              <i class="el-icon-search"></i>
            </div>
            <h3>请输入搜索关键词</h3>
            <p>在搜索框中输入微生物名称、代谢通路或代谢产物进行搜索</p>
            <div class="search-tips">
              <h4>搜索提示：</h4>
              <ul>
                <li>可以搜索微生物名称，如："Bacteroides"、"Escherichia"</li>
                <li>可以搜索代谢通路，如："短链脂肪酸"、"色氨酸代谢"</li>
                <li>可以搜索代谢产物，如："丁酸盐"、"LPS"</li>
              </ul>
            </div>
          </div>
        </div>
      </section>
    </main>

  </div>
</template>

<script>
import Header from '@/components/Header.vue'
import Footer from '@/components/Footer.vue'
import { searchApi } from '@/api/search'

export default {
  name: 'SearchResults',
  components: {
    Header,
    Footer
  },
  data() {
    return {
      searchQuery: '',
      quickFilter: 'all',
      abundanceFilter: 'all',
      significanceFilter: 'all',
      sortBy: 'relevance_score',
      currentPage: 1,
      itemsPerPage: 10,

      // 快速筛选
      quickFilters: [
        { id: 'all', name: '全部' },
        { id: 'significant', name: '显著相关' },
        { id: 'increased', name: '丰度增加' },
        { id: 'decreased', name: '丰度减少' }
      ],

      // 丰度变化筛选
      abundanceFilters: [
        { id: 'all', name: '全部' },
        { id: 'increased', name: '增加' },
        { id: 'decreased', name: '减少' }
      ],

      // 显著性筛选
      significanceFilters: [
        { id: 'all', name: '全部' },
        { id: 'significant', name: '显著' },
        { id: 'unclear', name: '不明确' },
        { id: 'unknown', name: '未知' }
      ],

      // 搜索结果
      searchResults: [],
      loading: false
    }
  },
  computed: {
    // 筛选后的结果
    filteredResults() {
      let results = this.searchResults

      // 快速筛选
      if (this.quickFilter === 'significant') {
        results = results.filter(item =>
            item.significance_level === 'significant' &&
            item.experimental_evidence === 'yes'
        )
      } else if (this.quickFilter === 'increased') {
        results = results.filter(item => item.relative_abundance_change === 'increased')
      } else if (this.quickFilter === 'decreased') {
        results = results.filter(item => item.relative_abundance_change === 'decreased')
      }

      // 丰度变化筛选
      if (this.abundanceFilter !== 'all') {
        results = results.filter(item => item.relative_abundance_change === this.abundanceFilter)
      }

      // 显著性筛选
      if (this.significanceFilter !== 'all') {
        results = results.filter(item => item.significance_level === this.significanceFilter)
      }

      // 排序
      if (this.sortBy === 'relevance_score') {
        results.sort((a, b) => b.relevance_score - a.relevance_score)
      } else if (this.sortBy === 'microorganism') {
        results.sort((a, b) => a.microorganism.localeCompare(b.microorganism))
      }

      return results
    },

    // 分页后的结果
    paginatedResults() {
      const start = (this.currentPage - 1) * this.itemsPerPage
      const end = start + this.itemsPerPage
      return this.filteredResults.slice(start, end)
    },

    totalResults() {
      return this.filteredResults.length
    },

    totalPages() {
      return Math.ceil(this.filteredResults.length / this.itemsPerPage)
    },

    visiblePages() {
      const pages = []
      const start = Math.max(1, this.currentPage - 2)
      const end = Math.min(this.totalPages, start + 4)

      for (let i = start; i <= end; i++) {
        pages.push(i)
      }
      return pages
    },

    hasResults() {
      return this.searchQuery && this.filteredResults.length > 0
    }
  },
  methods: {
    async performSearch() {
      if (!this.searchQuery.trim()) {
        this.$message.warning('请输入搜索关键词')
        return
      }

      this.loading = true
      try {
        console.log('=== 开始搜索 ===')
        console.log('搜索关键词:', this.searchQuery)

        const params = {
          q: this.searchQuery,  // 使用 q 参数而不是 microorganism
          page_size: 1000
        }

        console.log('搜索API请求参数:', params)

        const response = await searchApi.searchMicroorganisms(params)
        console.log('搜索API响应:', response)

        if (response.success) {
          this.searchResults = response.data
          this.currentPage = 1
          console.log('搜索结果数量:', this.searchResults.length)

          if (this.searchResults.length === 0) {
            this.$message.info('未找到相关数据')
          } else {
            this.$message.success(`找到 ${this.searchResults.length} 条结果`)
          }
        } else {
          this.$message.error('搜索失败: ' + response.error)
        }
      } catch (error) {
        console.error('搜索错误:', error)
        this.$message.error('搜索失败: ' + error.message)
      } finally {
        this.loading = false
      }
    },

    setQuickFilter(filterId) {
      this.quickFilter = filterId
      this.currentPage = 1
    },

    setAbundanceFilter(filterId) {
      this.abundanceFilter = filterId
      this.currentPage = 1
    },

    setSignificanceFilter(filterId) {
      this.significanceFilter = filterId
      this.currentPage = 1
    },

    changePage(page) {
      this.currentPage = page
      window.scrollTo({ top: 0, behavior: 'smooth' })
    },

    viewMicroorganismDetail(result) {
      // 跳转到微生物详情页面或显示详情对话框
      this.$router.push({
        path: '/microorganisms',
        query: { highlight: result.id }
      })
    },

    resetSearch() {
      this.searchQuery = ''
      this.searchResults = []
      this.quickFilter = 'all'
      this.abundanceFilter = 'all'
      this.significanceFilter = 'all'
      this.currentPage = 1
    },

    // 工具函数
    getMicroorganismIcon(abundanceChange) {
      return abundanceChange === 'increased' ? 'el-icon-top' : 'el-icon-bottom'
    },

    getSignificanceClass(level) {
      const classes = {
        significant: 'significant',
        unclear: 'unclear',
        unknown: 'unknown'
      }
      return classes[level] || 'unknown'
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
  mounted() {
    // 从路由参数获取搜索词
    const query = this.$route.query.q
    if (query) {
      this.searchQuery = query
      this.performSearch()
    }
  }
}
</script>

<style scoped>
.search-results-page {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.main-content {
  flex: 1;
}

/* 搜索区域 */
.search-section {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  /* ✅ 不用 margin-top，避免上面露白 */
  margin-top: 0;
  padding: calc(4rem + 70px) 0 2.5rem; /* 70px 为 header 高度 */
  position: relative;
  overflow: hidden;
}
.search-section::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-image:
      radial-gradient(circle at 20% 80%, rgba(120, 119, 198, 0.3) 0%, transparent 50%),
      radial-gradient(circle at 80% 20%, rgba(255, 119, 198, 0.3) 0%, transparent 50%);
  pointer-events: none;
}

.search-header {
  text-align: center;
  margin-bottom: 2rem;
}

.search-title {
  font-size: 2.5rem;
  font-weight: 700;
  color: white;
  margin-bottom: 0.5rem;
}

.search-subtitle {
  color: rgba(255, 255, 255, 0.8);
  font-size: 1.1rem;
}

.search-box-container {
  max-width: 1000px;
  margin: 0 auto 1.5rem;
}

.search-box[data-v-2aab8bb8] {
  background: white;
  border-radius: 16px;
  overflow: hidden;
  box-shadow: 0 15px 40px rgba(0, 0, 0, 0.25);
  margin-bottom: 2rem;
  padding: 8px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  backdrop-filter: blur(10px);
}

.search-input {
  flex: 1;
  display: flex;
}

.search-input input {
  flex: 1;
  border: none;
  padding: 0 1.5rem;
  font-size: 1.5rem;
  outline: none;
}

.search-btn {
  background: linear-gradient(135deg, #4facfe, #00f2fe);
  color: white;
  border: none;
  padding: 0 2rem;
  font-size: 1.1rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s ease;
}

.search-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 5px 15px rgba(79, 172, 254, 0.4);
}

/* 快速筛选 */
.quick-filters {
  display: flex;
  justify-content: center;
  gap: 1rem;
  margin-bottom: 1rem;
  flex-wrap: wrap;
}

.quick-filter-btn {
  background: rgba(255, 255, 255, 0.2);
  color: white;
  border: 1px solid rgba(255, 255, 255, 0.3);
  padding: 0.5rem 1.5rem;
  border-radius: 20px;
  cursor: pointer;
  transition: all 0.3s ease;
  backdrop-filter: blur(10px);
}

.quick-filter-btn:hover {
  background: rgba(255, 255, 255, 0.3);
}

.quick-filter-btn.active {
  background: white;
  color: #667eea;
  border-color: white;
}

.search-stats {
  text-align: center;
  color: white;
  display: flex;
  justify-content: center;
  gap: 2rem;
  flex-wrap: wrap;
}

.stats-text {
  font-weight: 600;
  font-size: 1.1rem;
}

.query-text {
  background: rgba(255, 255, 255, 0.2);
  padding: 0.5rem 1rem;
  border-radius: 20px;
  backdrop-filter: blur(10px);
}

/* 结果内容区域 */
.results-section {
  padding: 3rem 0;
  background: #f8f9fa;
  flex: 1;
}

.container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 2rem;
}

/* 筛选器 */
.filters-section {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 2rem;
  padding: 1.5rem;
  background: white;
  border-radius: 12px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
  flex-wrap: wrap;
  gap: 1rem;
}

.filter-group {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.filter-label, .sort-label {
  font-weight: 600;
  color: #6c757d;
  white-space: nowrap;
}

.filter-btn {
  padding: 0.5rem 1rem;
  border: 1px solid #e9ecef;
  background: white;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s ease;
  color: #6c757d;
  white-space: nowrap;
}

.filter-btn:hover {
  border-color: #667eea;
  color: #667eea;
}

.filter-btn.active {
  background: #667eea;
  color: white;
  border-color: #667eea;
}

.sort-group {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.sort-select {
  padding: 0.5rem 1rem;
  border: 1px solid #e9ecef;
  border-radius: 8px;
  background: white;
  cursor: pointer;
  outline: none;
}

/* 结果列表 */
.results-list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  margin-bottom: 3rem;
}

.result-item {
  display: flex;
  align-items: center;
  padding: 2rem;
  background: white;
  border-radius: 12px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
  cursor: pointer;
  transition: all 0.3s ease;
  border: 1px solid transparent;
}

.result-item:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.12);
  border-color: #667eea;
}

.result-icon {
  width: 60px;
  height: 60px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 1.5rem;
  margin-right: 1.5rem;
  flex-shrink: 0;
}

.result-content {
  flex: 1;
}

.result-title {
  font-size: 1.3rem;
  font-weight: 600;
  color: #2c3e50;
  margin-bottom: 0.5rem;
}

.result-description {
  color: #6c757d;
  line-height: 1.5;
  margin-bottom: 1rem;
}

.result-meta {
  display: flex;
  gap: 1.5rem;
  flex-wrap: wrap;
  margin-bottom: 0.5rem;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  color: #6c757d;
  font-size: 0.9rem;
}

.meta-item i {
  color: #667eea;
}

.meta-item.significant {
  color: #67c23a;
}

.meta-item.unclear {
  color: #e6a23c;
}

.meta-item.unknown {
  color: #909399;
}

.result-id {
  font-size: 0.85rem;
  color: #909399;
  font-family: monospace;
}

.result-arrow {
  color: #6c757d;
  font-size: 1.5rem;
  transition: all 0.3s ease;
}

.result-item:hover .result-arrow {
  color: #667eea;
  transform: translateX(5px);
}

/* 分页 */
.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 0.5rem;
  margin-top: 3rem;
}

.page-btn {
  width: 45px;
  height: 45px;
  border: 1px solid #e9ecef;
  background: white;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s ease;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #6c757d;
}

.page-btn:hover:not(:disabled) {
  border-color: #667eea;
  color: #667eea;
}

.page-btn.active {
  background: #667eea;
  color: white;
  border-color: #667eea;
}

.page-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* 无结果和初始状态 */
.no-results, .initial-state {
  text-align: center;
  padding: 4rem 2rem;
  background: white;
  border-radius: 12px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
}

.no-results-icon, .initial-icon {
  width: 100px;
  height: 100px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 3rem;
  margin: 0 auto 2rem;
}

.no-results h3, .initial-state h3 {
  font-size: 1.5rem;
  color: #2c3e50;
  margin-bottom: 1rem;
}

.no-results p, .initial-state p {
  color: #6c757d;
  margin-bottom: 2rem;
}

.back-btn {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  padding: 1rem 2rem;
  border-radius: 8px;
  cursor: pointer;
  font-weight: 600;
  transition: all 0.3s ease;
}

.back-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 5px 15px rgba(102, 126, 234, 0.4);
}

/* 搜索提示 */
.search-tips {
  text-align: left;
  max-width: 500px;
  margin: 2rem auto 0;
  padding: 1.5rem;
  background: #f8f9fa;
  border-radius: 8px;
}

.search-tips h4 {
  color: #2c3e50;
  margin-bottom: 1rem;
}

.search-tips ul {
  color: #6c757d;
  text-align: left;
  padding-left: 1.5rem;
}

.search-tips li {
  margin-bottom: 0.5rem;
  line-height: 1.5;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .search-section {
    padding: 3rem 0 1.5rem;
  }

  .search-title {
    font-size: 2rem;
  }

  .search-box {
    flex-direction: column;
  }

  .filters-section {
    flex-direction: column;
    gap: 1rem;
    align-items: flex-start;
  }

  .filter-group {
    flex-wrap: wrap;
  }

  .result-item {
    flex-direction: column;
    align-items: flex-start;
    text-align: left;
  }

  .result-icon {
    margin-right: 0;
    margin-bottom: 1rem;
  }

  .result-meta {
    gap: 1rem;
  }

  .search-stats {
    flex-direction: column;
    gap: 1rem;
  }

  .quick-filters {
    gap: 0.5rem;
  }

  .quick-filter-btn {
    padding: 0.5rem 1rem;
    font-size: 0.9rem;
  }
}
</style>