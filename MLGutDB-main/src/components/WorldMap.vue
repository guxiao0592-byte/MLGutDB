<template>
  <div class="world-map-section">
    <div class="container">
      <!-- 标题区域 -->
      <div class="section-header">
        <div class="title-wrapper">
          <div class="title-icon">
            <i class="mdi mdi-earth"></i>
          </div>
          <div>
            <h2 class="section-title">全球数据分布</h2>
            <p class="section-subtitle">基于真实数据库数据可视化展示全球分布</p>
          </div>
        </div>
      </div>

      <div class="map-dashboard">
        <!-- 地图容器 -->
        <div class="map-container">
          <div class="map-wrapper">
            <!-- 加载状态 -->
            <div v-if="loading" class="loading-overlay">
              <div class="loading-spinner">
                <i class="mdi mdi-loading mdi-spin"></i>
                <span>正在加载地图数据...</span>
              </div>
            </div>

            <!-- 错误状态 -->
            <div v-if="loadFailed && !loading" class="error-overlay">
              <div class="error-content">
                <i class="mdi mdi-alert-circle-outline"></i>
                <h3>地图加载失败</h3>
                <p>{{ errorMessage || '无法加载地图数据' }}</p>
                <el-button type="primary" @click="retryLoad">
                  重新加载
                </el-button>
              </div>
            </div>

            <!-- ECharts 容器 -->
            <div ref="chartContainer" class="echarts-container"></div>

            <!-- 地图图例 -->
            <div v-if="!loadFailed && chartReady" class="map-legend">
              <div class="legend-title">数据量分布</div>
              <div class="legend-scale">
                <div class="legend-item" v-for="(item, index) in legendItems" :key="index">
                  <div class="legend-color" :style="{ background: item.color }"></div>
                  <div class="legend-label">{{ item.label }}</div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- 右侧统计面板 -->
        <div class="stats-panel">
          <!-- 面板头部 -->
          <div class="stats-header">
            <h3><i class="mdi mdi-chart-bar"></i> 国家数据统计</h3>
            <el-button
                type="text"
                class="refresh-btn"
                @click="loadMapData"
                :loading="loading">
              <i class="mdi mdi-refresh"></i> 刷新数据
            </el-button>
          </div>

          <!-- 全球摘要 -->
          <div class="global-summary">
            <div class="summary-item">
              <div class="summary-value">{{ globalStats.totalRecords.toLocaleString() }}</div>
              <div class="summary-label">总数据记录</div>
            </div>
            <div class="summary-item">
              <div class="summary-value">{{ globalStats.countryCount }}</div>
              <div class="summary-label">覆盖国家</div>
            </div>
            <div class="summary-item">
              <div class="summary-value">{{ globalStats.coverageRate }}%</div>
              <div class="summary-label">国家覆盖率</div>
            </div>
          </div>

          <!-- 国家排行 -->
          <div class="country-ranking">
            <h4><i class="mdi mdi-trophy"></i> 数据量国家排行</h4>
            <div v-if="countryRanking.length > 0" class="ranking-list">
              <div
                  v-for="(country, index) in countryRanking"
                  :key="index"
                  class="ranking-item"
                  :class="{ 'top-3': index < 3 }"
                  @click="selectCountry(country.country_name)">
                <div class="ranking-order">
                  <span v-if="index < 3" class="medal">
                    <i :class="['mdi', getMedalIcon(index)]"></i>
                  </span>
                  <span v-else class="order-number">{{ index + 1 }}</span>
                </div>
                <div class="country-info">
                  <span class="country-flag">{{ getCountryFlag(country.country_name) }}</span>
                  <span class="country-name">{{ formatCountryName(country.country_name) }}</span>
                </div>
                <div class="data-count">
                  <span class="count-value">{{ country.data_count.toLocaleString() }}</span>
                  <span class="count-label">条</span>
                </div>
              </div>
            </div>
            <div v-else class="no-data">
              <i class="mdi mdi-database-off"></i>
              <p>暂无国家数据</p>
            </div>
          </div>

          <!-- 选中国家详情 -->
          <div v-if="selectedCountry && countryDetail" class="country-detail">
            <div class="detail-header">
              <h4><i class="mdi mdi-information"></i> {{ selectedCountry }} 数据详情</h4>
              <el-button type="text" @click="clearSelection">
                <i class="mdi mdi-close"></i>
              </el-button>
            </div>
            <div class="detail-stats">
              <div class="stat-item">
                <div class="stat-value">{{ countryDetail.total_records?.toLocaleString() || 0 }}</div>
                <div class="stat-label">总记录数</div>
              </div>
              <div class="stat-item">
                <div class="stat-value">{{ countryDetail.increased_count?.toLocaleString() || 0 }}</div>
                <div class="stat-label">丰度增加</div>
              </div>
              <div class="stat-item">
                <div class="stat-value">{{ countryDetail.decreased_count?.toLocaleString() || 0 }}</div>
                <div class="stat-label">丰度减少</div>
              </div>
              <div class="stat-item">
                <div class="stat-value">{{ (countryDetail.avg_relevance_score || 0).toFixed(2) }}</div>
                <div class="stat-label">平均相关性</div>
              </div>
            </div>
            <el-button
                type="primary"
                class="view-details-btn"
                @click="viewCountryDetails">
              查看详细数据 <i class="mdi mdi-arrow-right"></i>
            </el-button>
          </div>

          <!-- 加载详情中 -->
          <div v-else-if="selectedCountry && !countryDetail && !loading" class="no-detail">
            <p>正在加载 {{ selectedCountry }} 的详细信息...</p>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import * as echarts from 'echarts'
import worldJson from '@/assets/world.json'
import { ISO_TO_CHINESE_NAME } from '@/utils/countryMappings'

