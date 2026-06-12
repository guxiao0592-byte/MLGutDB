<template>
  <div class="analysis-page">
    <Header />
    <div class="main-content">
      <div class="analysis-container">
        <div class="analysis-header">
          <el-button
              icon="el-icon-arrow-left"
              @click="$router.back()"
              class="back-btn"
          >
            返回工具页
          </el-button>
          <h1 class="page-title">{{ pageTitle }}</h1>
          <p class="page-subtitle">{{ pageDescription }}</p>
        </div>

        <div class="analysis-content">
          <component :is="currentComponent" />
        </div>
      </div>
    </div>
    <Footer />
  </div>
</template>

<script>
  import Header from '@/components/Header.vue'
  import Footer from '@/components/Footer.vue'
  import DifferentialAnalysis from '@/components/analysis/DifferentialAnalysis.vue'
  import EnrichmentAnalysis from '@/components/analysis/EnrichmentAnalysis.vue'
  import NetworkAnalysis from '@/components/analysis/NetworkAnalysis.vue'

  export default {
  name: 'AnalysisPage',
  components: {
  Header,
  Footer,
  DifferentialAnalysis,
  EnrichmentAnalysis,
  NetworkAnalysis
},
  props: {
    type: {
      type: String,
      required: true
    }
  },
  computed: {
    pageConfig() {
      const configs = {
        'differential': {
          title: '差异特征分析',
          description: '比较 AD 相关升高型与降低型微生物的特征差异',
          component: 'DifferentialAnalysis'
        },
        'enrichment': {
          title: '功能富集分析',
          description: '基于标准化机制主题的 Fisher 精确检验与 FDR 校正分析',
          component: 'EnrichmentAnalysis'
        },
        'network': {
          title: '网络相互作用分析',
          description: '基于机制主题、方向一致性和证据强度构建加权关联网络',
          component: 'NetworkAnalysis'
        }
      }
      return configs[this.type] || configs.differential
    },
    pageTitle() {
      return this.pageConfig.title
    },
    pageDescription() {
      return this.pageConfig.description
    },
    currentComponent() {
      return this.pageConfig.component
    }
  }
}
</script>

<style scoped>
.analysis-page {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.main-content {
  flex: 1;
  margin-top: 80px;
}

.analysis-container {
  max-width: 1400px;
  margin: 0 auto;
  padding: 2rem;
}

.analysis-header {
  text-align: center;
  margin-bottom: 3rem;
  position: relative;
}

.back-btn {
  position: absolute;
  left: 0;
  top: 50%;
  transform: translateY(-50%);
}

.page-title {
  font-size: 2.5rem;
  font-weight: 700;
  color: #2c3e50;
  margin-bottom: 1rem;
}

.page-subtitle {
  font-size: 1.2rem;
  color: #6c757d;
}

.analysis-content {
  background: #f8f9fa;
  border-radius: 12px;
  padding: 2rem;
  min-height: 600px;
}
</style>
