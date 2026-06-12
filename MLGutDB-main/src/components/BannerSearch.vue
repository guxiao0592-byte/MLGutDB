<template>
  <div class="hero-banner">
    <!-- 背景效果 -->
    <div class="banner-bg">
      <div class="bg-gradient"></div>
      <div class="bg-particles"></div>
    </div>

    <!-- 内容 -->
    <div class="banner-content">
      <div class="container">
        <h1 class="banner-title">
          MLGutDB
        </h1>
        <p class="banner-subtitle">
          智能化、集成化的阿尔茨海默病相关肠道微生物数据库，为AD相关肠道微生物的研究提供科学依据和技术支持。
        </p>

        <!-- 搜索框 -->
        <div class="search-container">
          <div class="search-box">
            <div class="search-input-wrapper">
              <i class="el-icon-search search-icon"></i>
              <input
                  v-model="searchQuery"
                  type="text"
                  placeholder="搜索微生物名称、代谢通路、代谢产物等..."
                  @keyup.enter="performSearch"
                  class="search-input"
              >
              <button class="search-btn" @click="performSearch">
                搜索
              </button>
            </div>
          </div>

          <!-- 快速搜索标签 -->
          <div class="quick-search">
            <span class="quick-search-label">快速搜索：</span>
            <div class="quick-tags">
              <button
                  v-for="tag in quickTags"
                  :key="tag"
                  class="tag-btn"
                  @click="quickSearch(tag)"
              >
                {{ tag }}
              </button>
            </div>
          </div>
        </div>

        <!-- 统计数据 -->
        <div class="stats-container">
          <div class="stat-item">
            <div class="stat-number">{{ formatNumber(stats.totalMicroorganisms) }}+</div>
            <div class="stat-label">微生物记录</div>
          </div>
          <div class="stat-item">
            <div class="stat-number">{{ formatNumber(stats.significantFindings) }}+</div>
            <div class="stat-label">高可信菌</div>
          </div>
          <div class="stat-item">
            <div class="stat-number">{{ formatNumber(stats.withEvidence) }}+</div>
            <div class="stat-label">标准映射</div>
          </div>
          <div class="stat-item">
            <div class="stat-number">{{ formatNumber(stats.metabolicPathways) }}+</div>
            <div class="stat-label">食品交集</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { curationApi } from '@/api/curation'

export default {
  name: 'BannerSearch',
  data() {
    return {
      searchQuery: '',
      stats: {
        totalMicroorganisms: 0,
        significantFindings: 0,
        withEvidence: 0,
        metabolicPathways: 0
      },
      quickTags: []
    }
  },
  mounted() {
    this.loadStatistics()
  },
  methods: {
    async loadStatistics() {
      try {
        const [summaryResponse, indexResponse] = await Promise.all([
          curationApi.getSummary(),
          curationApi.getIndex({
            curation_status: 'high_confidence',
            mapped_only: true,
            page_size: 6
          })
        ])

        if (summaryResponse.success) {
          const data = summaryResponse.data
          this.stats.totalMicroorganisms = data.total_records || 0
          this.stats.significantFindings = data.high_confidence_names || 0
          this.stats.withEvidence = data.mapped_names || 0
          this.stats.metabolicPathways = data.strict_food_intersection_names || 0
        } else {
          this.resetStatsToZero()
        }

        if (indexResponse.success) {
          this.quickTags = (indexResponse.data || [])
            .map(item => item.original_name)
            .filter(Boolean)
            .slice(0, 6)
        } else {
          this.quickTags = []
        }
      } catch (error) {
        console.error('加载统计数据失败:', error)
        this.resetStatsToZero()
        this.quickTags = []
      }
    },

    resetStatsToZero() {
      this.stats = {
        totalMicroorganisms: 0,
        significantFindings: 0,
        withEvidence: 0,
        metabolicPathways: 0
      }
    },

    performSearch() {
      if (this.searchQuery.trim()) {
        console.log('执行搜索，跳转到结果页:', this.searchQuery)

        this.$router.push({
          path: '/search-results',
          query: {
            q: this.searchQuery.trim()
          }
        })
      } else {
        this.$message.warning('请输入搜索关键词')
      }
    },

    quickSearch(tag) {
      this.searchQuery = tag
      this.performSearch()
    },

    formatNumber(num) {
      if (num >= 1000) {
        return (num / 1000).toFixed(1) + 'k'
      }
      return num
    }
  }
}
</script>

<style scoped>
.hero-banner {
  position: relative;
  height: 600px;
  overflow: hidden;
  margin-top: 70px;
}

.banner-bg {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
}

.bg-gradient {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.bg-particles {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-image: radial-gradient(circle at 20% 80%, rgba(120, 119, 198, 0.3) 0%, transparent 50%),
  radial-gradient(circle at 80% 20%, rgba(255, 119, 198, 0.3) 0%, transparent 50%),
  radial-gradient(circle at 40% 40%, rgba(120, 219, 255, 0.2) 0%, transparent 50%);
}

.banner-content {
  position: relative;
  z-index: 2;
  height: 100%;
  display: flex;
  flex-direction: column;
  justify-content: center;
  color: white;
  text-align: center;
}

.container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 2rem;
}