// 简化的世界地图数据（只包含主要国家）
const simpleWorldMap = {
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "properties": {
        "name": "China"
      },
      "geometry": {
        "type": "Polygon",
        "coordinates": [[
          [73.4, 18.2], [134.8, 18.2], [134.8, 53.6], [73.4, 53.6], [73.4, 18.2]
        ]]
      }
    },
    {
      "type": "Feature",
      "properties": {
        "name": "United States"
      },
      "geometry": {
        "type": "Polygon",
        "coordinates": [[
          [-125.0, 24.5], [-66.9, 24.5], [-66.9, 49.4], [-125.0, 49.4], [-125.0, 24.5]
        ]]
      }
    },
    {
      "type": "Feature",
      "properties": {
        "name": "Japan"
      },
      "geometry": {
        "type": "Polygon",
        "coordinates": [[
          [129.5, 31.0], [145.8, 31.0], [145.8, 45.5], [129.5, 45.5], [129.5, 31.0]
        ]]
      }
    },
    {
      "type": "Feature",
      "properties": {
        "name": "Germany"
      },
      "geometry": {
        "type": "Polygon",
        "coordinates": [[
          [5.9, 47.3], [15.0, 47.3], [15.0, 55.1], [5.9, 55.1], [5.9, 47.3]
        ]]
      }
    },
    {
      "type": "Feature",
      "properties": {
        "name": "United Kingdom"
      },
      "geometry": {
        "type": "Polygon",
        "coordinates": [[
          [-8.2, 49.9], [1.8, 49.9], [1.8, 60.9], [-8.2, 60.9], [-8.2, 49.9]
        ]]
      }
    },
    {
      "type": "Feature",
      "properties": {
        "name": "France"
      },
      "geometry": {
        "type": "Polygon",
        "coordinates": [[
          [-5.0, 41.3], [9.6, 41.3], [9.6, 51.1], [-5.0, 51.1], [-5.0, 41.3]
        ]]
      }
    },
    {
      "type": "Feature",
      "properties": {
        "name": "India"
      },
      "geometry": {
        "type": "Polygon",
        "coordinates": [[
          [68.2, 6.8], [97.4, 6.8], [97.4, 35.7], [68.2, 35.7], [68.2, 6.8]
        ]]
      }
    },
    {
      "type": "Feature",
      "properties": {
        "name": "Italy"
      },
      "geometry": {
        "type": "Polygon",
        "coordinates": [[
          [6.6, 35.5], [18.5, 35.5], [18.5, 47.1], [6.6, 47.1], [6.6, 35.5]
        ]]
      }
    },
    {
      "type": "Feature",
      "properties": {
        "name": "Brazil"
      },
      "geometry": {
        "type": "Polygon",
        "coordinates": [[
          [-73.7, -33.8], [-34.8, -33.8], [-34.8, 5.3], [-73.7, 5.3], [-73.7, -33.8]
        ]]
      }
    },
    {
      "type": "Feature",
      "properties": {
        "name": "Canada"
      },
      "geometry": {
        "type": "Polygon",
        "coordinates": [[
          [-141.0, 41.7], [-52.6, 41.7], [-52.6, 83.1], [-141.0, 83.1], [-141.0, 41.7]
        ]]
      }
    },
    {
      "type": "Feature",
      "properties": {
        "name": "South Korea"
      },
      "geometry": {
        "type": "Polygon",
        "coordinates": [[
          [124.2, 33.1], [131.9, 33.1], [131.9, 38.6], [124.2, 38.6], [124.2, 33.1]
        ]]
      }
    },
    {
      "type": "Feature",
      "properties": {
        "name": "Australia"
      },
      "geometry": {
        "type": "Polygon",
        "coordinates": [[
          [113.3, -43.6], [153.6, -43.6], [153.6, -10.7], [113.3, -10.7], [113.3, -43.6]
        ]]
      }
    },
    {
      "type": "Feature",
      "properties": {
        "name": "Russia"
      },
      "geometry": {
        "type": "Polygon",
        "coordinates": [[
          [19.3, 41.2], [190.0, 41.2], [190.0, 81.9], [19.3, 81.9], [19.3, 41.2]
        ]]
      }
    },
    {
      "type": "Feature",
      "properties": {
        "name": "Spain"
      },
      "geometry": {
        "type": "Polygon",
        "coordinates": [[
          [-9.3, 36.0], [4.3, 36.0], [4.3, 43.8], [-9.3, 43.8], [-9.3, 36.0]
        ]]
      }
    },
    {
      "type": "Feature",
      "properties": {
        "name": "Mexico"
      },
      "geometry": {
        "type": "Polygon",
        "coordinates": [[
          [-118.4, 14.5], [-86.7, 14.5], [-86.7, 32.7], [-118.4, 32.7], [-118.4, 14.5]
        ]]
      }
    }
  ]
}

export default {
  name: 'WorldMap',
  data() {
    return {
      chart: null,
      loading: false,
      loadFailed: false,
      chartReady: false,
      errorMessage: '',
      isoToMapName: {},   // ISO2 -> 中文国家名（来自 world.json）
      mapIsoSet: null,    // Set，包含地图支持的 ISO2

      selectedCountry: null,
      globalStats: {
        totalRecords: 0,
        countryCount: 0,
        coverageRate: 0
      },
      countryRanking: [],
      countryDetail: null,
      legendItems: [
        {color: '#e0f7fa', label: '0-10'},
        {color: '#80deea', label: '10-50'},
        {color: '#4db6ac', label: '50-100'},
        {color: '#26a69a', label: '100-200'},
        {color: '#009688', label: '200+'}
      ],
      isoToChineseName: { ...ISO_TO_CHINESE_NAME },
      componentKey: 0
    }
  },

  computed: {
    getMedalIcon() {
      return (index) => {
        switch (index) {
          case 0:
            return 'mdi-trophy'
          case 1:
            return 'mdi-trophy-outline'
          case 2:
            return 'mdi-medal'
          default:
            return ''
        }
      }
    }
  },
  watch: {
    // ✅ 新增：监听路由变化，当路由切换时刷新组件
    '$route'(to, from) {
      // 当路由切换到当前页面时
      if (to.path === this.$route.path) {
        console.log('路由切换到世界地图页面，准备刷新组件')
        this.refreshComponent()
      }
    }
  },
  methods: {
    // ✅ 新增：刷新组件的方法
    refreshComponent() {
      console.log('刷新组件，当前key:', this.componentKey)

      // 1. 先清理所有资源
      this.cleanup()

      // 2. 更新 key 强制重新渲染
      this.componentKey += 1

      // 3. 重新加载数据（延迟一下确保 DOM 更新完成）
      this.$nextTick(() => {
        console.log('组件重新渲染完成，开始加载数据，新key:', this.componentKey)
        this.loadMapData()
      })
    },
    // ✅ 新增：清理所有资源的统一方法
    cleanup() {
      console.log('清理组件资源...')

      // 清理 ECharts 实例
      if (this.chart) {
        try {
          this.chart.dispose()
          this.chart = null
        } catch (e) {
          console.warn('清理 ECharts 实例失败:', e)
        }
      }

      // 清理事件监听
      window.removeEventListener('resize', this.handleResize)

      // 重置状态（保持响应式）
      this.loading = false
      this.loadFailed = false
      this.chartReady = false
      this.errorMessage = ''
      this.selectedCountry = null
      this.countryDetail = null
      this.countryRanking = []
      this.globalStats = {
        totalRecords: 0,
        countryCount: 0,
        coverageRate: 0
      }
    },
    extractIsoMapping() {
      const mapping = {}
      if (worldJson && worldJson.features) {
        worldJson.features.forEach(feature => {
          const properties = feature.properties
          if (properties && properties.iso_a2) {
            const isoCode = properties.iso_a2
            const chineseName = properties.name || ''
            mapping[isoCode] = chineseName
          }
        })
      }
      return mapping
    },

    // 格式化国家名称（通过ISO代码找到中文名称）
    // 在前端组件中添加
    formatCountryName(countryName, isoCode = '') {
      if (!countryName || countryName === 'Unknown' || countryName === 'unknown') {
        return '未知国家'
      }

      // 如果后端已经提供了中文名称，直接使用
      if (this.isChineseCountryName(countryName)) {
        return countryName
      }

      // 如果有ISO代码，优先使用ISO代码查找
      if (isoCode && this.isoToChineseName[isoCode]) {
        return this.isoToChineseName[isoCode]
      }

      // 去除多余的空格和特殊字符
      const cleanName = countryName.trim()

      // 完整的英文到中文国家名称映射
      const countryNameMap = {
        // 亚洲
        'China': '中国',
        'Chinese': '中国',
        'PRC': '中国',
        'People\'s Republic of China': '中国',
        'Taiwan': '台湾',
        'Taiwan, China': '台湾',
        'Hong Kong': '香港',
        'Macao': '澳门',
        'Macau': '澳门',

        'Japan': '日本',
        'Japanese': '日本',

        'South Korea': '韩国',
        'Korea': '韩国',
        'Republic of Korea': '韩国',
        'Korea, South': '韩国',
        'Korea (South)': '韩国',

        'North Korea': '朝鲜',
        'Democratic People\'s Republic of Korea': '朝鲜',
        'Korea, North': '朝鲜',

        'India': '印度',
        'Indian': '印度',

        'Russia': '俄罗斯',
        'Russian': '俄罗斯',
        'Russian Federation': '俄罗斯',

        'Kazakhstan': '哈萨克斯坦',

        'Thailand': '泰国',
        'Thai': '泰国',

        'Vietnam': '越南',
        'Viet Nam': '越南',

        'Philippines': '菲律宾',

        'Indonesia': '印度尼西亚',

        'Malaysia': '马来西亚',

        'Singapore': '新加坡',

        'Pakistan': '巴基斯坦',

        'Bangladesh': '孟加拉国',

        'Iran': '伊朗',
        'Iran, Islamic Republic of': '伊朗',

        'Turkey': '土耳其',
        'Türkiye': '土耳其',

        'Saudi Arabia': '沙特阿拉伯',

        'United Arab Emirates': '阿联酋',
        'UAE': '阿联酋',

        'Israel': '以色列',

        'Jordan': '约旦',

        'Lebanon': '黎巴嫩',

        'Syria': '叙利亚',

        'Iraq': '伊拉克',

        'Afghanistan': '阿富汗',

        'Sri Lanka': '斯里兰卡',

        'Nepal': '尼泊尔',

        'Myanmar': '缅甸',
        'Burma': '缅甸',

        'Cambodia': '柬埔寨',

        'Laos': '老挝',
        'Lao PDR': '老挝',

        'Mongolia': '蒙古',

        'Bhutan': '不丹',

        'Maldives': '马尔代夫',

        'Brunei': '文莱',

        'Timor-Leste': '东帝汶',
        'East Timor': '东帝汶',

        'Armenia': '亚美尼亚',

        'Azerbaijan': '阿塞拜疆',

        'Georgia': '格鲁吉亚',

        'Kyrgyzstan': '吉尔吉斯斯坦',
        'Kyrgyz Republic': '吉尔吉斯斯坦',

        'Tajikistan': '塔吉克斯坦',

        'Turkmenistan': '土库曼斯坦',

        'Uzbekistan': '乌兹别克斯坦',

        'Oman': '阿曼',

        'Qatar': '卡塔尔',

        'Kuwait': '科威特',

        'Bahrain': '巴林',

        'Yemen': '也门',

        // 欧洲
        'United Kingdom': '英国',
        'UK': '英国',
        'U.K.': '英国',
        'Great Britain': '英国',
        'Britain': '英国',

        'Germany': '德国',
        'German': '德国',

        'France': '法国',
        'French': '法国',

        'Italy': '意大利',
        'Italian': '意大利',

        'Spain': '西班牙',
        'Spanish': '西班牙',

        'Portugal': '葡萄牙',

        'Netherlands': '荷兰',
        'Holland': '荷兰',

        'Belgium': '比利时',

        'Switzerland': '瑞士',

        'Sweden': '瑞典',

        'Norway': '挪威',

        'Denmark': '丹麦',

        'Finland': '芬兰',

        'Poland': '波兰',

        'Austria': '奥地利',

        'Czech Republic': '捷克',
        'Czechia': '捷克',

        'Hungary': '匈牙利',

        'Romania': '罗马尼亚',

        'Bulgaria': '保加利亚',

        'Greece': '希腊',

        'Serbia': '塞尔维亚',

        'Croatia': '克罗地亚',

        'Slovenia': '斯洛文尼亚',

        'Slovakia': '斯洛伐克',

        'Lithuania': '立陶宛',

        'Latvia': '拉脱维亚',

        'Estonia': '爱沙尼亚',

        'Ireland': '爱尔兰',

        'Iceland': '冰岛',

        'Ukraine': '乌克兰',

        'Belarus': '白俄罗斯',

        'Moldova': '摩尔多瓦',
        'Republic of Moldova': '摩尔多瓦',

        'Albania': '阿尔巴尼亚',

        'Montenegro': '黑山',

        'North Macedonia': '北马其顿',
        'Macedonia': '北马其顿',

        'Bosnia and Herzegovina': '波黑',
        'Bosnia & Herzegovina': '波黑',

        'Luxembourg': '卢森堡',

        'Malta': '马耳他',

        'Cyprus': '塞浦路斯',

        'Monaco': '摩纳哥',

        'San Marino': '圣马力诺',

        'Vatican': '梵蒂冈',
        'Vatican City': '梵蒂冈',

        'Andorra': '安道尔',

        'Liechtenstein': '列支敦士登',

        // 美洲
        'United States': '美国',
        'USA': '美国',
        'U.S.': '美国',
        'U.S': '美国',
        'United States of America': '美国',
        'US': '美国',

        'Canada': '加拿大',

        'Brazil': '巴西',

        'Mexico': '墨西哥',

        'Argentina': '阿根廷',

        'Chile': '智利',

        'Colombia': '哥伦比亚',

        'Peru': '秘鲁',

        'Venezuela': '委内瑞拉',

        'Bolivia': '玻利维亚',

        'Ecuador': '厄瓜多尔',

        'Paraguay': '巴拉圭',

        'Uruguay': '乌拉圭',

        'Cuba': '古巴',

        'Dominican Republic': '多米尼加',

        'Puerto Rico': '波多黎各',

        'Jamaica': '牙买加',

        'Haiti': '海地',

        'Guatemala': '危地马拉',

        'Honduras': '洪都拉斯',

        'El Salvador': '萨尔瓦多',

        'Nicaragua': '尼加拉瓜',

        'Costa Rica': '哥斯达黎加',

        'Panama': '巴拿马',

        // 非洲
        'South Africa': '南非',

        'Egypt': '埃及',

        'Nigeria': '尼日利亚',

        'Ethiopia': '埃塞俄比亚',

        'Kenya': '肯尼亚',

        'Tanzania': '坦桑尼亚',
        'United Republic of Tanzania': '坦桑尼亚',

        'Uganda': '乌干达',

        'Ghana': '加纳',

        'Algeria': '阿尔及利亚',

        'Morocco': '摩洛哥',

        'Sudan': '苏丹',

        'Angola': '安哥拉',

        'Mozambique': '莫桑比克',

        'Madagascar': '马达加斯加',

        'Cameroon': '喀麦隆',

        'Côte d\'Ivoire': '科特迪瓦',
        'Ivory Coast': '科特迪瓦',

        'Senegal': '塞内加尔',

        'Zambia': '赞比亚',

        'Zimbabwe': '津巴布韦',

        'Tunisia': '突尼斯',

        'Libya': '利比亚',

        'Congo': '刚果',
        'Republic of the Congo': '刚果（布）',

        'DR Congo': '刚果（金）',
        'Democratic Republic of the Congo': '刚果（金）',

        'Rwanda': '卢旺达',

        'Burundi': '布隆迪',

        'Somalia': '索马里',

        'Mali': '马里',

        'Niger': '尼日尔',

        'Chad': '乍得',

        'Mauritania': '毛里塔尼亚',

        'Botswana': '博茨瓦纳',

        'Namibia': '纳米比亚',

        // 大洋洲
        'Australia': '澳大利亚',

        'New Zealand': '新西兰',

        'Fiji': '斐济',

        'Papua New Guinea': '巴布亚新几内亚',

        'Solomon Islands': '所罗门群岛',

        'Vanuatu': '瓦努阿图',

        'Samoa': '萨摩亚',

        'Kiribati': '基里巴斯',

        'Tonga': '汤加',

        // 多个国家的分隔符处理（取第一个）
        'China/USA': '中国',
        'USA/China': '美国',
        'UK/USA': '英国',
        'Italy/USA': '意大利',
        'Germany/USA': '德国',
        'China/Japan': '中国',
        'Korea/Japan': '韩国',

        // 特殊情况
        'Palestine': '巴勒斯坦',
        'Palestinian Territory': '巴勒斯坦',

        'Kosovo': '科索沃',

        // 大洲名称（非国家）
        'Europe': '欧洲',
        'Asia': '亚洲',
        'Africa': '非洲',
        'North America': '北美洲',
        'South America': '南美洲',
        'Oceania': '大洋洲',
        'Antarctica': '南极洲',

        // 地区
        'Middle East': '中东',
        'Caribbean': '加勒比地区',
        'Balkans': '巴尔干地区',
      }

      // 检查是否有精确匹配
      if (countryNameMap[cleanName]) {
        return countryNameMap[cleanName]
      }

      // 检查是否有包含关系（用于处理带修饰的名称）
      for (const [english, chinese] of Object.entries(countryNameMap)) {
        if (cleanName.includes(english)) {
          return chinese
        }
      }

      // 最后尝试使用ISO映射
      if (this.isoToChineseName) {
        // 尝试从ISO映射中查找
        for (const [iso, chinese] of Object.entries(this.isoToChineseName)) {
          if (cleanName.includes(iso) || cleanName.toLowerCase().includes(iso.toLowerCase())) {
            return chinese
          }
        }
      }

      // 如果所有方法都失败，返回原始名称
      console.warn(`未找到国家名称映射: "${countryName}" (ISO: ${isoCode})`)
      return cleanName
    },

// 辅助函数：检查是否是中文国家名称
    isChineseCountryName(name) {
      if (!name) return false

      // 中文国家名称列表
      const chineseCountries = [
        '中国', '美国', '日本', '英国', '德国', '法国', '意大利', '西班牙', '俄罗斯',
        '加拿大', '澳大利亚', '印度', '巴西', '韩国', '墨西哥', '阿根廷', '荷兰',
        '瑞士', '瑞典', '挪威', '丹麦', '芬兰', '波兰', '奥地利', '比利时', '葡萄牙',
        '希腊', '捷克', '匈牙利', '罗马尼亚', '乌克兰', '白俄罗斯', '哈萨克斯坦',
        '土耳其', '伊朗', '沙特阿拉伯', '以色列', '埃及', '南非', '尼日利亚', '肯尼亚'
      ]

      // 检查是否包含中文字符
      const hasChinese = /[\u4e00-\u9fa5]/.test(name)

      // 检查是否在中文国家列表中
      const isInList = chineseCountries.some(country => name.includes(country))

      return hasChinese || isInList
    },

    // 获取国家国旗emoji（通过ISO代码）
    getCountryFlag(isoCode, countryName) {
      const isoToFlag = {
        'CN': '🇨🇳', 'US': '🇺🇸', 'JP': '🇯🇵', 'DE': '🇩🇪', 'GB': '🇬🇧',
        'FR': '🇫🇷', 'IN': '🇮🇳', 'IT': '🇮🇹', 'BR': '🇧🇷', 'CA': '🇨🇦',
        'KR': '🇰🇷', 'AU': '🇦🇺', 'RU': '🇷🇺', 'ES': '🇪🇸', 'MX': '🇲🇽',
        'ID': '🇮🇩', 'NL': '🇳🇱', 'SA': '🇸🇦', 'TR': '🇹🇷', 'CH': '🇨🇭',
        'SE': '🇸🇪', 'AR': '🇦🇷', 'PL': '🇵🇱', 'BE': '🇧🇪', 'NO': '🇳🇴',
        'AT': '🇦🇹', 'AE': '🇦🇪', 'SG': '🇸🇬', 'MY': '🇲🇾', 'DK': '🇩🇰',
        'FI': '🇫🇮', 'TH': '🇹🇭', 'IE': '🇮🇪', 'ZA': '🇿🇦', 'PT': '🇵🇹',
        'IL': '🇮🇱', 'CZ': '🇨🇿', 'GR': '🇬🇷', 'HU': '🇭🇺', 'RO': '🇷🇴',
        'CL': '🇨🇱', 'PK': '🇵🇰', 'PH': '🇵🇭', 'CO': '🇨🇴', 'VN': '🇻🇳',
        'NG': '🇳🇬', 'EG': '🇪🇬', 'BD': '🇧🇩', 'PE': '🇵🇪', 'MA': '🇲🇦',
      }

      return isoToFlag[isoCode] || '🌐'
    },


    // ✅ 修改：增强 registerWorldMap 方法
    async registerWorldMap() {
      try {
        console.log('正在注册世界地图...组件key:', this.componentKey)

        // ECharts 5 没有公开的 unregisterMap；重复 registerMap 会覆盖同名地图。
        if (echarts.getMap('world')) {
          console.log('发现已注册的世界地图，覆盖注册最新数据')
        }

        // 提取ISO映射并打印调试信息
        this.isoToMapName = {}
        this.mapIsoSet = new Set()

        console.log('world.json 国家列表（前20个）:')
        worldJson.features.forEach((f, index) => {
          const props = f?.properties || {}
          const iso = (props.iso_a2 || '').trim().toUpperCase()
          const name = props.name || ''

          if (iso && index < 20) {
            console.log(`  ${iso}: ${name}`)
          }

          if (iso) {
            this.isoToMapName[iso] = name
            this.mapIsoSet.add(iso)
          }
        })

        console.log(`地图共包含 ${this.mapIsoSet.size} 个国家`)

        // 检查错误信息中提到的ISO是否存在
        const missingISOs = ['PS', 'LT', 'SK', 'CL', 'AE', 'SG']
        console.log('检查缺失的ISO代码:')
        missingISOs.forEach(iso => {
          const exists = this.mapIsoSet.has(iso)
          console.log(`  ${iso}: ${exists ? '存在' : '不存在'}`)
        })

        // 注册地图
        echarts.registerMap('world', worldJson)

        console.log('世界地图注册成功')
        return true

      } catch (error) {
        console.error('注册世界地图失败:', error)
        this.errorMessage = `地图数据加载失败: ${error.message}`
        return false
      }
    },


    // ===============================
    // 2. 获取国家统计数据
    // ===============================
    async fetchCountryStats() {
      try {
        console.log('正在获取国家统计数据...')
        const response = await this.$axios.get('/api/map/country-stats')

        console.log('API响应:', response.data)

        if (!response.data || !response.data.success) {
          throw new Error(response.data?.error || 'API返回失败')
        }

        const data = response.data.data

        const countries = data.countries || []
        const totalRecords = data.total_records || 0
        const totalCountries = data.total_countries || countries.length

        console.log(`获取到 ${countries.length} 个国家的数据，总记录数: ${totalRecords}`)

        // 更新全局统计
        this.globalStats = {
          totalRecords: totalRecords,
          countryCount: totalCountries,
          coverageRate: totalCountries > 0 ? Math.round((totalCountries / 195) * 100) : 0
        }

        // 更新国家排行
        this.countryRanking = [...countries]
            .sort((a, b) => (b.data_count || 0) - (a.data_count || 0))
            .slice(0, 20)

        console.log('国家排行更新完成:', this.countryRanking.length)

        return countries

      } catch (error) {
        console.error('获取国家统计数据失败:', error)
        this.errorMessage = `数据加载失败: ${error.message}`

        if (error.response) {
          console.error('API错误详情:', error.response.status, error.response.data)
          this.errorMessage = `API错误: ${error.response.status} - ${error.response.data?.error || '未知错误'}`
        }

        throw error
      }
    },

    // ===============================
    // 3. 获取国家详情
    // ===============================
    async fetchCountryDetail(countryName) {
      try {
        console.log(`正在获取 ${countryName} 的详情...`)
        const response = await this.$axios.get(`/api/map/country-detail/${encodeURIComponent(countryName)}`)

        if (!response.data || !response.data.success) {
          throw new Error(response.data?.error || '获取详情失败')
        }

        return response.data.data

      } catch (error) {
        console.error(`获取 ${countryName} 详情失败:`, error)
        throw error
      }
    },

// ===============================
// 4. 初始化ECharts地图 - 关键修改！
// ===============================
    async initChart(countryData) {
      try {
        console.log('=== initChart 调试信息 ===')
        console.log('1. countryData类型:', typeof countryData, '长度:', countryData?.length)

        // 打印前几个国家数据
        if (countryData && countryData.length > 0) {
          console.log('2. 前3个国家数据:')
          for (let i = 0; i < Math.min(3, countryData.length); i++) {
            console.log(`   ${i + 1}.`, countryData[i])
          }
        }

        console.log('3. mapIsoSet大小:', this.mapIsoSet?.size || 0)
        console.log('4. isoToChineseName数量:', Object.keys(this.isoToChineseName || {}).length)
        console.log('5. 地图是否已注册:', !!echarts.getMap('world'))
        console.log('==========================')

        // ... 其余代码保持不变 ...
        // 清理旧的图表
        if (this.chart) {
          this.chart.dispose()
          this.chart = null
        }

        // 获取容器
        const container = this.$refs.chartContainer
        if (!container) {
          throw new Error('找不到图表容器')
        }

        // 初始化图表
        this.chart = echarts.init(container)
        this.chartReady = false

        // ✅ 关键修改：正确处理后端返回的数据结构
        const mapData = []
        let matched = 0

        // 获取最大值用于颜色映射
        let maxValue = 0
        // countryData 应该是一个数组，每个元素有 country_code 和 data_count
        console.log('后端返回的countryData:', countryData)  // 调试用

        for (const country of countryData) {
          // ✅ 使用后端返回的 country_code
          let iso = (country.country_code || '').trim().toUpperCase()

          if (!iso || iso === 'XX') {
            console.log('跳过无效ISO代码:', iso, '国家:', country.country_name)
            continue
          }
          // 检查ISO是否在地图数据中
          if (!this.mapIsoSet || !this.mapIsoSet.has(iso)) {
            console.warn(`ISO代码 ${iso} 对应的国家 ${country.country_name} 在地图中不存在`)
            continue
          }

          const count = country.data_count || 0
          maxValue = Math.max(maxValue, count)

          matched++
          // ✅ 构建地图数据，确保包含所有必要字段
          mapData.push({
            name: iso,  // 地图匹配用
            value: count,  // 数值用于着色
            countryName: country.country_name || '',  // 中文名称
            originalName: country.country_name || '',  // 原始名称
            dataCount: count,  // 数据量
            isoCode: iso  // ISO代码
          })
        }
        console.log(`地图数据准备完成: ${mapData.length} 条，最大数据量: ${maxValue}`)

        // 如果没有任何数据，显示提示
        if (mapData.length === 0) {
          console.warn('没有匹配到任何国家数据，地图将为空')
          this.$message.warning('没有找到匹配的国家数据，地图可能无法显示')
        }
        // ✅ 确保maxValue至少为1，避免除零错误
        if (maxValue === 0) maxValue = 1

        // ✅ 修复颜色显示：使用自定义分段颜色
        const colorRanges = [
          {min: 0, max: 10, color: '#e0f7fa'},
          {min: 10, max: 50, color: '#80deea'},
          {min: 50, max: 100, color: '#4db6ac'},
          {min: 100, max: 200, color: '#26a69a'},
          {min: 200, max: Infinity, color: '#009688'}
        ]

        // 配置项
        const option = {
          backgroundColor: '#ffffff',
          title: {
            text: '全球微生物数据分布图',
            subtext: '基于真实数据库数据',
            left: 'center',
            top: 10,
            textStyle: {
              color: '#2c3e50',
              fontSize: 18,
              fontWeight: 'bold'
            }
          },
          tooltip: {
            trigger: 'item',
            // ✅ 使用最简单的 formatter 测试
            formatter: function (params) {
              console.log('tooltip params:', params)

              if (!params.data) {
                // 尝试获取中文名称
                const isoCode = params.name
                const chineseName = this.isoToChineseName[isoCode] || isoCode
                return `${chineseName}: 0 条`
              }

              const data = params.data
              const isoCode = data.isoCode || params.name

              // 方式1：直接显示英文
              const nameToShow = data.countryName || isoCode
              const count = data.dataCount || params.value || 0

              // 使用最简单的HTML
              return `<div>
      <strong>${nameToShow}</strong><br/>
      数据量: ${count} 条
    </div>`
            }.bind(this), // 绑定this以访问isoToChineseName
            backgroundColor: 'rgba(255, 255, 255, 0.95)',
            borderColor: '#ddd',
            borderWidth: 1,
            textStyle: {
              color: '#333',
              fontSize: 12
            }
          },
          visualMap: {
            type: 'piecewise', // ✅ 使用分段式而不是连续式
            pieces: [
              {min: 0, max: 10, label: '0-10', color: '#e0f7fa'},
              {min: 10, max: 50, label: '10-50', color: '#80deea'},
              {min: 50, max: 100, label: '50-100', color: '#4db6ac'},
              {min: 100, max: 200, label: '100-200', color: '#26a69a'},
              {min: 200, label: '200+', color: '#009688'}
            ],
            text: ['高', '低'],
            calculable: true,
            textStyle: {
              color: '#666'
            },
            left: 'left',
            top: 'bottom',
            // 确保有数据时才显示图例
            show: mapData.length > 0
          },
          series: [
            {
              name: '微生物数据分布',
              type: 'map',
              map: 'world',
              nameProperty: 'iso_a2', // ✅ 关键：让地图用iso_a2来匹配
              roam: true,
              zoom: 1.2,
              center: [100, 30],
              label: {
                show: true,
                fontSize: 10,
                color: '#333',
                formatter: (params) => {
                  const isoCode = params.data ? params.data.isoCode : params.name
                  return this.isoToChineseName[isoCode] || isoCode || ''
                }
              },
              emphasis: {
                label: {
                  show: true,
                  color: '#fff',
                  fontSize: 12,
                  fontWeight: 'bold'
                },
                itemStyle: {
                  areaColor: '#ffa726',
                  borderColor: '#fff',
                  borderWidth: 2
                }
              },
              select: {
                label: {
                  show: true,
                  color: '#ff5722',
                  fontSize: 12,
                  fontWeight: 'bold'
                },
                itemStyle: {
                  areaColor: '#ff9800',
                  borderColor: '#ff5722',
                  borderWidth: 2
                }
              },
              itemStyle: {
                areaColor: '#f5f5f5',
                borderColor: '#ddd',
                borderWidth: 0.5
              },
              // ✅ 关键：为每个国家设置颜色
              data: mapData.map(item => {
                // 根据数据量确定颜色
                let color = '#f5f5f5' // 默认颜色

                const count = item.value || 0
                if (count <= 10) color = '#e0f7fa'
                else if (count <= 50) color = '#80deea'
                else if (count <= 100) color = '#4db6ac'
                else if (count <= 200) color = '#26a69a'
                else color = '#009688'

                return {
                  ...item,
                  itemStyle: {
                    areaColor: color
                  }
                }
              }),
              nameMap: this.isoToChineseName
            }
          ]
        }

        // 设置配置项
        this.chart.setOption(option)

        // 绑定点击事件
        this.chart.on('click', async (params) => {
          if (params.data && params.data.originalName) {
            await this.selectCountry(params.data.originalName)
          }
        })

        // 绑定鼠标悬停事件
        this.chart.on('mouseover', (params) => {
          if (this.chart && params.data) {
            // 高亮当前区域
            this.chart.dispatchAction({
              type: 'highlight',
              seriesIndex: 0,
              name: params.name
            })
          }
        })

        this.chart.on('mouseout', (params) => {
          if (this.chart && params.data) {
            // 取消高亮
            this.chart.dispatchAction({
              type: 'downplay',
              seriesIndex: 0,
              name: params.name
            })
          }
        })

        // 响应窗口大小变化
        window.addEventListener('resize', this.handleResize)

        this.chartReady = true
        console.log('ECharts地图初始化成功')

      } catch (error) {
        console.error('初始化ECharts地图失败:', error)
        throw error
      }
    },

    // ===============================
    // 5. 选择国家
    // ===============================
    async selectCountry(countryName) {
      try {
        this.selectedCountry = countryName
        this.countryDetail = null

        // 显示加载状态
        const loadingInstance = this.$loading({
          lock: true,
          text: `正在加载 ${countryName} 的详细数据...`,
          spinner: 'el-icon-loading',
          background: 'rgba(0, 0, 0, 0.7)'
        })

        // 获取国家详情
        const detailData = await this.fetchCountryDetail(countryName)
        this.countryDetail = detailData

        // 高亮选中国家
        if (this.chart && this.chartReady) {
          // 找到对应的ISO代码
          const countryData = this.countryRanking.find(c => c.country_name === countryName)
          if (countryData && countryData.country_code) {
            try {
              this.chart.dispatchAction({
                type: 'highlight',
                seriesIndex: 0,
                name: countryData.country_code
              })
            } catch (e) {
              console.warn('高亮国家失败:', e)
            }
          }
        }

        loadingInstance.close()
        this.$message.success(`已加载 ${countryName} 的详细数据`)

      } catch (error) {
        this.$message.error(`获取 ${countryName} 详情失败: ${error.message}`)

        // 如果API失败，提供基本信息
        const countryData = this.countryRanking.find(c => c.country_name === countryName)
        if (countryData) {
          this.countryDetail = {
            total_records: countryData.data_count,
            increased_count: 0,
            decreased_count: 0,
            avg_relevance_score: 0
          }
        }
      }
    },

    // ===============================
    // 6. 主要加载函数
    // ===============================
    async loadMapData() {
      try {
        // 重置所有关键状态
        this.loading = true;
        this.loadFailed = false;
        this.chartReady = false;
        this.selectedCountry = null;
        this.countryDetail = null;
        this.errorMessage = '';
        console.log('开始加载地图数据...')

        // 清理旧图表
        if (this.chart) {
          this.chart.dispose();
          this.chart = null;
        }
        console.log('开始重新加载地图数据...');

        // 1. 重新注册世界地图（每次进入都重新注册）
        await this.registerWorldMap();

        // 2. 获取数据
        const countryData = await this.fetchCountryStats();

        // 3. 重新初始化图表
        if (countryData && countryData.length > 0) {
          await this.initChart(countryData);
        } else {
          this.loadFailed = true;
          this.errorMessage = '未获取到国家数据';
          this.$message.warning('数据库中没有国家数据');
        }

      } catch (error) {
        console.error('地图数据加载失败:', error);
        this.loadFailed = true;
        this.errorMessage = error.message || '未知错误';
        this.$message.error(`地图加载失败: ${this.errorMessage}`);
      } finally {
        this.loading = false;
      }
    },

    // ===============================
    // 7. 辅助方法
    // ===============================
    retryLoad() {
      this.loadFailed = false
      this.errorMessage = ''
      this.loadMapData()
    },

    clearSelection() {
      this.selectedCountry = null
      this.countryDetail = null

      if (this.chart && this.chartReady) {
        try {
          this.chart.dispatchAction({
            type: 'downplay',
            seriesIndex: 0
          })
        } catch (e) {
          console.warn('清除高亮失败:', e)
        }
      }
    },

    viewCountryDetails() {
      if (this.selectedCountry) {
        this.$router.push({
          path: '/search-results',
          query: {
            country: this.selectedCountry,
            view: 'country'
          }
        })
      }
    },

    handleResize() {
      if (this.chart) {
        this.chart.resize()
      }
    }
  },
  mounted() {
    this.loadMapData()
  },
  activated() {
    // 当组件被 keep-alive 缓存并重新激活时调用
    if (!this.chart || !this.chartReady) {
      this.loadMapData();
    }
  },

  deactivated() {
    // 当组件被 keep-alive 缓存并停用时调用
    // 可以清理一些临时状态
    this.clearSelection();
  },

  beforeDestroy() {
    // 清理 ECharts 实例
    if (this.chart) {
      this.chart.dispose();
      this.chart = null;
    }
    window.removeEventListener('resize', this.handleResize);
  },

  beforeRouteLeave(to, from, next) {
    // 离开路由时清理
    this.clearSelection();
    next();
  }
}
</script>