.banner-title {
  font-size: 3.5rem;
  font-weight: 700;
  margin-bottom: 1rem;
  background: linear-gradient(135deg, #fff, #e0f7fa);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  text-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
}

.banner-subtitle {
  font-size: 1.3rem;
  margin-bottom: 3rem;
  opacity: 0.9;
  max-width: 800px;
  margin-left: auto;
  margin-right: auto;
  line-height: 1.6;
}

/* 搜索容器 */
.search-container {
  max-width: 900px; /* 增加最大宽度 */
  margin: 0 auto 3rem;
}

/* 搜索框样式 */
.search-box {
  background: white;
  border-radius: 16px; /* 更大的圆角 */
  overflow: hidden;
  box-shadow: 0 15px 40px rgba(0, 0, 0, 0.25); /* 更强的阴影 */
  margin-bottom: 2rem;
  padding: 8px; /* 内边距 */
  border: 2px solid rgba(255, 255, 255, 0.3); /* 边框 */
  backdrop-filter: blur(10px);
}

.search-input-wrapper {
  display: flex;
  align-items: center;
  background: white;
  border-radius: 12px;
  overflow: hidden;
  height: 65px; /* 增加高度 */
}

.search-icon {
  font-size: 1.4rem;
  color: #999;
  margin: 0 20px;
  flex-shrink: 0;
}

.search-input {
  flex: 1;
  border: none;
  padding: 0;
  font-size: 1.2rem; /* 更大的字体 */
  outline: none;
  color: #333;
  height: 100%;
  background: transparent;
}

.search-input::placeholder {
  color: #aaa;
  font-size: 1.1rem;
}

.search-btn {
  background: linear-gradient(135deg, #4facfe, #00f2fe);
  color: white;
  border: none;
  padding: 0 35px; /* 更大的内边距 */
  font-size: 1.2rem; /* 更大的字体 */
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s ease;
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  min-width: 120px; /* 最小宽度 */
  border-radius: 10px;
  margin-left: 10px;
}

.search-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 25px rgba(79, 172, 254, 0.5);
}

/* 快速搜索 */
.quick-search {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 1.5rem;
  flex-wrap: wrap;
}

.quick-search-label {
  font-size: 1.1rem;
  opacity: 0.9;
  font-weight: 500;
}

.quick-tags {
  display: flex;
  gap: 0.8rem;
  flex-wrap: wrap;
  justify-content: center;
}

.tag-btn {
  background: rgba(255, 255, 255, 0.15);
  color: white;
  border: 1px solid rgba(255, 255, 255, 0.4);
  padding: 0.6rem 1.5rem;
  border-radius: 25px;
  cursor: pointer;
  transition: all 0.3s ease;
  backdrop-filter: blur(10px);
  font-size: 0.95rem;
  font-weight: 500;
}

.tag-btn:hover {
  background: rgba(255, 255, 255, 0.25);
  transform: translateY(-2px);
  box-shadow: 0 5px 15px rgba(255, 255, 255, 0.2);
}

/* 统计数据 */
.stats-container {
  display: flex;
  justify-content: center;
  gap: 4rem;
  margin-top: 2rem;
  flex-wrap: wrap;
}

.stat-item {
  text-align: center;
  min-width: 120px;
}

.stat-number {
  font-size: 2.2rem;
  font-weight: 700;
  margin-bottom: 0.5rem;
  background: linear-gradient(135deg, #fff, #e0f7fa);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  text-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
}

.stat-label {
  font-size: 0.95rem;
  opacity: 0.9;
  font-weight: 500;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .hero-banner {
    height: 500px;
  }

  .banner-title {
    font-size: 2.5rem;
  }

  .banner-subtitle {
    font-size: 1.1rem;
    margin-bottom: 2rem;
  }

  .search-container {
    margin-bottom: 2rem;
    max-width: 95%;
  }

  .search-input-wrapper {
    height: 55px;
  }

  .search-input {
    font-size: 1rem;
  }

  .search-input::placeholder {
    font-size: 1rem;
  }

  .search-btn {
    padding: 0 25px;
    font-size: 1rem;
    min-width: 100px;
  }

  .search-icon {
    font-size: 1.2rem;
    margin: 0 15px;
  }

  .quick-search {
    flex-direction: column;
    gap: 1rem;
  }

  .quick-tags {
    gap: 0.5rem;
  }

  .tag-btn {
    padding: 0.5rem 1.2rem;
    font-size: 0.9rem;
  }

  .stats-container {
    gap: 2rem;
  }

  .stat-item {
    min-width: 80px;
  }

  .stat-number {
    font-size: 1.8rem;
  }

  .stat-label {
    font-size: 0.85rem;
  }
}

@media (max-width: 480px) {
  .hero-banner {
    height: 450px;
  }

  .banner-title {
    font-size: 2rem;
  }

  .search-input-wrapper {
    height: 50px;
  }

  .search-btn {
    padding: 0 20px;
    min-width: 80px;
  }

  .stats-container {
    gap: 1.5rem;
  }

  .stat-item {
    min-width: 70px;
  }

  .stat-number {
    font-size: 1.5rem;
  }

  .tag-btn {
    padding: 0.4rem 1rem;
    font-size: 0.85rem;
  }
}
</style>