<style scoped>
.world-map-section {
  padding: 20px;
  background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
  min-height: 100vh;
}

.container {
  max-width: 1600px;
  margin: 0 auto;
}
.world-map-section {
  padding: 20px;
  background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
  min-height: 100vh;
}

.container {
  max-width: 1600px;
  margin: 0 auto;
}

/* 标题样式 */
.section-header {
  margin-bottom: 30px;
}

.title-wrapper {
  display: flex;
  align-items: center;
  gap: 20px;
  background: white;
  padding: 25px 30px;
  border-radius: 16px;
  box-shadow: 0 6px 30px rgba(0, 0, 0, 0.08);
  border: 1px solid rgba(0, 0, 0, 0.05);
}

.title-icon {
  width: 70px;
  height: 70px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.title-icon i {
  font-size: 32px;
  color: white;
}

.section-title {
  font-size: 28px;
  font-weight: 700;
  color: #2c3e50;
  margin: 0;
  line-height: 1.2;
}

.section-subtitle {
  color: #667eea;
  font-size: 16px;
  margin: 8px 0 0 0;
  font-weight: 500;
  opacity: 0.9;
}

/* 地图仪表盘 */
.map-dashboard {
  display: grid;
  grid-template-columns: 1fr 400px;
  gap: 24px;
}

@media (max-width: 1200px) {
  .map-dashboard {
    grid-template-columns: 1fr;
  }
}

/* 地图容器 */
.map-container {
  background: white;
  border-radius: 16px;
  box-shadow: 0 6px 30px rgba(0, 0, 0, 0.08);
  overflow: hidden;
  border: 1px solid rgba(0, 0, 0, 0.05);
}

.map-wrapper {
  position: relative;
  min-height: 600px;
  padding: 20px;
}

.echarts-container {
  width: 100%;
  height: 600px;
  border-radius: 12px;
  overflow: hidden;
}

/* 加载状态 */
.loading-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(255, 255, 255, 0.95);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 100;
  border-radius: 16px;
}

.loading-spinner {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
  color: #667eea;
}

.loading-spinner i {
  font-size: 40px;
  animation: spin 1s linear infinite;
}

.loading-spinner span {
  font-size: 16px;
  font-weight: 500;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}

/* 错误状态 */
.error-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: white;
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 100;
  border-radius: 16px;
}

.error-content {
  text-align: center;
  padding: 40px;
  max-width: 400px;
}

.error-content i {
  font-size: 60px;
  color: #ff6b6b;
  margin-bottom: 20px;
}

.error-content h3 {
  color: #2c3e50;
  font-size: 22px;
  margin-bottom: 12px;
  font-weight: 600;
}

.error-content p {
  color: #666;
  font-size: 15px;
  margin-bottom: 24px;
  line-height: 1.5;
}

.error-content .el-button {
  padding: 10px 24px;
  font-size: 14px;
  border-radius: 8px;
}

/* 地图图例 */
.map-legend {
  position: absolute;
  bottom: 30px;
  right: 30px;
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  padding: 16px;
  border-radius: 10px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.3);
  min-width: 160px;
  z-index: 10;
}

.legend-title {
  font-size: 13px;
  font-weight: 600;
  color: #2c3e50;
  margin-bottom: 10px;
  text-align: center;
}

.legend-scale {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 10px;
}

.legend-color {
  width: 24px;
  height: 12px;
  border-radius: 3px;
  flex-shrink: 0;
}

.legend-label {
  font-size: 12px;
  color: #666;
  font-weight: 500;
}

/* 统计面板 */
.stats-panel {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

/* 面板头部 */
.stats-header {
  background: white;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.05);
  border: 1px solid rgba(0, 0, 0, 0.05);
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.stats-header h3 {
  margin: 0;
  color: #2c3e50;
  font-size: 18px;
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
}

.stats-header h3 i {
  color: #667eea;
}

.refresh-btn {
  color: #667eea;
  padding: 6px 12px;
  font-size: 14px;
}

.refresh-btn:hover {
  color: #4c6ef5;
  background: rgba(102, 126, 234, 0.1);
}

.refresh-btn i {
  margin-right: 4px;
}

/* 全局摘要 */
.global-summary {
  background: white;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.05);
  border: 1px solid rgba(0, 0, 0, 0.05);
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
}

.summary-item {
  text-align: center;
  padding: 12px;
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.05) 0%, rgba(118, 75, 162, 0.05) 100%);
  border-radius: 10px;
  border: 1px solid rgba(102, 126, 234, 0.1);
}

.summary-value {
  font-size: 24px;
  font-weight: 700;
  color: #667eea;
  margin-bottom: 6px;
  line-height: 1;
}

.summary-label {
  font-size: 13px;
  color: #666;
  font-weight: 500;
}

/* 国家排行 */
.country-ranking {
  background: white;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.05);
  border: 1px solid rgba(0, 0, 0, 0.05);
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.country-ranking h4 {
  margin: 0 0 16px 0;
  color: #2c3e50;
  font-size: 16px;
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
}

.country-ranking h4 i {
  color: #ffc107;
}

.ranking-list {
  flex: 1;
  max-height: 320px;
  overflow-y: auto;
  padding-right: 8px;
}

.ranking-list::-webkit-scrollbar {
  width: 6px;
}

.ranking-list::-webkit-scrollbar-track {
  background: #f1f1f1;
  border-radius: 3px;
}

.ranking-list::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 3px;
}

.ranking-list::-webkit-scrollbar-thumb:hover {
  background: #a1a1a1;
}

.ranking-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  border-radius: 10px;
  margin-bottom: 8px;
  cursor: pointer;
  transition: all 0.25s ease;
  border: 1px solid transparent;
  position: relative;
  overflow: hidden;
}

.ranking-item:hover {
  background: rgba(102, 126, 234, 0.05);
  border-color: rgba(102, 126, 234, 0.2);
  transform: translateX(4px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.1);
}

.ranking-item.top-3 {
  background: linear-gradient(135deg, rgba(255, 193, 7, 0.08) 0%, rgba(255, 152, 0, 0.08) 100%);
  border: 1px solid rgba(255, 193, 7, 0.2);
}

.ranking-item.top-3::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 3px;
  background: linear-gradient(90deg, #ffc107, #ff9800);
}

.ranking-order {
  width: 28px;
  text-align: center;
  flex-shrink: 0;
  font-weight: 600;
}

.medal i {
  font-size: 18px;
  display: inline-block;
  animation: bounce 2s infinite;
}

@keyframes bounce {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-5px); }
}

.medal i.mdi-trophy {
  color: #ffd700;
  text-shadow: 0 2px 4px rgba(255, 215, 0, 0.3);
}

.medal i.mdi-trophy-outline {
  color: #c0c0c0;
  text-shadow: 0 2px 4px rgba(192, 192, 192, 0.3);
}

.medal i.mdi-medal {
  color: #cd7f32;
  text-shadow: 0 2px 4px rgba(205, 127, 50, 0.3);
}

.order-number {
  font-weight: 600;
  color: #666;
  font-size: 14px;
}

.country-info {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 1;
  min-width: 0;
}

.country-flag {
  font-size: 20px;
  flex-shrink: 0;
  width: 24px;
  text-align: center;
}

.country-name {
  flex: 1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  color: #2c3e50;
  font-weight: 500;
  font-size: 14px;
}

.data-count {
  flex-shrink: 0;
  text-align: right;
  display: flex;
  align-items: baseline;
  gap: 2px;
}

.count-value {
  font-weight: 700;
  color: #667eea;
  font-size: 15px;
}

.count-label {
  font-size: 11px;
  color: #999;
  font-weight: 500;
}

/* 无数据状态 */
.no-data {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 20px;
  color: #999;
  text-align: center;
}

.no-data i {
  font-size: 48px;
  color: #ddd;
  margin-bottom: 16px;
  opacity: 0.6;
}

.no-data p {
  margin: 0;
  font-size: 14px;
}

/* 国家详情 */
.country-detail {
  background: white;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.05);
  border: 1px solid rgba(0, 0, 0, 0.05);
  animation: slideIn 0.3s ease;
}

@keyframes slideIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding-bottom: 16px;
  border-bottom: 1px solid rgba(0, 0, 0, 0.08);
}

.detail-header h4 {
  margin: 0;
  color: #2c3e50;
  font-size: 16px;
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 80%;
}

.detail-header h4 i {
  color: #2196f3;
}

.detail-header .el-button {
  color: #999;
  padding: 4px;
}

.detail-header .el-button:hover {
  color: #ff6b6b;
  background: rgba(255, 107, 107, 0.1);
}

.detail-stats {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
  margin-bottom: 20px;
}

.stat-item {
  text-align: center;
  padding: 16px 12px;
  background: linear-gradient(135deg, rgba(33, 150, 243, 0.05) 0%, rgba(3, 169, 244, 0.05) 100%);
  border-radius: 10px;
  border: 1px solid rgba(33, 150, 243, 0.1);
}

.stat-value {
  font-size: 20px;
  font-weight: 700;
  color: #2196f3;
  margin-bottom: 6px;
  line-height: 1;
}

.stat-label {
  font-size: 12px;
  color: #666;
  font-weight: 500;
}

.view-details-btn {
  width: 100%;
  padding: 12px;
  font-size: 14px;
  font-weight: 600;
  border-radius: 10px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  color: white;
  cursor: pointer;
  transition: all 0.3s ease;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.view-details-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 25px rgba(102, 126, 234, 0.3);
}

.view-details-btn i {
  font-size: 16px;
  transition: transform 0.3s ease;
}

.view-details-btn:hover i {
  transform: translateX(4px);
}

/* 无详情状态 */
.no-detail {
  background: rgba(102, 126, 234, 0.05);
  border-radius: 10px;
  padding: 20px;
  text-align: center;
  color: #667eea;
  border: 1px dashed rgba(102, 126, 234, 0.3);
}

.no-detail p {
  margin: 0;
  font-size: 14px;
  font-weight: 500;
}

/* 响应式设计 */
@media (max-width: 992px) {
  .container {
    padding: 0 16px;
  }

  .title-wrapper {
    flex-direction: column;
    text-align: center;
    gap: 16px;
    padding: 20px;
  }

  .section-title {
    font-size: 24px;
  }

  .global-summary {
    grid-template-columns: repeat(3, 1fr);
  }

  .summary-value {
    font-size: 20px;
  }
}

@media (max-width: 768px) {
  .world-map-section {
    padding: 16px;
  }

  .map-wrapper {
    min-height: 500px;
    padding: 16px;
  }

  .echarts-container {
    height: 500px;
  }

  .global-summary {
    grid-template-columns: repeat(3, 1fr);
    padding: 16px;
    gap: 12px;
  }

  .summary-item {
    padding: 10px;
  }

  .summary-value {
    font-size: 18px;
  }

  .stat-value {
    font-size: 18px;
  }

  .map-legend {
    position: relative;
    bottom: auto;
    right: auto;
    margin-top: 16px;
    width: calc(100% - 32px);
    background: white;
  }

  .legend-scale {
    flex-direction: row;
    justify-content: space-between;
    flex-wrap: wrap;
  }

  .legend-item {
    flex: 0 0 calc(33.333% - 8px);
  }
}

@media (max-width: 576px) {
  .section-header {
    margin-bottom: 20px;
  }

  .title-wrapper {
    padding: 16px;
  }

  .title-icon {
    width: 60px;
    height: 60px;
  }

  .title-icon i {
    font-size: 28px;
  }

  .section-title {
    font-size: 20px;
  }

  .section-subtitle {
    font-size: 14px;
  }

  .map-dashboard {
    gap: 16px;
  }

  .echarts-container {
    height: 400px;
  }

  .map-wrapper {
    min-height: 400px;
  }

  .global-summary {
    grid-template-columns: repeat(3, 1fr);
    padding: 12px;
  }

  .summary-value {
    font-size: 16px;
  }

  .summary-label {
    font-size: 11px;
  }

  .country-ranking {
    padding: 16px;
  }

  .ranking-item {
    padding: 10px;
    gap: 8px;
  }

  .country-name {
    font-size: 13px;
  }

  .count-value {
    font-size: 13px;
  }

  .detail-stats {
    grid-template-columns: 1fr;
    gap: 10px;
  }
}
</style>
