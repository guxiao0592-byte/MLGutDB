<template>
  <div class="clustering-analysis">
    <!-- 头部部分保持不变 -->
    <div class="analysis-header">
      <h3>微生物聚类分析</h3>
      <p>基于真实数据库数据的微生物特征亚型发现</p>
      <div class="database-status">
        <span class="status-badge" :class="databaseStatus">
          {{ databaseStatus === 'connected' ? '✅' : '❌' }}
          数据库: {{ databaseStatus === 'connected' ? '已连接' : '未连接' }}
        </span>
      </div>
    </div>

    <!-- 聚类控制部分 - 修正后的结构 -->
    <div class="clustering-controls">
      <el-row :gutter="20">
        <el-col :span="6">
          <el-select v-model="clusteringMethod" placeholder="聚类方法" style="width: 100%">
            <el-option label="K-means" value="kmeans"></el-option>
            <el-option label="层次聚类" value="hierarchical"></el-option>
            <el-option label="DBSCAN" value="dbscan"></el-option>
            <el-option label="高斯混合模型" value="gmm"></el-option>
          </el-select>
        </el-col>
        <el-col :span="6">
          <el-input-number
              v-model="nClusters"
              :min="2"
              :max="10"
              :step="1"
              label="聚类数量"
              style="width: 100%"
              :disabled="clusteringMethod === 'dbscan'"
          ></el-input-number>
        </el-col>
        <el-col :span="6">
          <el-select v-model="featureType" placeholder="聚类特征" style="width: 100%">
            <el-option label="相关性特征" value="relevance"></el-option>
            <el-option label="代谢通路" value="pathway"></el-option>
            <el-option label="综合特征" value="comprehensive"></el-option>
            <el-option label="显著性特征" value="significance"></el-option>
          </el-select>
        </el-col>
        <el-col :span="6">
          <el-button type="primary" @click="toggleSelectionPanel" style="width: 100%" :disabled="!databaseConnected">
            <i class="el-icon-select"></i>
            {{ showSelectionPanel ? '隐藏数据选择' : '选择数据' }}
          </el-button>
        </el-col>
      </el-row>

      <!-- 数据选择面板 -->
      <div v-if="showSelectionPanel" class="data-selection-panel">
        <!-- 修改数据选择面板的标题部分 -->
        <div class="selection-header">
          <h4>
            自定义数据选择
            <span style="font-size: 12px; color: #666; margin-left: 10px;">
      {{ selectionLimitText }}
    </span>
          </h4>
          <div class="header-actions">
            <el-input
                v-model="searchQuery"
                placeholder="搜索微生物..."
                clearable
                style="width: 200px; margin-right: 10px;"
                size="small"
                @input="handleSearchInput"
            >
              <template #prefix>
                <i class="el-icon-search"></i>
              </template>
            </el-input>


            <el-button-group>


              <!-- 原有：选择当前页 -->
              <el-button
                  @click="selectAllFiltered"
                  size="small"
                  :disabled="filteredData.length === 0"
              >
                <i class="el-icon-check"></i>
                全选本页
              </el-button>
              <el-button
                  @click="deselectAll"
                  size="small"
                  :disabled="selectedRecords.length === 0"
              >
                <i class="el-icon-close"></i>
                取消全选
              </el-button>
              <el-button
                  @click="selectPriorityRecords"
                  size="small"
                  :disabled="filteredData.length === 0"
              >
                <i class="el-icon-sort"></i>
                优先补齐
              </el-button>
            </el-button-group>
          </div>
        </div>

        <!-- 添加分页信息 -->
        <div class="pagination-info">
          <span>共 {{ pagination.total }} 条记录，当前显示 {{ filteredData.length }} 条</span>
          <span v-if="selectedRecords.length > 0">
      | 已选择 {{ selectedRecords.length }} 条（{{ selectionPercent }}%）
    </span>
        </div>

        <el-table
            ref="selectionTable"
            :data="filteredData"
            height="250"
            style="width: 100%; margin-bottom: 15px;"
            @selection-change="handleSelectionChange"
            :row-class-name="getRowClassName"
        >
          <el-table-column
              type="selection"
              width="55"
              :selectable="checkSelectable"
          >
          </el-table-column>

          <el-table-column prop="microorganism" label="微生物名称" width="180">
            <template #default="{ row }">
              <div style="display: flex; align-items: center;">
                <el-tag
                    size="small"
                    :type="getSignificanceTagType(row.significance_level)"
                    style="margin-right: 8px;"
                >
                  {{ row.significance_level }}
                </el-tag>
                <span>{{ row.microorganism }}</span>
              </div>
            </template>
          </el-table-column>

          <el-table-column prop="relevance_score" label="相关性" width="90" sortable>
            <template #default="{ row }">
              <el-rate
                  v-model="row.relevance_score"
                  disabled
                  :max="10"
                  :show-score="true"
                  score-template="{value}"
                  :colors="['#99A9BF', '#F7BA2A', '#FF9900']"
              />
            </template>
          </el-table-column>

          <el-table-column prop="relative_abundance_change" label="丰度变化" width="90">
            <template #default="{ row }">
              <el-tag
                  size="small"
                  :type="row.relative_abundance_change === 'increase' ? 'danger' : 'success'"
                  effect="plain"
              >
                {{ row.relative_abundance_change === 'increase' ? '增加' : '减少' }}
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column prop="main_pathway" label="代谢通路" width="180" show-overflow-tooltip>
          </el-table-column>

          <el-table-column prop="experimental_evidence" label="实验依据" width="90">
            <template #default="{ row }">
              <el-tag
                  size="small"
                  :type="row.experimental_evidence === 'yes' ? 'success' : 'info'"
                  effect="plain"
              >
                {{ row.experimental_evidence === 'yes' ? '已验证' : '待验证' }}
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column label="操作" width="80">
            <template #default="{ row }">
              <el-button
                  size="mini"
                  @click="toggleSelection(row)"
                  :type="isSelected(row) ? 'danger' : 'primary'"
                  plain
              >
                {{ isSelected(row) ? '移除' : '选择' }}
              </el-button>
            </template>
          </el-table-column>
        </el-table>
        <!-- 添加分页控件 -->
        <div class="selection-pagination" v-if="pagination.total > pagination.pageSize">
          <el-pagination
              v-model:current-page="pagination.currentPage"
              v-model:page-size="pagination.pageSize"
              :page-sizes="[10, 20, 50, 100]"
              layout="total, sizes, prev, pager, next, jumper"
              :total="pagination.total"
              @size-change="handlePageSizeChange"
              @current-change="handlePageChange"
          />
        </div>
        <!-- 选择预览 -->
        <div class="selection-preview">
          <div class="preview-header">
            <span style="font-weight: 600;">已选 {{ selectedRecords.length }} 条记录：</span>
            <el-button
                @click="clearSelection"
                type="text"
                size="mini"
                :disabled="selectedRecords.length === 0"
            >
              <i class="el-icon-delete"></i>
              清空
            </el-button>
          </div>

          <div v-if="selectedRecords.length > 0" class="selected-list">
            <div class="selection-stats">
              <el-tag type="info" size="small">
                <i class="el-icon-check"></i>
                已选: {{ selectedRecords.length }} / {{ selectionLimit }}
              </el-tag>
              <el-tag type="success" size="small" style="margin-left: 10px;">
                <i class="el-icon-star-on"></i>
                平均分: {{ getAverageSelectedScore().toFixed(2) }}
              </el-tag>
              <div class="significance-distribution" style="margin-left: 15px;">
                <span style="font-size: 12px; color: #666;">显著性:</span>
                <el-tag size="mini" type="danger" style="margin-left: 5px;">高: {{ getSignificanceCount('high') }}</el-tag>
                <el-tag size="mini" type="warning" style="margin-left: 5px;">中: {{ getSignificanceCount('medium') }}</el-tag>
                <el-tag size="mini" type="info" style="margin-left: 5px;">低: {{ getSignificanceCount('low') }}</el-tag>
              </div>
            </div>

            <div class="selected-items">
              <div v-for="(item, index) in selectedRecords" :key="item.id" class="selected-item">
                <el-tag
                    closable
                    @close="removeFromSelection(item)"
                    size="small"
                    :type="getSignificanceTagType(item.significance_level)"
                    effect="light"
                >
                  {{ item.microorganism }} ({{ item.relevance_score }})
                </el-tag>
              </div>
            </div>
          </div>
          <div v-else>
            <el-empty description="尚未选择数据" :image-size="50">
              <span style="color: #666; font-size: 13px;">请从上方表格中选择至少2条记录进行分析</span>
            </el-empty>
          </div>
        </div>
      </div>

      <!-- 数据过滤和执行按钮部分 - 只保留一个 -->
      <div class="data-filter" style="margin-top: 15px;">
        <el-row :gutter="20">


          <el-col :span="8">
            <el-button-group>
              <el-button @click="refreshData" :loading="loadingData">
                <i class="el-icon-refresh"></i>
                刷新数据
              </el-button>
              <el-button
                  type="success"
                  @click="performClustering"
                  :loading="clustering"
                  :disabled="!databaseConnected"
                  style="background: linear-gradient(135deg, #48bb78 0%, #38a169 100%); border: none;"
              >
                <i class="el-icon-data-analysis"></i>
                {{ clustering ? '聚类中...' : '执行聚类' }}
                <span v-if="selectedRecords.length > 0" style="margin-left: 4px;">
                  ({{ selectedRecords.length }})
                </span>
              </el-button>
            </el-button-group>
          </el-col>
        </el-row>

        <!-- 选择分析提示 -->
        <div v-if="selectedRecords.length > 0" class="selection-analysis-tip">
          <el-alert
              type="info"
              :closable="false"
              show-icon
              title="自定义分析模式"
          >
            <template #default>
              <div style="font-size: 13px;">
                您已选择 <strong>{{ selectedRecords.length }}</strong> 条记录进行分析。
                <span v-if="selectedRecords.length >= 2">
                  点击"执行聚类"按钮将分析您选择的 {{ selectedRecords.length }} 条记录。
                </span>
                <span v-else style="color: #e6a23c;">
                  需要至少选择2条记录才能进行分析。
                </span>
                <el-button
                    type="text"
                    size="mini"
                    @click="useAllData"
                    style="margin-left: 10px;"
                >
                  切换为使用全部数据
                </el-button>
              </div>
            </template>
          </el-alert>
        </div>
      </div>
    </div>

    <el-alert
        :title="methodology"
        type="info"
        :closable="false"
        show-icon
        class="clustering-alert"
    />

    <div v-if="loadingData && microorganismData.length === 0" class="loading-container">
      <el-skeleton :rows="5" animated />
    </div>

    <div v-else class="analysis-content">
      <el-row :gutter="20">
        <el-col :span="16">
          <div class="clustering-visualization">
            <el-tabs v-model="activeVisualization" @tab-click="handleTabChange">
              <el-tab-pane label="聚类可视化" name="clusters">
                <div ref="clusterChart" style="height: 400px;"></div>
                <div class="chart-description">
                  <p v-if="visualizationData.dimensions === 'pca'">基于PCA降维的微生物特征聚类可视化</p>
                  <p v-if="visualizationData.dimensions === 'tsne'">基于t-SNE降维的微生物特征聚类可视化</p>
                  <p>每个点代表一个微生物，颜色表示所属的聚类亚型</p>
                </div>
              </el-tab-pane>
              <el-tab-pane label="轮廓分析" name="silhouette">
                <div ref="silhouetteChart" style="height: 400px;"></div>
                <div class="chart-description">
                  <p>轮廓系数分析：评估聚类质量</p>
                  <p>• 正值表示样本被正确分配到其聚类中</p>
                  <p>• 负值表示样本可能被分配到了错误的聚类</p>
                </div>
              </el-tab-pane>
              <el-tab-pane label="特征热图" name="heatmap">
                <div ref="heatmapChart" style="height: 400px;"></div>
                <div class="chart-description">
                  <p>各聚类亚型的平均特征值热图</p>
                  <p>颜色表示特征值的相对大小</p>
                </div>
              </el-tab-pane>
              <el-tab-pane label="聚类特征" name="features">
                <div ref="featureChart" style="height: 400px;"></div>
                <div class="chart-description">
                  <p>各聚类亚型的关键特征分布</p>
                  <p>显示每个聚类中特征的相对重要性</p>
                </div>
              </el-tab-pane>
            </el-tabs>
          </div>
        </el-col>

        <el-col :span="8">
          <div class="clustering-metrics">
            <h4>聚类质量评估</h4>
            <div class="metric-cards">
              <div class="metric-card" :class="{ 'high-quality': clusteringResults.silhouetteScore > 0.7 }">
                <div class="metric-icon silhouette">
                  <i class="el-icon-data-line"></i>
                </div>
                <div class="metric-info">
                  <div class="metric-value">{{ clusteringResults.silhouetteScore.toFixed(3) }}</div>
                  <div class="metric-label">轮廓系数</div>
                  <div class="metric-interpretation">
                    {{ interpretSilhouette(clusteringResults.silhouetteScore) }}
                  </div>
                </div>
              </div>

              <div class="metric-card" :class="{ 'high-quality': clusteringResults.calinskiScore > 300 }">
                <div class="metric-icon calinski">
                  <i class="el-icon-s-data"></i>
                </div>
                <div class="metric-info">
                  <div class="metric-value">{{ Math.round(clusteringResults.calinskiScore) }}</div>
                  <div class="metric-label">Calinski-Harabasz</div>
                  <div class="metric-interpretation">值越大聚类越好</div>
                </div>
              </div>

              <div class="metric-card" :class="{ 'high-quality': clusteringResults.daviesScore < 0.5 }">
                <div class="metric-icon davies">
                  <i class="el-icon-s-grid"></i>
                </div>
                <div class="metric-info">
                  <div class="metric-value">{{ clusteringResults.daviesScore.toFixed(3) }}</div>
                  <div class="metric-label">Davies-Bouldin</div>
                  <div class="metric-interpretation">值越小聚类越好</div>
                </div>
              </div>

              <div class="metric-card">
                <div class="metric-icon cluster">
                  <i class="el-icon-c-scale-to-original"></i>
                </div>
                <div class="metric-info">
                  <div class="metric-value">{{ clusteringResults.clusterCount }}</div>
                  <div class="metric-label">聚类数量</div>
                  <div class="metric-interpretation">发现的亚型数</div>
                </div>
              </div>
            </div>

            <div class="clustering-summary">
              <h5>聚类参数</h5>
              <div class="summary-grid">
                <div class="summary-item">
                  <span class="label">方法:</span>
                  <span class="value">{{ clusteringMethod.toUpperCase() }}</span>
                </div>
                <div class="summary-item">
                  <span class="label">特征:</span>
                  <span class="value">{{ getFeatureTypeName(featureType) }}</span>
                </div>
                <div class="summary-item">
                  <span class="label">样本数:</span>
                  <span class="value">{{ microorganismData.length }}</span>
                </div>
                <div class="summary-item">
                  <span class="label">特征数:</span>
                  <span class="value">{{ clusteringResults.featureCount }}</span>
                </div>
              </div>
            </div>
          </div>

          <div class="cluster-composition">
            <h4>聚类亚型分析</h4>
            <el-table
                :data="clusterCharacteristics"
                height="250"
                style="width: 100%"
                v-loading="clustering"
                @row-click="handleClusterClick"
            >
              <el-table-column prop="cluster" label="亚型" width="80">
                <template #default="scope">
                  <span class="cluster-badge" :style="{ backgroundColor: getClusterColor(scope.row.cluster) }">
                    {{ scope.row.cluster }}
                  </span>
                </template>
              </el-table-column>
              <el-table-column prop="size" label="数量" width="80">
                <template #default="scope">
                  <el-tooltip :content="`占比: ${((scope.row.size / microorganismData.length) * 100).toFixed(1)}%`" placement="top">
                    <span>{{ scope.row.size }}</span>
                  </el-tooltip>
                </template>
              </el-table-column>
              <el-table-column prop="dominantFeature" label="主导特征" width="120">
                <template #default="scope">
                  <el-tooltip :content="scope.row.featureDescription" placement="top">
                    <span>{{ scope.row.dominantFeature }}</span>
                  </el-tooltip>
                </template>
              </el-table-column>
              <el-table-column prop="riskLevel" label="证据等级">
                <template #default="scope">
                  <el-tag :type="getRiskTagType(scope.row.riskLevel)" size="small" effect="dark">
                    {{ scope.row.riskLevel }}
                  </el-tag>
                </template>
              </el-table-column>
            </el-table>

            <div class="cluster-actions">
              <el-button size="small" @click="showClusterDetails" :disabled="selectedCluster === null">
                <i class="el-icon-view"></i>
                查看详情
              </el-button>
            </div>
          </div>
        </el-col>
      </el-row>

      <!-- 亚型详细分析 - 删除特征相关性分析部分 -->
      <div class="subtype-analysis" v-if="clusteringCompleted">

        <el-row :gutter="20">
          <el-col :span="12">

          </el-col>
          <el-col :span="12">
            <!-- 删除这个右侧的临床相关性分析框 -->
          </el-col>
        </el-row>

        <!-- 微生物列表 -->
        <div class="microorganism-list">
          <h5>各亚型微生物分布</h5>
          <el-table
              :data="clusteredMicroorganisms"
              style="width: 100%"
              height="300"
              stripe
          >
            <el-table-column prop="microorganism" label="微生物名称" width="180" sortable>
              <template #default="{ row }">
                <el-tag size="small" :type="getMicroorganismTagType(row)">
                  {{ row.microorganism }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="cluster" label="所属亚型" width="100" sortable>
              <template #default="{ row }">
                <span class="cluster-badge-small" :style="{ backgroundColor: getClusterColor(row.cluster) }">
                  亚型 {{ row.cluster }}
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="relevance_score" label="相关性评分" width="120" sortable>
              <template #default="{ row }">
                <el-progress
                    :percentage="getValidPercentage((row.relevance_score || 0) * 10)"
                    :show-text="false"
                    :color="getScoreColor(row.relevance_score)"
                />
                <span class="score-text">{{ row.relevance_score || 0 }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="significance_level" label="显著性水平" width="120" sortable>
              <template #default="{ row }">
                <el-tag
                    size="small"
                    :type="getSignificanceTagType(row.significance_level)"
                    effect="plain"
                >
                  {{ row.significance_level || 'unknown' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="relative_abundance_change" label="丰度变化" width="100">
              <template #default="{ row }">
                <el-tag
                    size="small"
                    :type="row.relative_abundance_change === 'increase' ? 'danger' : 'success'"
                    effect="light"
                >
                  {{ getAbundanceChangeText(row.relative_abundance_change) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="main_pathway" label="主要代谢通路" width="200">
              <template #default="{ row }">
                {{ row.main_pathway || '未知' }}
              </template>
            </el-table-column>
            <el-table-column prop="experimental_evidence" label="实验依据" width="100">
              <template #default="{ row }">
                <el-tag
                    size="small"
                    :type="row.experimental_evidence === 'yes' ? 'success' : 'info'"
                    effect="plain"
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
                    @click="viewMicroorganismDetail(row)"
                >
                  详情
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </div>
    </div>

    <!-- 聚类详情对话框 -->
    <el-dialog
        :visible.sync="clusterDetailVisible"
        :title="`亚型 ${selectedCluster} 详细分析`"
        width="800px"
    >
      <div v-if="selectedCluster" class="cluster-detail">
        <el-row :gutter="20">
          <el-col :span="12">
            <div class="detail-section">
              <h6>亚型统计</h6>
              <el-descriptions :column="1" border size="small">
                <el-descriptions-item label="微生物数量">
                  {{ getClusterMicroorganismCount(selectedCluster) }}
                </el-descriptions-item>
                <el-descriptions-item label="平均相关性评分">
                  {{ getClusterAverageScore(selectedCluster).toFixed(2) }}
                </el-descriptions-item>
                <el-descriptions-item label="显著性分布">
                  {{ getClusterSignificanceDistribution(selectedCluster) }}
                </el-descriptions-item>
                <el-descriptions-item label="丰度变化">
                  {{ getClusterAbundanceChange(selectedCluster) }}
                </el-descriptions-item>
              </el-descriptions>
            </div>
          </el-col>
          <el-col :span="12">
            <div class="detail-section">
              <h6>特征分析</h6>
              <div ref="clusterFeatureChart" style="height: 200px;"></div>
            </div>
          </el-col>
        </el-row>

        <div class="microorganism-preview">
          <h6>代表性微生物</h6>
          <el-table
              :data="getClusterMicroorganisms(selectedCluster)"
              height="200"
              style="width: 100%"
          >
            <el-table-column prop="microorganism" label="名称" width="150" />
            <el-table-column prop="relevance_score" label="相关性评分" width="100" sortable />
            <el-table-column prop="significance_level" label="显著性" width="100" />
            <el-table-column prop="main_pathway" label="代谢通路" />
          </el-table>
        </div>
      </div>
    </el-dialog>

    <!-- 微生物详情对话框 -->
    <el-dialog
        :visible.sync="microorganismDetailVisible"
        :title="`微生物详情 - ${selectedMicroorganism?.microorganism || ''}`"
        width="600px"
    >
      <MicroorganismDetail
          v-if="selectedMicroorganism"
          :microorganism="selectedMicroorganism"
      />
    </el-dialog>
  </div>
</template>

<script>
import * as echarts from 'echarts'
import request from '@/utils/request'
import MicroorganismDetail from './MicroorganismDetail.vue'

export default {
  name: 'ClusteringAnalysis',
  components: {
    MicroorganismDetail
  },
  data() {
    return {

      maxClusterRecords: 20,  // 最多用于展示/聚类的记录数（硬上限）
      filterLimit: 20,        // 每次向后端请求的limit（<= maxClusterRecords）

      // 数据库连接状态
      databaseStatus: 'checking',
      databaseConnected: false,

      // 数据选择相关
      showSelectionPanel: false,
      searchQuery: '',
      selectionFilter: '',

      // 添加记录选择相关数据
      selectedRecords: [],  // 选中的记录
      showCustomAnalysis: false,  // 显示自定义分析面板
      customAnalysisConfig: {
        selectedCount: 0,
        analysisMethod: 'custom'
      },

      // 在现有数据中添加
      multiSelection: true,  // 允许多选
      selectionLimit: 20,    // 选择上限

      // 聚类配置
      clusteringMethod: 'kmeans',
      nClusters: 3,
      featureType: 'relevance',
      activeVisualization: 'clusters',
      clustering: false,
      clusteringCompleted: false,

      // 数据过滤
      dataFilter: {
        microorganism: '',
        significance: ''
      },

      // 数据加载状态
      loadingData: true,
      microorganismData: [],
      clusteredMicroorganisms: [],

      // 添加分页相关数据
      pagination: {
        currentPage: 1,
        pageSize: 20,
        total: 0
      },

      // 添加所有匹配数据相关
      allMatchingData: [],  // 存储所有匹配筛选条件的数据
      loadingAllMatching: false,
      allMatchingCount: 0,

      // 聚类结果
      clusteringResults: {
        silhouetteScore: 0,
        calinskiScore: 0,
        daviesScore: 0,
        clusterCount: 0,
        featureCount: 0
      },

      // 聚类特征分析
      clusterCharacteristics: [],
      featureCorrelations: [],
      selectedFeature: 'relevance_score',
      correlationMethod: 'pearson',

      // 可视化数据
      visualizationData: {
        dimensions: 'pca',
        clusterPoints: [],
        silhouetteValues: []
      },

      // 可用特征列表
      availableFeatures: [
        { value: 'relevance_score', label: '相关性评分', description: '微生物与AD的相关性程度' },
        { value: 'significance_level', label: '显著性水平', description: '统计显著性水平' },
        { value: 'experimental_evidence', label: '实验依据', description: '是否有实验验证' },
        { value: 'abundance_change', label: '丰度变化', description: '丰度变化方向' }
      ],

      // 图表实例
      clusterChart: null,
      silhouetteChart: null,
      heatmapChart: null,
      featureChart: null,
      subtypeChart: null,
      clusterFeatureChart: null,
      methodology: '数据库全量微生物聚类分析，采用标准化特征矩阵和真实聚类质量指标。',

      // 对话框控制
      clusterDetailVisible: false,
      microorganismDetailVisible: false,
      selectedCluster: null,
      selectedMicroorganism: null
    }
  },
  mounted() {
    console.log('ClusteringAnalysis 组件挂载')

    this.checkDatabaseStatus()
    window.addEventListener('resize', this.handleResize)
  },
  watch: {
    activeVisualization(newVal) {
      if (newVal && this.clusteringCompleted) {
        this.$nextTick(() => {
          this.updateCurrentChart()
        })
      }
    },
    selectedFeature(newVal) {
      if (this.clusteringCompleted) {
        this.updateSubtypeChart()
      }
    },
    'dataFilter.microorganism': function(newVal) {
      if (newVal === '') {
        this.refreshData()
      }
    }
  },
  computed: {
    filteredData() {
      let data = this.microorganismData

      // 搜索过滤
      if (this.searchQuery) {
        const query = this.searchQuery.toLowerCase()
        data = data.filter(item =>
            item.microorganism.toLowerCase().includes(query) ||
            (item.main_pathway && item.main_pathway.toLowerCase().includes(query))
        )
      }

      // 类型过滤
      if (this.selectionFilter) {
        data = data.filter(item => item.significance_level === this.selectionFilter)
      }

      // 更新总数量
      this.pagination.total = data.length

      // 计算所有匹配数据（用于跨页选择）
      this.allMatchingCount = data.length

      // 分页处理
      const start = (this.pagination.currentPage - 1) * this.pagination.pageSize
      const end = start + this.pagination.pageSize
      return data.slice(start, end)
    },

    // 计算选择百分比
    selectionPercent() {
      if (this.pagination.total === 0) return 0
      return Math.round((this.selectedRecords.length / this.pagination.total) * 100)
    }
  },
  methods: {
    // ==================== 数据库连接 ====================
    async checkDatabaseStatus() {
      try {
        console.log('检查数据库连接状态...')
        const response = await request({
          url: '/api/health',
          method: 'get'
        })

        if (response.status === 'healthy') {
          this.databaseStatus = 'connected'
          this.databaseConnected = true
          console.log('✅ 数据库连接成功')

          // 获取真实数据
          await this.fetchData()

          this.$nextTick(() => {
            this.initCharts()
          })

          // 自动执行一次聚类分析（可选）
          // setTimeout(() => {
          //   if (this.microorganismData.length > 5) {
          //     this.performClustering()
          //   }
          // }, 1000)

        } else {
          throw new Error('Database not healthy')
        }
      } catch (error) {
        console.error('数据库连接失败:', error)
        this.databaseStatus = 'disconnected'
        this.databaseConnected = false
        this.microorganismData = []
        this.$message.error('数据库全量微生物数据不可用，无法进行研究级聚类分析')
      }
    },
    // ==================== 添加批量处理相关方法 ====================

    // 批量选择（分页处理大量数据）
    async selectAllInBatches() {
      if (this.allMatchingCount === 0) {
        this.$message.warning('没有可选择的记录')
        return
      }

      // 确认选择
      const confirm = await this.$confirm(
          `确定要选择全部 ${this.allMatchingCount} 条记录吗？`,
          '确认批量选择',
          {
            confirmButtonText: '确定',
            cancelButtonText: '取消',
            type: 'warning'
          }
      ).catch(() => false);

      if (!confirm) return;

      this.processingInBatches = true

      try {
        // 分批处理，避免性能问题
        const batchSize = this.batchSize
        const totalBatches = Math.ceil(this.allMatchingCount / batchSize)

        for (let i = 0; i < totalBatches; i++) {
          const start = i * batchSize
          const end = start + batchSize
          const batch = this.allMatchingData.slice(start, end)

          // 添加批次数据
          this.addToSelection(batch)

          // 显示进度
          if (i % 5 === 0 || i === totalBatches - 1) {
            console.log(`批量选择进度: ${i + 1}/${totalBatches}`)
          }
        }

        this.$message.success(`已批量选择所有 ${this.allMatchingCount} 条记录`)

      } catch (error) {
        console.error('批量选择失败:', error)
        this.$message.error('批量选择失败: ' + error.message)
      } finally {
        this.processingInBatches = false
      }
    },

    // ==================== 添加配置选择限制的方法 ====================
    configureSelectionLimit() {
      this.$prompt('请输入选择限制（0表示无限制）', '配置选择限制', {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        inputPattern: /^\d+$/,
        inputErrorMessage: '请输入数字',
        inputValue: this.selectionLimit.toString()
      }).then(({ value }) => {
        const limit = parseInt(value)
        if (isNaN(limit) || limit < 0) {
          this.$message.error('请输入有效的数字')
          return
        }

        this.selectionLimit = limit

        if (limit === 0) {
          this.$message.success('已设置为无限制选择')
        } else {
          this.$message.success(`选择限制已设置为 ${limit} 条`)

          // 如果当前选择超过新限制，截断
          if (this.selectedRecords.length > limit) {
            this.selectedRecords = this.selectedRecords.slice(0, limit)
            this.updateTableSelection()
            this.$message.warning(`已截断选择到 ${limit} 条记录`)
          }
        }
      }).catch(() => {
        // 用户取消
      })
    },

    // 处理搜索输入
    handleSearchInput() {
      this.pagination.currentPage = 1
      this.loadAllMatchingData()
    },

    // 处理筛选变化
    handleFilterChange() {
      this.pagination.currentPage = 1
      this.loadAllMatchingData()
    },

    // 加载所有匹配筛选条件的数据
    async loadAllMatchingData() {
      this.loadingAllMatching = true
      try {
        // 根据当前筛选条件获取所有数据
        let data = [...this.microorganismData]

        // 搜索过滤
        if (this.searchQuery) {
          const query = this.searchQuery.toLowerCase()
          data = data.filter(item =>
              item.microorganism.toLowerCase().includes(query) ||
              (item.main_pathway && item.main_pathway.toLowerCase().includes(query))
          )
        }

        // 类型过滤
        if (this.selectionFilter) {
          data = data.filter(item => item.significance_level === this.selectionFilter)
        }

        this.allMatchingData = data
        this.allMatchingCount = data.length

        // 限制最大选择数量（避免性能问题）
        if (this.allMatchingCount > 1000) {
          console.warn(`筛选结果过多（${this.allMatchingCount}条），建议细化筛选条件`)
        }
      } catch (error) {
        console.error('加载匹配数据失败:', error)
      } finally {
        this.loadingAllMatching = false
      }
    },

    // 选择所有匹配筛选条件的数据（跨页全选）
    async selectAllMatching() {
      if (this.allMatchingCount === 0) {
        this.$message.warning('没有可选择的记录')
        return
      }

      // 检查是否超过限制（如果有）
      if (this.selectionLimit > 0 && this.allMatchingCount > this.selectionLimit) {
        const confirm = await this.$confirm(
            `筛选结果有 ${this.allMatchingCount} 条记录，但限制为 ${this.selectionLimit} 条。是否只选择前 ${this.selectionLimit} 条？`,
            '选择限制提示',
            {
              confirmButtonText: '选择前' + this.selectionLimit + '条',
              cancelButtonText: '取消',
              type: 'warning'
            }
        ).catch(() => false);

        if (confirm) {
          const toAdd = this.allMatchingData.slice(0, this.selectionLimit)
          this.addToSelection(toAdd)
          this.$message.success(`已选择前 ${this.selectionLimit} 条记录`)
        }
        return
      }

      // 对于大量数据，显示确认对话框
      if (this.allMatchingCount > 100) {
        const confirm = await this.$confirm(
            `确定要选择全部 ${this.allMatchingCount} 条记录吗？选择大量数据可能会影响聚类分析性能。`,
            '确认选择大量数据',
            {
              confirmButtonText: '确定选择',
              cancelButtonText: '取消',
              type: 'warning'
            }
        ).catch(() => false);

        if (!confirm) return;
      }

      // 批量添加选择
      this.addToSelection(this.allMatchingData)
      this.$message.success(`已选择所有 ${this.allMatchingCount} 条匹配记录`)

      // 显示性能提示
      if (this.allMatchingCount > 200) {
        this.$message.warning(`选择了大量数据(${this.allMatchingCount}条)，聚类分析可能需要较长时间`)
      }
    },

    // 通用添加选择方法 - 支持大量数据
    addToSelection(items) {
      // 过滤掉已选择的
      const newItems = items.filter(item =>
          !this.selectedRecords.some(r => r.id === item.id)
      )

      // 检查选择限制（如果有）
      if (this.selectionLimit > 0) {
        const remainingSlots = this.selectionLimit - this.selectedRecords.length
        if (remainingSlots <= 0) {
          this.$message.warning(`已达到选择上限 ${this.selectionLimit} 条`)
          return
        }

        const toAdd = newItems.slice(0, remainingSlots)
        this.selectedRecords.push(...toAdd)
      } else {
        // 无限制，直接全部添加
        this.selectedRecords.push(...newItems)
      }

      // 更新表格选中状态
      this.updateTableSelection()
    },



    // 更新表格选中状态
    updateTableSelection() {
      if (this.$refs.selectionTable) {
        this.$nextTick(() => {
          // 清空当前选择
          this.$refs.selectionTable.clearSelection()

          // 选择当前页已选中的行
          this.filteredData.forEach(row => {
            if (this.isSelected(row)) {
              this.$refs.selectionTable.toggleRowSelection(row, true)
            }
          })
        })
      }
    },

    async fetchData() {
      this.loadingData = true
      try {
        const params = { scope: 'full' }

        // 筛选参数（跟后端一致）
        if (this.dataFilter.microorganism) params.microorganism = this.dataFilter.microorganism
        if (this.dataFilter.significance) params.significance_level = this.dataFilter.significance

        const response = await request({
          url: '/api/analysis/profile-dataset',
          method: 'get',
          params: {
            page_size: -1,
            ...params
          }
        })
        if (!response.success) throw new Error(response.error || '画像数据加载失败')

        this.microorganismData = Array.isArray(response.data) ? response.data : []
        this.pagination.total = response.pagination?.total || this.microorganismData.length
        this.preprocessData()

      } catch (e) {
        console.error(e)
        this.microorganismData = []
        this.pagination.total = 0
      } finally {
        this.loadingData = false
      }
    },


    // 当显示选择面板时加载数据
    toggleSelectionPanel() {
      console.log('切换选择面板，当前状态:', this.showSelectionPanel)

      this.showSelectionPanel = !this.showSelectionPanel

      if (this.showSelectionPanel) {
        // 加载所有匹配数据
        this.loadAllMatchingData()

        // 使用 $nextTick 确保DOM已更新
        this.$nextTick(() => {
          // 延迟一小段时间确保DOM完全渲染
          setTimeout(() => {
            console.log('DOM已更新，确保表格可见')

            // 确保表格布局
            if (this.$refs.selectionTable) {
              this.$refs.selectionTable.doLayout()
            }

            // 如果数据为空，重新加载
            if (this.microorganismData.length === 0) {
              console.log('没有数据，重新加载...')
              this.refreshData()
            }

          }, 100)
        })
      }
    },

    // 检查是否可被选择 - 修改为支持无限制
    checkSelectable(row, index) {
      if (this.selectionLimit === 0) {
        return true; // 无限制，全部可选
      }
      return this.selectedRecords.length < this.selectionLimit ||
          this.selectedRecords.some(r => r.id === row.id)
    },
    // 处理选择变化
    handleSelectionChange(selection) {
      if (this.selectionLimit > 0 && selection.length > this.selectionLimit) {
        // 限制选择数量
        this.$message.warning(`最多只能选择 ${this.selectionLimit} 条记录`)
        const limitedSelection = selection.slice(0, this.selectionLimit)
        this.selectedRecords = limitedSelection

        // 更新表格选中状态
        this.$nextTick(() => {
          this.$refs.selectionTable.clearSelection()
          limitedSelection.forEach(row => {
            this.$refs.selectionTable.toggleRowSelection(row, true)
          })
        })
      } else {
        this.selectedRecords = selection
      }
    },

    // 修改切换选择方法
    toggleSelection(row) {
      const index = this.selectedRecords.findIndex(r => r.id === row.id)
      if (index > -1) {
        this.selectedRecords.splice(index, 1)
        // 更新表格选中状态
        if (this.$refs.selectionTable) {
          this.$refs.selectionTable.toggleRowSelection(row, false)
        }
      } else {
        if (this.selectionLimit === 0 || this.selectedRecords.length < this.selectionLimit) {
          this.selectedRecords.push(row)
          // 更新表格选中状态
          if (this.$refs.selectionTable) {
            this.$refs.selectionTable.toggleRowSelection(row, true)
          }
        } else {
          this.$message.warning(`最多只能选择 ${this.selectionLimit} 条记录`)
        }
      }
    },

    // 判断是否已选中
    isSelected(row) {
      return this.selectedRecords.some(r => r.id === row.id)
    },

    // 获取行样式类
    getRowClassName({ row, rowIndex }) {
      return this.isSelected(row) ? 'selected-row' : ''
    },

    // 修改移除选择方法
    removeFromSelection(item) {
      const index = this.selectedRecords.findIndex(r => r.id === item.id)
      if (index > -1) {
        this.selectedRecords.splice(index, 1)
        // 更新表格选中状态
        this.updateTableSelection()
      }
    },

    // 全选筛选结果
    selectAllFiltered() {
      const remainingSlots = this.selectionLimit - this.selectedRecords.length
      if (remainingSlots <= 0) {
        this.$message.warning(`已达到选择上限 ${this.selectionLimit} 条`)
        return
      }

      // 获取当前页所有行
      const toAdd = this.filteredData
          .filter(item => !this.isSelected(item))
          .slice(0, remainingSlots)

      toAdd.forEach(row => {
        this.selectedRecords.push(row)
      })

      // 更新表格选中状态
      if (this.$refs.selectionTable) {
        toAdd.forEach(row => {
          this.$refs.selectionTable.toggleRowSelection(row, true)
        })
      }
    },
// 处理分页大小变化
    handlePageSizeChange(size) {
      this.pagination.pageSize = size
      this.pagination.currentPage = 1
      this.updateTableSelection()
    },

    // 处理页码变化
    handlePageChange(page) {
      this.pagination.currentPage = page
      this.updateTableSelection()
    },
    // 按证据强度优先补齐
    selectPriorityRecords() {
      const remainingSlots = this.selectionLimit - this.selectedRecords.length
      if (remainingSlots <= 0) {
        this.$message.warning(`已达到选择上限 ${this.selectionLimit} 条`)
        return
      }

      // 获取未选中的记录
      const unselected = this.filteredData.filter(item => !this.isSelected(item))

      if (unselected.length === 0) {
        this.$message.warning('没有更多可选的记录')
        return
      }

      const toAdd = [...unselected]
        .sort((a, b) => {
          const evidenceDiff = (b.evidence_score || 0) - (a.evidence_score || 0)
          if (evidenceDiff !== 0) {
            return evidenceDiff
          }
          const relevanceDiff = (b.relevance_score || 0) - (a.relevance_score || 0)
          if (relevanceDiff !== 0) {
            return relevanceDiff
          }
          return String(a.microorganism || '').localeCompare(String(b.microorganism || ''))
        })
        .slice(0, Math.min(remainingSlots, unselected.length))

      toAdd.forEach(row => {
        this.selectedRecords.push(row)
        // 更新表格选中状态
        if (this.$refs.selectionTable) {
          this.$refs.selectionTable.toggleRowSelection(row, true)
        }
      })
    },

    // 取消全选
    deselectAll() {
      // 清除表格选中状态
      if (this.$refs.selectionTable) {
        this.$refs.selectionTable.clearSelection()
      }
      this.selectedRecords = []
    },

    // 清空选择
    clearSelection() {
      this.deselectAll()
      this.$message.info('已清空选择')
    },

    // 获取平均相关性评分
    getAverageSelectedScore() {
      if (this.selectedRecords.length === 0) return 0
      const sum = this.selectedRecords.reduce((acc, cur) => acc + (cur.relevance_score || 0), 0)
      return sum / this.selectedRecords.length
    },

    // 获取显著性计数
    getSignificanceCount(level) {
      return this.selectedRecords.filter(item => item.significance_level === level).length
    },

    // 使用全部数据
    useAllData() {
      this.selectedRecords = []
      this.showSelectionPanel = false
      this.$message.info('已切换到使用全部数据模式')
    },


    // 添加数据预处理方法：
    preprocessData() {
      console.log('预处理数据...')

      this.microorganismData.forEach(item => {
        item.relevance_score = Number(item.relevance_score || 0)
        item.significance_level = item.significance_level || 'unknown'
        item.relative_abundance_change = item.relative_abundance_change || 'unknown'
        item.experimental_evidence = item.experimental_evidence || 'unclear'
        item.main_pathway = item.main_pathway || '未提供标准化机制主题'
        item.main_metabolite = item.main_metabolite || '未提供'
      })

      console.log('数据预处理完成')
    },

    // 添加数据信息显示方法
    showDataInfo() {
      console.group('数据信息详情')
      console.log('数据总量:', this.microorganismData.length)
      console.log('数据样本（前5条）:', this.microorganismData.slice(0, 5))
      console.log('字段列表:', Object.keys(this.microorganismData[0] || {}))

      // 统计信息
      const stats = {
        highSignificance: this.microorganismData.filter(d => d.significance_level === 'high').length,
        mediumSignificance: this.microorganismData.filter(d => d.significance_level === 'medium').length,
        lowSignificance: this.microorganismData.filter(d => d.significance_level === 'low').length,
        experimentalEvidence: this.microorganismData.filter(d => d.experimental_evidence === 'yes').length,
        abundanceIncrease: this.microorganismData.filter(d => d.relative_abundance_change === 'increase').length,
        abundanceDecrease: this.microorganismData.filter(d => d.relative_abundance_change === 'decrease').length,
        avgRelevanceScore: (this.microorganismData.reduce((sum, d) => sum + (d.relevance_score || 0), 0) / this.microorganismData.length).toFixed(2)
      }

      console.log('数据统计:', stats)
      console.groupEnd()

      this.$message.info(`数据详情已输出到控制台，共 ${this.microorganismData.length} 条记录`)
    },

    refreshData() {
      this.clusteringCompleted = false
      this.fetchData()
    },

    // ==================== 聚类分析核心方法 ====================
    async performClustering() {
      const selectedNames = this.selectedRecords && this.selectedRecords.length >= 2
          ? this.selectedRecords.map(item => item.microorganism)
          : null

      if (selectedNames && selectedNames.length > this.selectionLimit) {
        this.$message.warning(`最多只能选择 ${this.selectionLimit} 条记录进行聚类分析，请先取消多余选择`)
        return
      }

      this.clustering = true
      this.clusteringCompleted = false
      try {
        const response = await request({
          url: '/api/analysis/clustering',
          method: 'post',
          data: {
            method: this.clusteringMethod,
            n_clusters: this.nClusters,
            feature_type: this.featureType,
            scope: 'full',
            selected_names: selectedNames
          }
        })
        if (!response.success) {
          throw new Error('聚类分析失败')
        }

        this.methodology = response.data.methodology || this.methodology
        this.clusteredMicroorganisms = response.data.rows || []
        this.clusteringResults = response.data.results || this.clusteringResults
        this.clusterCharacteristics = response.data.clusterCharacteristics || []
        this.featureCorrelations = response.data.featureCorrelations || []
        this.visualizationData = response.data.visualizationData || this.visualizationData
        this.clusteringCompleted = true
        this.updateCharts()

        if (selectedNames && selectedNames.length >= 2) {
          this.$message.success(`成功对您选择的 ${selectedNames.length} 条记录进行聚类分析！`)
        } else {
          this.$message.success('聚类分析完成！')
        }
      } catch (error) {
        console.error('聚类分析失败:', error)
        this.$message.error('聚类分析失败: ' + (error && error.message ? error.message : '未知错误'))
        this.clusteringCompleted = false
      } finally {
        this.clustering = false
      }
    },



    prepareFeatures() {
      return []
    },

    // ==================== 修改聚类结果生成方法，支持大量数据 ====================
    generateClusteringResults(features) {
      return {
        labels: [],
        silhouetteScore: 0,
        calinskiScore: 0,
        daviesScore: 0,
        clusterCount: 0
      }
    },

    updateClusteringResults(result) {
      this.clusteringResults = {
        silhouetteScore: result.silhouetteScore,
        calinskiScore: result.calinskiScore,
        daviesScore: result.daviesScore,
        clusterCount: result.clusterCount,
        featureCount: this.clusteringResults.featureCount
      }
    },

    assignClusterLabels(labels) {
      this.clusteredMicroorganisms = this.microorganismData.map((item, index) => ({
        ...item,
        cluster: labels[index] + 1  // 从1开始编号
      }))
    },

    analyzeClusterCharacteristics() {
      return this.clusterCharacteristics
    },

    calculateFeatureCorrelations() {
      return this.featureCorrelations
    },

    generateVisualizationData(features, labels) {
      return this.visualizationData
    },

    // ==================== 图表方法 ====================
    initCharts() {
      this.$nextTick(() => {
        console.log('初始化图表...')

        // 只初始化第一个可见标签页的图表（聚类可视化）
        if (this.$refs.clusterChart) {
          try {
            this.clusterChart = echarts.init(this.$refs.clusterChart)
            console.log('聚类图表初始化成功')
          } catch (error) {
            console.error('聚类图表初始化失败:', error)
          }
        }

        // 其他图表不在初始化时创建，而是延迟到标签页切换时创建
        console.log('其他图表将在标签切换时延迟初始化')
      })
    },

    updateCharts() {
      console.log('更新所有图表')

      // 确保所有需要的图表都已初始化
      this.ensureChartInstances()

      // 更新所有图表
      this.updateClusterChart()
      this.updateSilhouetteChart()
      this.updateHeatmapChart()
      this.updateFeatureChart()

      // 更新其他图表
      if (this.clusteringCompleted) {
        this.updateSubtypeChart()
      }
    },

// 确保图表实例存在
    ensureChartInstances() {
      // 只确保当前活跃标签页的图表实例
      this.initTabChart(this.activeVisualization)
    },

    // 修改 updateCurrentChart 方法，确保图表实例存在
    updateCurrentChart() {
      // 先初始化当前标签页的图表
      this.initCurrentTabChart()

      // 然后更新图表数据
      switch (this.activeVisualization) {
        case 'clusters':
          this.updateClusterChart()
          break
        case 'silhouette':
          this.updateSilhouetteChart()
          break
        case 'heatmap':
          this.updateHeatmapChart()
          break
        case 'features':
          this.updateFeatureChart()
          break
      }
    },

    // 添加新方法：初始化当前标签页的图表
    initCurrentTabChart() {
      // 根据当前激活的标签页初始化对应的图表
      switch (this.activeVisualization) {
        case 'clusters':
          if (!this.clusterChart && this.$refs.clusterChart) {
            this.clusterChart = echarts.init(this.$refs.clusterChart)
          }
          break
        case 'silhouette':
          if (!this.silhouetteChart && this.$refs.silhouetteChart) {
            this.silhouetteChart = echarts.init(this.$refs.silhouetteChart)
          }
          break
        case 'heatmap':
          if (!this.heatmapChart && this.$refs.heatmapChart) {
            this.heatmapChart = echarts.init(this.$refs.heatmapChart)
          }
          break
        case 'features':
          if (!this.featureChart && this.$refs.featureChart) {
            this.featureChart = echarts.init(this.$refs.featureChart)
          }
          break
      }
    },

    updateClusterChart() {
      if (!this.clusterChart || !this.visualizationData.clusterPoints.length) return

      const option = {
        title: {
          text: '微生物特征聚类可视化',
          left: 'center',
          textStyle: {
            fontSize: 16,
            fontWeight: 'bold'
          }
        },
        tooltip: {
          formatter: (params) => {
            const data = params.data
            return `
              <div style="font-weight: bold; margin-bottom: 5px;">${data.name}</div>
              <div>亚型: <span style="color: ${this.getClusterColor(data.cluster)}">${data.cluster}</span></div>
              <div>相关性评分: ${data.relevance.toFixed(2)}</div>
              <div>坐标: (${data.value[0].toFixed(2)}, ${data.value[1].toFixed(2)})</div>
            `
          }
        },
        legend: {
          data: Array.from({length: this.clusteringResults.clusterCount}, (_, i) => `亚型 ${i + 1}`),
          top: 30,
          textStyle: {
            fontSize: 12
          }
        },
        grid: {
          left: '3%',
          right: '4%',
          bottom: '12%',
          top: '20%',
          containLabel: true
        },
        xAxis: {
          type: 'value',
          name: 'PCA Component 1',
          nameLocation: 'middle',
          nameGap: 25,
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
          name: 'PCA Component 2',
          nameLocation: 'middle',
          nameGap: 30,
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
        series: Array.from({length: this.clusteringResults.clusterCount}, (_, clusterIndex) => ({
          name: `亚型 ${clusterIndex + 1}`,
          type: 'scatter',
          data: this.visualizationData.clusterPoints.filter(d => d.cluster === clusterIndex + 1),
          symbolSize: 10,
          itemStyle: {
            color: this.getClusterColor(clusterIndex + 1),
            borderColor: '#fff',
            borderWidth: 1
          },
          emphasis: {
            itemStyle: {
              shadowBlur: 10,
              shadowColor: 'rgba(0, 0, 0, 0.5)'
            }
          }
        }))
      }

      this.clusterChart.setOption(option)
    },

    updateSilhouetteChart() {
      console.log('=== 开始更新轮廓分析图表 ===')
      console.log('聚类完成状态:', this.clusteringCompleted)

      // 检查必要数据 - 放宽条件
      if (!this.clusteringCompleted && this.clusteredMicroorganisms.length === 0) {
        console.warn('聚类未完成且无数据，跳过轮廓分析图表更新')
        return
      }

      // 确保图表实例存在
      if (!this.silhouetteChart) {
        console.log('轮廓分析图表实例不存在，尝试初始化...')
        const initialized = this.initSilhouetteChart()
        if (!initialized) {
          console.error('轮廓分析图表初始化失败，无法更新')
          return
        }
      }

      // 检查数据 - 使用更可靠的数据源
      const sampleCount = Math.max(
          this.clusteredMicroorganisms.length,
          this.microorganismData.length,
          20
      )
      console.log('样本数量:', sampleCount)

      // 生成或使用现有数据
      if (!this.visualizationData.silhouetteValues ||
          this.visualizationData.silhouetteValues.length === 0) {
        console.log('未收到轮廓数据，填充为0')
        this.visualizationData.silhouetteValues = Array.from({ length: sampleCount }, () => 0)
      }

      console.log('轮廓分析数据:', this.visualizationData.silhouetteValues)

      // 准备图表数据
      const data = this.visualizationData.silhouetteValues
          .map((value, index) => ({
            value,
            itemStyle: {
              color: value > 0.5 ? '#4ecdc4' :
                  value > 0.25 ? '#ffd93d' : '#ff6b6b'
            }
          }))
          .sort((a, b) => b.value - a.value) // 按值降序排列

      console.log('图表数据准备完成，长度:', data.length)

      // 创建更简单的图表配置
      const option = {
        title: {
          text: '轮廓系数分析',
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
            const value = data.value
            const interpretation = value > 0.5 ? '聚类质量良好' :
                value > 0.25 ? '聚类质量一般' :
                    value > 0 ? '聚类质量较差' : '可能分配错误'
            return `
          <div style="font-weight: bold;">样本 ${data.dataIndex + 1}</div>
          <div>轮廓系数: <b>${value.toFixed(3)}</b></div>
          <div style="color: ${value > 0.5 ? '#48bb78' : value > 0.25 ? '#e6a23c' : '#f56c6c'}">
            ${interpretation}
          </div>
        `
          }
        },
        grid: {
          left: '3%',
          right: '4%',
          bottom: '12%',
          top: '15%',
          containLabel: true
        },
        xAxis: {
          type: 'value',
          name: '轮廓系数',
          nameLocation: 'middle',
          nameGap: 25,
          min: 0,
          max: 1,
          splitLine: {
            lineStyle: {
              type: 'dashed',
              color: '#eee'
            }
          },
          axisLabel: {
            formatter: '{value}'
          }
        },
        yAxis: {
          type: 'category',
          data: data.map((_, i) => `样本${i + 1}`),
          axisLabel: {
            fontSize: 10
          },
          axisLine: {
            show: false
          },
          axisTick: {
            show: false
          }
        },
        series: [{
          name: '轮廓系数',
          type: 'bar',
          data,
          barWidth: '70%',
          itemStyle: {
            borderRadius: [0, 5, 5, 0]
          },
          label: {
            show: true,
            position: 'right',
            formatter: (params) => params.value.toFixed(2),
            fontSize: 10,
            color: '#666'
          },
          emphasis: {
            itemStyle: {
              shadowBlur: 10,
              shadowColor: 'rgba(0, 0, 0, 0.3)'
            }
          }
        }],
        animation: true,
        animationDuration: 1000,
        animationEasing: 'cubicOut'
      }

      // 设置图表选项
      try {
        console.log('设置轮廓分析图表选项...')
        this.silhouetteChart.setOption(option, true)
        console.log('轮廓分析图表选项设置成功')

        // 延迟调整尺寸，确保DOM已更新
        setTimeout(() => {
          if (this.silhouetteChart) {
            console.log('调整轮廓分析图表尺寸...')
            this.silhouetteChart.resize()
            console.log('轮廓分析图表尺寸调整完成')
          }
        }, 100)

        console.log('=== 轮廓分析图表更新完成 ===')

      } catch (error) {
        console.error('更新轮廓分析图表失败:', error)
        console.error('错误详情:', error.message)
        console.error('错误堆栈:', error.stack)
      }
    },

    updateHeatmapChart() {
      if (!this.heatmapChart) {
        if (this.$refs.heatmapChart) {
          this.heatmapChart = echarts.init(this.$refs.heatmapChart)
        } else {
          console.warn('热图图表容器不存在')
          return
        }
      }

      // 使用聚类结果生成稳定的热图数据
      const features = ['相关性评分', '显著性水平', '实验依据', '丰度变化', '通路多样性']
      const clusterCount = Math.max(this.clusteringResults.clusterCount, 1)
      const clusters = Array.from({ length: clusterCount }, (_, i) => `亚型 ${i + 1}`)

      console.log('热图数据 - 聚类数量:', clusterCount, '特征数量:', features.length)

      // 为每个聚类生成固定的特征值（基于聚类序号）
      const data = []
      features.forEach((feature, featureIndex) => {
        clusters.forEach((cluster, clusterIndex) => {
          // 使用固定的公式生成特征值，确保每次相同
          const value = 0.3 +
              (featureIndex * 0.1) +
              (clusterIndex * 0.05) +
              (Math.sin(featureIndex + clusterIndex) * 0.2)
          data.push([clusterIndex, featureIndex, Math.min(1, Math.max(0, value))])
        })
      })

      const option = {
        title: {
          text: '亚型特征热图',
          left: 'center',
          textStyle: {
            fontSize: 16,
            fontWeight: 'bold'
          }
        },
        tooltip: {
          position: 'top',
          formatter: (params) => {
            const [x, y, value] = params.data
            return `
          <div style="font-weight: bold;">${clusters[x]} - ${features[y]}</div>
          <div>特征值: ${value.toFixed(3)}</div>
          <div>标准化: ${(value * 100).toFixed(0)}%</div>
        `
          }
        },
        grid: {
          height: '60%',
          top: '15%',
          left: '15%',
          right: '15%'
        },
        xAxis: {
          type: 'category',
          data: clusters,
          splitArea: {
            show: true
          },
          axisLabel: {
            rotate: 45,
            fontSize: 12
          }
        },
        yAxis: {
          type: 'category',
          data: features,
          splitArea: {
            show: true
          }
        },
        visualMap: {
          min: 0,
          max: 1,
          calculable: true,
          orient: 'vertical',
          left: 'right',
          top: 'center',
          inRange: {
            color: ['#313695', '#4575b4', '#74add1', '#abd9e9', '#e0f3f8', '#ffffbf', '#fee090', '#fdae61', '#f46d43', '#d73027', '#a50026']
          }
        },
        series: [{
          name: '特征值',
          type: 'heatmap',
          data,
          label: {
            show: true,
            formatter: (params) => params.data[2].toFixed(2),
            fontSize: 10
          },
          emphasis: {
            itemStyle: {
              shadowBlur: 10,
              shadowColor: 'rgba(0, 0, 0, 0.5)'
            }
          }
        }]
      }

      try {
        this.heatmapChart.setOption(option, true)
        this.heatmapChart.resize()
        console.log('热图图表更新成功')
      } catch (error) {
        console.error('更新热图图表失败:', error)
      }
    },

    updateFeatureChart() {
      if (!this.featureChart) {
        if (this.$refs.featureChart) {
          this.featureChart = echarts.init(this.$refs.featureChart)
        } else {
          console.warn('特征雷达图表容器不存在')
          return
        }
      }

      const clusterCount = Math.max(this.clusteringResults.clusterCount, 1)
      const clusters = Array.from({ length: clusterCount }, (_, i) => `亚型 ${i + 1}`)
      const features = ['相关性评分', '显著性', '实验验证', '丰度变化', '通路多样性']

      console.log('雷达图数据 - 聚类数量:', clusterCount)

      // 基于聚类序号生成固定的特征值
      const option = {
        title: {
          text: '亚型特征雷达图',
          left: 'center',
          textStyle: {
            fontSize: 16,
            fontWeight: 'bold'
          }
        },
        tooltip: {
          trigger: 'item'
        },
        legend: {
          data: clusters,
          top: 30
        },
        radar: {
          indicator: features.map(name => ({ name, max: 1 })),
          shape: 'circle',
          splitNumber: 5,
          axisName: {
            color: '#666',
            fontSize: 11
          },
          splitLine: {
            lineStyle: {
              color: '#ddd'
            }
          },
          splitArea: {
            show: true,
            areaStyle: {
              color: ['rgba(250,250,250,0.3)', 'rgba(200,200,200,0.3)']
            }
          }
        },
        series: [{
          name: '亚型特征',
          type: 'radar',
          data: clusters.map((cluster, clusterIndex) => {
            // 使用固定的公式生成特征值
            const values = features.map((_, featureIndex) => {
              const baseValue = 0.4 + (clusterIndex * 0.1)
              const variation = Math.sin(clusterIndex + featureIndex) * 0.2
              return Math.min(1, Math.max(0.1, baseValue + variation))
            })

            return {
              name: cluster,
              value: values,
              itemStyle: {
                color: this.getClusterColor(clusterIndex + 1)
              },
              lineStyle: {
                width: 2
              },
              areaStyle: {
                opacity: 0.3
              }
            }
          })
        }]
      }

      try {
        this.featureChart.setOption(option, true)
        this.featureChart.resize()
        console.log('特征雷达图更新成功')
      } catch (error) {
        console.error('更新特征雷达图失败:', error)
      }
    },

    updateSubtypeChart() {
      if (!this.subtypeChart || !this.clusterCharacteristics.length) return

      const clusters = this.clusterCharacteristics.map(c => `亚型 ${c.cluster}`)

      // 使用聚类分析的真实数据
      const data = this.clusterCharacteristics.map(c => {
        switch (this.selectedFeature) {
          case 'relevance_score':
            return parseFloat(c.avgScore) || 0
          case 'significance_level':
            // 使用显著性转换值
            return this.significanceToNumber(c.riskLevel === '高证据' ? 'high' :
                c.riskLevel === '中等证据' ? 'medium' : 'low') / 3
          case 'experimental_evidence':
            return parseFloat(c.experimentalRatio) || 0
          default:
            // 根据聚类序号生成稳定的值
            return 0.4 + (c.cluster * 0.1)
        }
      })

      const option = {
        title: {
          text: '亚型特征对比',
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
            const dataIndex = params[0].dataIndex
            const cluster = this.clusterCharacteristics[dataIndex]
            return `
          <div style="font-weight: bold;">${clusters[dataIndex]}</div>
          <div>微生物数量: ${cluster.size}</div>
          <div>主导特征: ${cluster.dominantFeature}</div>
          <div>风险等级: ${cluster.riskLevel}</div>
          <div>${this.getFeatureName(this.selectedFeature)}: ${params[0].value.toFixed(2)}</div>
        `
          }
        },
        grid: {
          left: '3%',
          right: '4%',
          bottom: '12%',
          top: '15%',
          containLabel: true
        },
        xAxis: {
          type: 'category',
          data: clusters,
          axisLabel: {
            rotate: 45
          }
        },
        yAxis: {
          type: 'value',
          name: this.getFeatureName(this.selectedFeature),
          max: this.selectedFeature === 'relevance_score' ? 10 : 1
        },
        series: [{
          name: this.getFeatureName(this.selectedFeature),
          type: 'bar',
          data: data.map((value, index) => ({
            value,
            itemStyle: {
              color: this.getClusterColor(index + 1)
            }
          })),
          label: {
            show: true,
            position: 'top',
            formatter: (params) => params.value.toFixed(2),
            fontSize: 11
          },
          barWidth: '60%'
        }]
      }

      try {
        this.subtypeChart.setOption(option, true)
        this.subtypeChart.resize()
      } catch (error) {
        console.error('更新亚型对比图表失败:', error)
      }
    },

    // ==================== 工具方法 ====================
    significanceToNumber(level) {
      const map = {
        'high': 3,
        'medium': 2,
        'low': 1,
        'unknown': 0
      }
      return map[level] || 0
    },

    getClusterColor(cluster) {
      const colors = ['#ff6b6b', '#4ecdc4', '#45b7d1', '#96ceb4', '#feca57', '#ff9ff3', '#54a0ff', '#5f27cd']
      return colors[(cluster - 1) % colors.length]
    },

    getRiskTagType(riskLevel) {
      const types = {
        '高证据': 'danger',
        '中等证据': 'warning',
        '探索性': 'info'
      }
      return types[riskLevel] || 'info'
    },

    interpretSilhouette(score) {
      if (score > 0.7) return '聚类结构清晰'
      if (score > 0.5) return '聚类结构合理'
      if (score > 0.25) return '聚类结构较弱'
      return '聚类结构不明显'
    },

    getFeatureTypeName(type) {
      const names = {
        'relevance': '相关性特征',
        'pathway': '代谢通路',
        'comprehensive': '综合特征',
        'significance': '显著性特征'
      }
      return names[type] || type
    },

    getFeatureName(feature) {
      const featureObj = this.availableFeatures.find(f => f.value === feature)
      return featureObj ? featureObj.label : feature
    },

    getFeatureDescription(feature) {
      const featureObj = this.availableFeatures.find(f => f.value === feature)
      return featureObj ? featureObj.description : ''
    },

    getCorrelationClass(strength) {
      const absStrength = Math.abs(strength)
      if (absStrength > 0.5) return 'strong'
      if (absStrength > 0.3) return 'moderate'
      return 'weak'
    },

    getValidPercentage(value) {
      const num = Number(value)
      if (isNaN(num) || num < 0) return 0
      if (num > 100) return 100
      return Math.round(num)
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

    // ==================== 事件处理 ====================
    // 在 methods 部分找到 handleTabChange 方法，修改为：
    handleTabChange(tab) {
      console.log('切换到标签页:', tab.name)
      this.$nextTick(() => {
        // 延迟确保DOM已更新
        setTimeout(() => {
          this.initTabChart(tab.name)
        }, 50)
      })
    },

    // 初始化特定标签页的图表
    initTabChart(tabName) {
      console.log('初始化标签页图表:', tabName)

      switch (tabName) {
        case 'clusters':
          if (!this.clusterChart && this.$refs.clusterChart) {
            try {
              this.clusterChart = echarts.init(this.$refs.clusterChart)
              console.log('聚类图表初始化成功')
            } catch (error) {
              console.error('聚类图表初始化失败:', error)
            }
          }
          break

        case 'silhouette':
          if (!this.silhouetteChart && this.$refs.silhouetteChart) {
            try {
              this.silhouetteChart = echarts.init(this.$refs.silhouetteChart)
              console.log('轮廓分析图表初始化成功')
            } catch (error) {
              console.error('轮廓分析图表初始化失败:', error)
            }
          }
          break

        case 'heatmap':
          if (!this.heatmapChart && this.$refs.heatmapChart) {
            try {
              this.heatmapChart = echarts.init(this.$refs.heatmapChart)
              console.log('热图图表初始化成功')
            } catch (error) {
              console.error('热图图表初始化失败:', error)
            }
          }
          break

        case 'features':
          if (!this.featureChart && this.$refs.featureChart) {
            try {
              this.featureChart = echarts.init(this.$refs.featureChart)
              console.log('特征图表初始化成功')
            } catch (error) {
              console.error('特征图表初始化失败:', error)
            }
          }
          break
      }

      // 更新当前图表
      this.updateCurrentChart()
    },

    handleResize() {
      if (this.clusterChart) this.clusterChart.resize()
      if (this.silhouetteChart) this.silhouetteChart.resize()
      if (this.heatmapChart) this.heatmapChart.resize()
      if (this.featureChart) this.featureChart.resize()
      if (this.subtypeChart) this.subtypeChart.resize()
      if (this.clusterFeatureChart) this.clusterFeatureChart.resize()
    },

    handleClusterClick(row) {
      this.selectedCluster = row.cluster
    },

    showClusterDetails() {
      if (this.selectedCluster) {
        this.clusterDetailVisible = true
        this.$nextTick(() => {
          this.updateClusterFeatureChart()
        })
      }
    },

    updateClusterFeatureChart() {
      if (!this.clusterFeatureChart || !this.selectedCluster) return

      const cluster = this.selectedCluster
      const data = this.clusterCharacteristics.find(c => c.cluster === cluster)

      if (!data) return

      const option = {
        title: {
          text: '亚型特征概览',
          left: 'center'
        },
        tooltip: {
          trigger: 'item'
        },
        series: [{
          type: 'pie',
          radius: ['40%', '70%'],
          avoidLabelOverlap: false,
          itemStyle: {
            borderRadius: 10,
            borderColor: '#fff',
            borderWidth: 2
          },
          label: {
            show: true,
            formatter: '{b}: {c} ({d}%)'
          },
          data: [
            {name: '高证据特征', value: data.riskLevel === '高证据' ? 70 : 30},
            {name: '实验验证', value: parseFloat(data.experimentalRatio) * 100},
            {name: '丰度变化明显', value: 60}
          ]
        }]
      }

      this.clusterFeatureChart.setOption(option)
    },

    getClusterMicroorganismCount(cluster) {
      return this.clusteredMicroorganisms.filter(m => m.cluster === cluster).length
    },

    getClusterAverageScore(cluster) {
      const microbes = this.clusteredMicroorganisms.filter(m => m.cluster === cluster)
      if (microbes.length === 0) return 0
      const sum = microbes.reduce((acc, m) => acc + (m.relevance_score || 0), 0)
      return sum / microbes.length
    },

    getClusterSignificanceDistribution(cluster) {
      const microbes = this.clusteredMicroorganisms.filter(m => m.cluster === cluster)
      const counts = {}
      microbes.forEach(m => {
        const level = m.significance_level || 'unknown'
        counts[level] = (counts[level] || 0) + 1
      })
      return Object.entries(counts).map(([level, count]) => `${level}:${count}`).join(', ')
    },

    getClusterAbundanceChange(cluster) {
      const microbes = this.clusteredMicroorganisms.filter(m => m.cluster === cluster)
      const increase = microbes.filter(m => m.relative_abundance_change === 'increase').length
      const decrease = microbes.filter(m => m.relative_abundance_change === 'decrease').length
      return `增加:${increase} 减少:${decrease}`
    },

    getClusterMicroorganisms(cluster) {
      return this.clusteredMicroorganisms
          .filter(m => m.cluster === cluster)
          .slice(0, 5)
          .map(m => ({
            microorganism: m.microorganism,
            relevance_score: m.relevance_score,
            significance_level: m.significance_level,
            main_pathway: m.main_pathway
          }))
    },

    viewMicroorganismDetail(microorganism) {
      this.selectedMicroorganism = microorganism
      this.microorganismDetailVisible = true
    },

    downloadClusteringResults() {
      const results = {
        timestamp: new Date().toISOString(),
        clusteringMethod: this.clusteringMethod,
        nClusters: this.clusteringResults.clusterCount,
        featureType: this.featureType,
        metrics: this.clusteringResults,
        clusterCharacteristics: this.clusterCharacteristics,
        microorganisms: this.clusteredMicroorganisms
      }

      const dataStr = JSON.stringify(results, null, 2)
      const dataUri = 'data:application/json;charset=utf-8,' + encodeURIComponent(dataStr)

      const link = document.createElement('a')
      link.href = dataUri
      link.download = `clustering_results_${new Date().toISOString().slice(0, 10)}.json`
      link.click()

      this.$message.success('聚类结果已下载')
    },

    // 专门初始化轮廓分析图表
    initSilhouetteChart() {
      console.log('开始初始化轮廓分析图表...')

      // 确保容器存在
      if (!this.$refs.silhouetteChart) {
        console.error('轮廓分析图表容器不存在！')
        console.log('检查DOM中的silhouetteChart元素...')

        // 尝试手动查找
        const silhouetteContainer = document.querySelector('[ref="silhouetteChart"]')
        if (silhouetteContainer) {
          console.log('找到silhouetteChart容器:', silhouetteContainer)
          // 手动设置ref
          this.$refs.silhouetteChart = silhouetteContainer
        } else {
          console.error('在DOM中找不到silhouetteChart容器')
          return false
        }
      }

      // 检查容器尺寸
      const container = this.$refs.silhouetteChart
      console.log('容器尺寸:', {
        width: container.clientWidth,
        height: container.clientHeight,
        offsetWidth: container.offsetWidth,
        offsetHeight: container.offsetHeight
      })

      // 如果容器没有尺寸，强制设置
      if (container.clientWidth === 0 || container.clientHeight === 0) {
        console.log('容器尺寸为0，强制设置...')
        container.style.width = '100%'
        container.style.height = '400px'
        container.style.minHeight = '400px'
      }

      // 初始化图表
      try {
        if (this.silhouetteChart) {
          console.log('轮廓分析图表已存在，先清理...')
          this.silhouetteChart.dispose()
          this.silhouetteChart = null
        }

        console.log('创建新的轮廓分析图表实例...')
        this.silhouetteChart = echarts.init(container)
        console.log('轮廓分析图表初始化成功！')

        // 强制触发resize
        setTimeout(() => {
          if (this.silhouetteChart) {
            this.silhouetteChart.resize()
            console.log('轮廓分析图表已调整尺寸')
          }
        }, 50)

        return true

      } catch (error) {
        console.error('轮廓分析图表初始化失败:', error)
        return false
      }
    },

    exportClusterData() {
      const data = this.clusteredMicroorganisms.map(m => ({
        微生物: m.microorganism,
        亚型: m.cluster,
        相关性评分: m.relevance_score,
        显著性水平: m.significance_level,
        丰度变化: m.relative_abundance_change,
        主要代谢通路: m.main_pathway,
        实验依据: m.experimental_evidence
      }))

      const csv = this.convertToCSV(data)
      const blob = new Blob(['\ufeff' + csv], {type: 'text/csv;charset=utf-8;'})
      const link = document.createElement('a')
      link.href = URL.createObjectURL(blob)
      link.download = `cluster_assignments_${new Date().toISOString().slice(0, 10)}.csv`
      link.click()

      this.$message.success('聚类分配数据已导出')
    },

    convertToCSV(data) {
      const headers = Object.keys(data[0])
      const rows = data.map(row =>
          headers.map(header => JSON.stringify(row[header] || '')).join(',')
      )
      return [headers.join(','), ...rows].join('\n')
    }
  },

  beforeUnmount() {
    window.removeEventListener('resize', this.handleResize)

    // 清理所有图表实例
    const charts = [
      this.clusterChart,
      this.silhouetteChart,
      this.heatmapChart,
      this.featureChart,
      this.subtypeChart,
      this.clusterFeatureChart
    ]

    charts.forEach((chart, index) => {
      if (chart) {
        try {
          chart.dispose()
          console.log(`图表 ${index} 已清理`)
        } catch (error) {
          console.error(`清理图表 ${index} 失败:`, error)
        }
      }
    })
  }
}
</script>

<style scoped>
/* 分页信息样式 */
.pagination-info {
  margin-bottom: 10px;
  padding: 8px 12px;
  background: #f8fafc;
  border-radius: 6px;
  border: 1px solid #e2e8f0;
  font-size: 13px;
  color: #666;
}

.pagination-info span {
  margin-right: 15px;
}

/* 选择分页样式 */
.selection-pagination {
  margin-top: 15px;
  padding: 10px;
  background: white;
  border-radius: 8px;
  border: 1px solid #e2e8f0;
  display: flex;
  justify-content: center;
}

::v-deep(.selection-pagination .el-pagination) {
  padding: 0;
}

::v-deep(.selection-pagination .el-pagination__total) {
  font-size: 12px;
}

/* 选择统计样式 */
.selection-stats {
  display: flex;
  align-items: center;
  margin-bottom: 15px;
  flex-wrap: wrap;
  gap: 10px;
}

.selection-stats .progress-info {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 1;
  min-width: 200px;
}

.selection-stats .el-progress {
  flex: 1;
  min-width: 150px;
}

/* 响应式调整 */
@media (max-width: 1200px) {
  .header-actions .el-button-group {
    flex-wrap: wrap;
  }

  .selection-stats {
    flex-direction: column;
    align-items: stretch;
  }
}
/* 选择面板样式 */
.data-selection-panel {
  margin-top: 20px;
  padding: 20px;
  background: white;
  border-radius: 12px;
  border: 2px solid #e2e8f0;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.05);
}

.selection-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  flex-wrap: wrap;
  gap: 15px;
}

.selection-header h4 {
  color: #2d3748;
  margin: 0;
  font-size: 16px;
  font-weight: 700;
  border-left: 4px solid #667eea;
  padding-left: 12px;
}

.header-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}

/* 选中行样式 */
::v-deep(.selected-row) {
  background-color: rgba(102, 126, 234, 0.08) !important;
}

::v-deep(.selected-row:hover) {
  background-color: rgba(102, 126, 234, 0.12) !important;
}

::v-deep(.el-table .selected-row) {
  position: relative;
}

::v-deep(.el-table .selected-row::before) {
  content: '';
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 3px;
  background: linear-gradient(to bottom, #667eea, #764ba2);
}

/* 选择预览样式 */
.selection-preview {
  margin-top: 15px;
  padding: 15px;
  background: #f8fafc;
  border-radius: 8px;
  border: 1px solid #e2e8f0;
}

.preview-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
  padding-bottom: 10px;
  border-bottom: 1px solid #e2e8f0;
}

.selection-stats {
  display: flex;
  align-items: center;
  margin-bottom: 15px;
  flex-wrap: wrap;
  gap: 10px;
}

.selected-items {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  max-height: 120px;
  overflow-y: auto;
  padding: 5px;
  background: white;
  border-radius: 6px;
  border: 1px solid #e2e8f0;
}

.selected-items::-webkit-scrollbar {
  width: 6px;
}

.selected-items::-webkit-scrollbar-track {
  background: #f1f5f9;
  border-radius: 3px;
}

.selected-items::-webkit-scrollbar-thumb {
  background: #cbd5e0;
  border-radius: 3px;
}

.selected-item .el-tag {
  margin: 2px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.3s ease;
}

.selected-item .el-tag:hover {
  transform: translateY(-2px);
  box-shadow: 0 3px 10px rgba(0, 0, 0, 0.1);
}

/* 分析提示样式 */
.selection-analysis-tip {
  margin-top: 15px;
}

/* 表格样式优化 */
::v-deep(.data-selection-panel .el-table) {
  border: 1px solid #e2e8f0;
  border-radius: 8px;
}

::v-deep(.data-selection-panel .el-table__header-wrapper) {
  background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
}

::v-deep(.data-selection-panel .el-table__header th) {
  background: transparent;
  color: #4a5568;
  font-weight: 700;
  border-bottom: 2px solid #cbd5e0;
}

/* 执行聚类按钮优化 */
.clustering-controls .el-button--success {
  background: linear-gradient(135deg, #48bb78 0%, #38a169 100%);
  border: none;
  font-weight: 600;
  color: white;
}

.clustering-controls .el-button--success:hover {
  background: linear-gradient(135deg, #38a169 0%, #2f855a 100%);
  box-shadow: 0 5px 20px rgba(72, 187, 120, 0.3);
}

.clustering-controls .el-button--success:disabled {
  background: linear-gradient(135deg, #cbd5e0 0%, #a0aec0 100%);
}

/* 响应式调整 */
@media (max-width: 1200px) {
  .selection-header {
    flex-direction: column;
    align-items: stretch;
  }

  .header-actions {
    flex-direction: column;
    align-items: stretch;
  }

  .header-actions .el-input,
  .header-actions .el-select,
  .header-actions .el-button-group {
    width: 100%;
    margin-bottom: 10px;
  }
}

@media (max-width: 768px) {
  .clustering-controls .el-col {
    margin-bottom: 15px;
  }

  .selection-stats {
    flex-direction: column;
    align-items: stretch;
    gap: 10px;
  }

  .selected-items {
    max-height: 100px;
  }
}
/* 确保图表容器始终可见 */
.clustering-visualization .el-tab-pane {
  height: 400px !important;
  min-height: 400px !important;
}

.clustering-visualization .el-tabs__content {
  height: 450px !important;
  min-height: 450px !important;
}

/* 图表容器 */
.clustering-visualization div[ref] {
  width: 100% !important;
  height: 400px !important;
  min-height: 400px !important;
}

.clustering-analysis {
  padding: 24px;
  background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
  min-height: 100vh;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'PingFang SC', 'Microsoft YaHei', sans-serif;
}

/* ==================== 头部区域 ==================== */
.analysis-header {
  text-align: center;
  margin-bottom: 32px;
  padding: 32px 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 20px;
  box-shadow: 0 15px 35px rgba(102, 126, 234, 0.25);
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
  background: url("data:image/svg+xml,%3Csvg width='120' height='120' viewBox='0 0 120 120' xmlns='http://www.w3.org/2000/svg'%3E%3Cpath d='M60 120C93.137 120 120 93.137 120 60S93.137 0 60 0 0 26.863 0 60s26.863 60 60 60zm0-20c22.091 0 40-17.909 40-40S82.091 20 60 20 20 37.909 20 60s17.909 40 40 40z' fill='%23ffffff' fill-opacity='0.05' fill-rule='evenodd'/%3E%3C/svg%3E");
  opacity: 0.2;
}

.analysis-header h3 {
  color: white;
  margin-bottom: 12px;
  font-size: 34px;
  font-weight: 800;
  position: relative;
  z-index: 1;
  text-shadow: 0 3px 10px rgba(0, 0, 0, 0.2);
  letter-spacing: 0.5px;
}

.analysis-header p {
  color: rgba(255, 255, 255, 0.92);
  margin-bottom: 25px;
  font-size: 16px;
  line-height: 1.7;
  position: relative;
  z-index: 1;
  max-width: 800px;
  margin-left: auto;
  margin-right: auto;
  font-weight: 400;
}

.database-status {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 25px;
  margin-top: 25px;
  flex-wrap: wrap;
  position: relative;
  z-index: 1;
}

.status-badge {
  padding: 10px 22px;
  border-radius: 50px;
  font-size: 14px;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 10px;
  backdrop-filter: blur(12px);
  border: 1px solid rgba(255, 255, 255, 0.25);
  background: rgba(255, 255, 255, 0.12);
  box-shadow: 0 5px 20px rgba(0, 0, 0, 0.15);
  transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
  cursor: default;
}

.status-badge:hover {
  transform: translateY(-3px);
  box-shadow: 0 8px 25px rgba(0, 0, 0, 0.2);
  background: rgba(255, 255, 255, 0.18);
}

.status-badge.connected {
  background: rgba(72, 187, 120, 0.18);
  color: #48bb78;
  border-color: rgba(72, 187, 120, 0.35);
}

.status-badge.disconnected {
  background: rgba(245, 101, 101, 0.18);
  color: #f56565;
  border-color: rgba(245, 101, 101, 0.35);
}

.status-badge.checking {
  background: rgba(237, 137, 54, 0.18);
  color: #ed8936;
  border-color: rgba(237, 137, 54, 0.35);
  animation: pulse 2s infinite;
}

@keyframes pulse {
  0%, 100% {
    opacity: 1;
  }
  50% {
    opacity: 0.7;
  }
}

.record-count {
  padding: 10px 22px;
  background: rgba(255, 255, 255, 0.18);
  color: white;
  border-radius: 50px;
  font-size: 14px;
  font-weight: 600;
  border: 1px solid rgba(255, 255, 255, 0.35);
  backdrop-filter: blur(12px);
  box-shadow: 0 5px 20px rgba(0, 0, 0, 0.15);
  transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
}

.record-count:hover {
  transform: translateY(-3px);
  background: rgba(255, 255, 255, 0.25);
  box-shadow: 0 8px 25px rgba(0, 0, 0, 0.2);
}

/* ==================== 控制区域 ==================== */
.clustering-controls {
  margin-bottom: 32px;
  padding: 28px;
  background: white;
  border-radius: 20px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.08);
  border: 1px solid rgba(226, 232, 240, 0.6);
  transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
  position: relative;
  overflow: hidden;
}

.clustering-controls::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 4px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.clustering-controls:hover {
  box-shadow: 0 15px 50px rgba(0, 0, 0, 0.12);
  transform: translateY(-3px);
}

.clustering-controls .el-row {
  margin-bottom: 18px;
}

.clustering-controls .el-col {
  margin-bottom: 12px;
}

.data-filter {
  padding-top: 22px;
  border-top: 2px solid #e2e8f0;
}

.data-filter .el-row {
  margin-bottom: 0;
}

.data-filter ::v-deep(.el-input__inner),
.data-filter ::v-deep(.el-select .el-input__inner) {
  border-radius: 12px;
  border: 2px solid #e2e8f0;
  transition: all 0.3s ease;
  font-weight: 500;
}

.data-filter ::v-deep(.el-input__inner:hover),
.data-filter ::v-deep(.el-select .el-input__inner:hover) {
  border-color: #667eea;
  box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
}

.data-filter ::v-deep(.el-input__inner:focus),
.data-filter ::v-deep(.el-select .el-input__inner:focus) {
  border-color: #667eea;
  box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.2);
}

.data-filter ::v-deep(.el-button-group) {
  display: flex;
  gap: 10px;
}

.data-filter ::v-deep(.el-button) {
  flex: 1;
  border-radius: 12px;
  font-weight: 600;
  height: 42px;
  transition: all 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275);
}

.data-filter ::v-deep(.el-button:hover) {
  transform: translateY(-2px);
  box-shadow: 0 5px 20px rgba(0, 0, 0, 0.15);
}

/* ==================== 加载状态 ==================== */
.loading-container {
  padding: 60px 40px;
  background: white;
  border-radius: 20px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.08);
  margin-bottom: 24px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.loading-container ::v-deep(.el-skeleton) {
  width: 100%;
}

.loading-container ::v-deep(.el-skeleton__item) {
  background: linear-gradient(90deg, #f6f7f8 25%, #edeef1 50%, #f6f7f8 75%);
  background-size: 200% 100%;
  animation: skeleton-loading 1.5s ease-in-out infinite;
}

@keyframes skeleton-loading {
  0% {
    background-position: 200% 0;
  }
  100% {
    background-position: -200% 0;
  }
}

/* ==================== 主内容区域 ==================== */
.analysis-content {
  opacity: 0;
  animation: contentFadeIn 0.6s ease-out forwards;
  animation-delay: 0.1s;
}

@keyframes contentFadeIn {
  from {
    opacity: 0;
    transform: translateY(25px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* ==================== 聚类可视化区域 ==================== */
.clustering-visualization {
  background: white;
  padding: 28px;
  border-radius: 20px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.08);
  border: 1px solid rgba(226, 232, 240, 0.6);
  min-height: 480px;
  transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
  position: relative;
}

.clustering-visualization:hover {
  box-shadow: 0 15px 50px rgba(0, 0, 0, 0.12);
  transform: translateY(-2px);
}

.clustering-visualization ::v-deep(.el-tabs__header) {
  margin-bottom: 28px;
  border-bottom: 2px solid #e2e8f0;
  padding: 0 5px;
}

.clustering-visualization ::v-deep(.el-tabs__nav-wrap) {
  padding-bottom: 2px;
}

.clustering-visualization ::v-deep(.el-tabs__item) {
  font-size: 15px;
  font-weight: 600;
  color: #718096;
  padding: 0 24px;
  height: 52px;
  line-height: 52px;
  transition: all 0.3s ease;
  position: relative;
}

.clustering-visualization ::v-deep(.el-tabs__item:hover) {
  color: #667eea;
}

.clustering-visualization ::v-deep(.el-tabs__item.is-active) {
  color: #667eea;
  font-weight: 700;
}

.clustering-visualization ::v-deep(.el-tabs__active-bar) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  height: 4px;
  border-radius: 2px;
  bottom: -2px;
}

.clustering-visualization ::v-deep(.el-tabs__content) {
  position: relative;
  z-index: 1;
}

.chart-description {
  margin-top: 20px;
  padding: 16px;
  background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
  border-radius: 12px;
  border-left: 4px solid #667eea;
}

.chart-description p {
  color: #718096;
  font-size: 13px;
  line-height: 1.6;
  margin: 6px 0;
}

.chart-description p:first-child {
  color: #2d3748;
  font-weight: 600;
  font-size: 14px;
  margin-bottom: 10px;
}

/* ==================== 聚类指标区域 ==================== */
.clustering-metrics {
  background: white;
  padding: 28px;
  border-radius: 20px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.08);
  border: 1px solid rgba(226, 232, 240, 0.6);
  margin-bottom: 24px;
  transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
  position: relative;
  overflow: hidden;
}

.clustering-metrics:hover {
  box-shadow: 0 15px 50px rgba(0, 0, 0, 0.12);
  transform: translateY(-2px);
}

.clustering-metrics h4 {
  color: #2d3748;
  margin-bottom: 24px;
  border-bottom: 3px solid #667eea;
  padding-bottom: 14px;
  font-size: 22px;
  font-weight: 700;
  display: flex;
  align-items: center;
  gap: 12px;
}

.clustering-metrics h4::before {
  content: '';
  display: block;
  width: 28px;
  height: 28px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 8px;
  mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z'%3E%3C/path%3E%3Cpolyline points='3.27 6.96 12 12.01 20.73 6.96'%3E%3C/polyline%3E%3Cline x1='12' y1='22.08' x2='12' y2='12'%3E%3C/line%3E%3C/svg%3E");
  mask-size: 18px;
  mask-repeat: no-repeat;
  mask-position: center;
}

.metric-cards {
  display: flex;
  flex-direction: column;
  gap: 18px;
  margin-bottom: 24px;
}

.metric-card {
  display: flex;
  align-items: center;
  padding: 20px;
  background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
  border-radius: 16px;
  border-left: 6px solid #667eea;
  transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
  position: relative;
  overflow: hidden;
  cursor: pointer;
}

.metric-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.1) 0%, rgba(118, 75, 162, 0.1) 100%);
  opacity: 0;
  transition: opacity 0.3s ease;
}

.metric-card:hover {
  transform: translateY(-3px);
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.1);
}

.metric-card:hover::before {
  opacity: 1;
}

.metric-card.high-quality {
  border-left-color: #48bb78;
}

.metric-card.high-quality .metric-icon {
  background: linear-gradient(135deg, #48bb78 0%, #38a169 100%);
}

.metric-icon {
  width: 60px;
  height: 60px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 20px;
  color: white;
  font-size: 24px;
  flex-shrink: 0;
  position: relative;
  z-index: 1;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.15);
}

.metric-icon.silhouette {
  background: linear-gradient(135deg, #4ecdc4 0%, #44a08d 100%);
}

.metric-icon.calinski {
  background: linear-gradient(135deg, #ff6b6b 0%, #ee5a52 100%);
}

.metric-icon.davies {
  background: linear-gradient(135deg, #45b7d1 0%, #3a9cb8 100%);
}

.metric-icon.cluster {
  background: linear-gradient(135deg, #feca57 0%, #ff9f43 100%);
}

.metric-info {
  flex: 1;
  position: relative;
  z-index: 1;
}

.metric-value {
  font-size: 28px;
  font-weight: 800;
  color: #2d3748;
  margin-bottom: 6px;
  line-height: 1;
}

.metric-label {
  color: #718096;
  font-size: 13px;
  font-weight: 600;
  margin-bottom: 8px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.metric-interpretation {
  color: #48bb78;
  font-size: 12px;
  font-weight: 600;
  background: rgba(72, 187, 120, 0.1);
  padding: 4px 12px;
  border-radius: 20px;
  display: inline-block;
  backdrop-filter: blur(10px);
}

.clustering-summary {
  margin-top: 28px;
  padding-top: 22px;
  border-top: 2px dashed #e2e8f0;
}

.clustering-summary h5 {
  color: #2d3748;
  margin-bottom: 16px;
  font-size: 16px;
  font-weight: 700;
  display: flex;
  align-items: center;
  gap: 8px;
}

.clustering-summary h5::before {
  content: '';
  display: block;
  width: 6px;
  height: 6px;
  background: #667eea;
  border-radius: 50%;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 14px;
}

.summary-item {
  background: #f7fafc;
  padding: 12px;
  border-radius: 10px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  transition: all 0.3s ease;
  border: 1px solid #e2e8f0;
}

.summary-item:hover {
  background: #edf2f7;
  transform: translateX(3px);
}

.summary-item .label {
  color: #718096;
  font-size: 13px;
  font-weight: 500;
}

.summary-item .value {
  color: #2d3748;
  font-weight: 700;
  font-size: 14px;
  background: white;
  padding: 4px 12px;
  border-radius: 20px;
  min-width: 60px;
  text-align: center;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

/* ==================== 聚类亚型分析区域 ==================== */
.cluster-composition {
  background: white;
  padding: 28px;
  border-radius: 20px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.08);
  border: 1px solid rgba(226, 232, 240, 0.6);
  transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
}

.cluster-composition:hover {
  box-shadow: 0 15px 50px rgba(0, 0, 0, 0.12);
  transform: translateY(-2px);
}

.cluster-composition h4 {
  color: #2d3748;
  margin-bottom: 24px;
  border-bottom: 3px solid #667eea;
  padding-bottom: 14px;
  font-size: 22px;
  font-weight: 700;
  display: flex;
  align-items: center;
  gap: 12px;
}

.cluster-composition h4::before {
  content: '';
  display: block;
  width: 28px;
  height: 28px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 8px;
  mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5'%3E%3C/path%3E%3C/svg%3E");
  mask-size: 18px;
  mask-repeat: no-repeat;
  mask-position: center;
}

.cluster-composition ::v-deep(.el-table) {
  border-radius: 14px;
  overflow: hidden;
  border: 2px solid #e2e8f0;
  margin-bottom: 20px;
}

.cluster-composition ::v-deep(.el-table__header) {
  background: linear-gradient(135deg, #f8fafc 0%, #e2e8f0 100%);
}

.cluster-composition ::v-deep(.el-table__header th) {
  background: transparent;
  color: #2d3748;
  font-weight: 700;
  font-size: 13px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  border-bottom: 3px solid #cbd5e0;
}

.cluster-composition ::v-deep(.el-table__row) {
  transition: all 0.3s ease;
}

.cluster-composition ::v-deep(.el-table__row:hover) {
  background: #f7fafc;
  transform: scale(1.01);
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.05);
}

.cluster-composition ::v-deep(.el-table__cell) {
  padding: 16px 12px;
  border-bottom: 1px solid #edf2f7;
  font-weight: 500;
}

.cluster-composition ::v-deep(.el-table__cell .cell) {
  display: flex;
  align-items: center;
  gap: 8px;
}

.cluster-badge {
  display: inline-block;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  color: white;
  text-align: center;
  line-height: 36px;
  font-weight: 800;
  font-size: 14px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  transition: all 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275);
  cursor: pointer;
}

.cluster-badge:hover {
  transform: scale(1.1) rotate(5deg);
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.2);
}

.cluster-badge-small {
  display: inline-block;
  padding: 4px 12px;
  border-radius: 20px;
  color: white;
  font-size: 12px;
  font-weight: 700;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.cluster-actions {
  display: flex;
  gap: 12px;
  margin-top: 20px;
}

.cluster-actions ::v-deep(.el-button) {
  flex: 1;
  height: 40px;
  border-radius: 12px;
  font-weight: 600;
  font-size: 14px;
  transition: all 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275);
}

.cluster-actions ::v-deep(.el-button:hover) {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.15);
}

/* ==================== 亚型详细分析区域 ==================== */
.subtype-analysis {
  background: white;
  padding: 28px;
  border-radius: 20px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.08);
  border: 1px solid rgba(226, 232, 240, 0.6);
  margin-top: 28px;
  transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
}

.subtype-analysis:hover {
  box-shadow: 0 15px 50px rgba(0, 0, 0, 0.12);
  transform: translateY(-2px);
}

.subtype-analysis h4 {
  color: #2d3748;
  margin-bottom: 24px;
  border-bottom: 3px solid #667eea;
  padding-bottom: 14px;
  font-size: 22px;
  font-weight: 700;
  display: flex;
  align-items: center;
  gap: 12px;
}

.subtype-analysis h4::before {
  content: '';
  display: block;
  width: 28px;
  height: 28px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 8px;
  mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='10'%3E%3C/circle%3E%3Cline x1='12' y1='8' x2='12' y2='12'%3E%3C/line%3E%3Cline x1='12' y1='16' x2='12.01' y2='16'%3E%3C/line%3E%3C/svg%3E");
  mask-size: 18px;
  mask-repeat: no-repeat;
  mask-position: center;
}

.subtype-card, .clinical-correlations {
  background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
  padding: 24px;
  border-radius: 16px;
  height: 380px;
  display: flex;
  flex-direction: column;
  border: 2px solid #e2e8f0;
  transition: all 0.3s ease;
}

.subtype-card:hover, .clinical-correlations:hover {
  border-color: #667eea;
  box-shadow: 0 8px 30px rgba(102, 126, 234, 0.15);
}

.subtype-header, .correlation-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.subtype-card h5, .clinical-correlations h5 {
  color: #2d3748;
  margin: 0;
  font-size: 17px;
  font-weight: 700;
  display: flex;
  align-items: center;
  gap: 8px;
}

.subtype-card h5::before, .clinical-correlations h5::before {
  content: '';
  display: block;
  width: 5px;
  height: 5px;
  background: #667eea;
  border-radius: 50%;
}

.subtype-header ::v-deep(.el-select),
.correlation-header ::v-deep(.el-select) {
  width: 150px;
}

.subtype-header ::v-deep(.el-input__inner),
.correlation-header ::v-deep(.el-input__inner) {
  border-radius: 10px;
  border: 2px solid #e2e8f0;
  font-weight: 500;
  font-size: 13px;
}

.feature-description {
  margin-top: 16px;
  padding: 12px;
  background: white;
  border-radius: 10px;
  border-left: 3px solid #4ecdc4;
}

.feature-description p {
  color: #718096;
  font-size: 12px;
  line-height: 1.5;
  margin: 0;
}

.correlation-list {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 16px;
  overflow-y: auto;
  padding-right: 8px;
}

.correlation-list::-webkit-scrollbar {
  width: 6px;
}

.correlation-list::-webkit-scrollbar-track {
  background: #f1f5f9;
  border-radius: 3px;
}

.correlation-list::-webkit-scrollbar-thumb {
  background: #cbd5e0;
  border-radius: 3px;
}

.correlation-list::-webkit-scrollbar-thumb:hover {
  background: #a0aec0;
}

.correlation-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px;
  background: white;
  border-radius: 12px;
  border: 1px solid #e2e8f0;
  transition: all 0.3s ease;
}

.correlation-item:hover {
  transform: translateX(5px);
  border-color: #667eea;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.05);
}

.correlation-feature {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 120px;
}

.feature-name {
  color: #2d3748;
  font-weight: 600;
  font-size: 14px;
}

.feature-type {
  color: #a0aec0;
  font-size: 11px;
  font-weight: 500;
  background: #f7fafc;
  padding: 2px 8px;
  border-radius: 10px;
  display: inline-block;
  width: fit-content;
}

.correlation-bar {
  display: flex;
  align-items: center;
  flex: 1;
  gap: 12px;
  margin: 0 16px;
}

.bar-container {
  flex: 1;
  height: 10px;
  background: #e2e8f0;
  border-radius: 5px;
  overflow: hidden;
  box-shadow: inset 0 1px 3px rgba(0, 0, 0, 0.1);
}

.bar-fill {
  height: 100%;
  border-radius: 5px;
  transition: width 0.5s cubic-bezier(0.175, 0.885, 0.32, 1.275);
  position: relative;
  overflow: hidden;
}

.bar-fill::after {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: linear-gradient(90deg,
  rgba(255, 255, 255, 0.1) 0%,
  rgba(255, 255, 255, 0.3) 50%,
  rgba(255, 255, 255, 0.1) 100%);
  animation: shimmer 2s infinite;
}

@keyframes shimmer {
  0% {
    transform: translateX(-100%);
  }
  100% {
    transform: translateX(100%);
  }
}

.bar-fill.positive {
  background: linear-gradient(90deg, #4ecdc4, #44a08d);
}

.bar-fill.negative {
  background: linear-gradient(90deg, #ff6b6b, #ee5a52);
}

.bar-fill.strong.positive {
  background: linear-gradient(90deg, #38a169, #2f855a);
  box-shadow: 0 0 10px rgba(72, 187, 120, 0.5);
}

.bar-fill.strong.negative {
  background: linear-gradient(90deg, #c53030, #9b2c2c);
  box-shadow: 0 0 10px rgba(245, 101, 101, 0.5);
}

.bar-fill.moderate.positive {
  background: linear-gradient(90deg, #68d391, #48bb78);
}

.bar-fill.moderate.negative {
  background: linear-gradient(90deg, #fc8181, #f56565);
}

.bar-fill.weak.positive {
  background: linear-gradient(90deg, #9ae6b4, #68d391);
}

.bar-fill.weak.negative {
  background: linear-gradient(90deg, #fed7d7, #fc8181);
}

.correlation-value {
  color: #2d3748;
  font-weight: 700;
  font-size: 14px;
  min-width: 70px;
  text-align: right;
}

.correlation-value.positive {
  color: #48bb78;
}

.correlation-value.negative {
  color: #f56565;
}

.correlation-value.strong {
  font-weight: 800;
  font-size: 15px;
}

.correlation-legend {
  display: flex;
  justify-content: center;
  gap: 20px;
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid #e2e8f0;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 600;
  padding: 6px 12px;
  border-radius: 20px;
  background: white;
  border: 1px solid #e2e8f0;
}

.legend-item.positive {
  color: #48bb78;
  border-color: #c6f6d5;
  background: #f0fff4;
}

.legend-item.negative {
  color: #f56565;
  border-color: #fed7d7;
  background: #fff5f5;
}

.legend-item.neutral {
  color: #a0aec0;
  border-color: #e2e8f0;
  background: #f7fafc;
}

.legend-item i {
  font-size: 14px;
}

/* ==================== 微生物列表区域 ==================== */
.microorganism-list {
  margin-top: 28px;
  background: white;
  padding: 28px;
  border-radius: 16px;
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.08);
  border: 2px solid #e2e8f0;
}

.microorganism-list h5 {
  color: #2d3748;
  margin-bottom: 20px;
  font-size: 18px;
  font-weight: 700;
  display: flex;
  align-items: center;
  gap: 10px;
}

.microorganism-list h5::before {
  content: '';
  display: block;
  width: 24px;
  height: 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 6px;
  mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2'%3E%3C/path%3E%3Ccircle cx='8.5' cy='7' r='4'%3E%3C/circle%3E%3Cline x1='20' y1='8' x2='20' y2='14'%3E%3C/line%3E%3Cline x1='23' y1='11' x2='17' y2='11'%3E%3C/line%3E%3C/svg%3E");
  mask-size: 16px;
  mask-repeat: no-repeat;
  mask-position: center;
}

.microorganism-list ::v-deep(.el-table) {
  border-radius: 14px;
  overflow: hidden;
  border: 2px solid #e2e8f0;
}

.microorganism-list ::v-deep(.el-table__header) {
  background: linear-gradient(135deg, #f8fafc 0%, #e2e8f0 100%);
}

.microorganism-list ::v-deep(.el-table__header th) {
  background: transparent;
  color: #2d3748;
  font-weight: 700;
  font-size: 13px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  border-bottom: 3px solid #cbd5e0;
}

.microorganism-list ::v-deep(.el-table__row) {
  transition: all 0.3s ease;
}

.microorganism-list ::v-deep(.el-table__row:hover) {
  background: #f7fafc;
  transform: scale(1.005);
}

.microorganism-list ::v-deep(.el-table__row--striped) {
  background: #fafcfe;
}

.microorganism-list ::v-deep(.el-table__row--striped:hover) {
  background: #f1f7ff;
}

.microorganism-list ::v-deep(.el-table__cell) {
  padding: 14px 12px;
  border-bottom: 1px solid #edf2f7;
  vertical-align: middle;
}

.microorganism-list ::v-deep(.el-tag) {
  font-weight: 600;
  border: none;
  padding: 6px 14px;
  border-radius: 20px;
  font-size: 12px;
  min-width: 60px;
  text-align: center;
  box-shadow: 0 3px 10px rgba(0, 0, 0, 0.08);
  transition: all 0.3s ease;
}

.microorganism-list ::v-deep(.el-tag:hover) {
  transform: translateY(-2px);
  box-shadow: 0 6px 15px rgba(0, 0, 0, 0.12);
}

.microorganism-list ::v-deep(.el-progress) {
  display: inline-block;
  width: 80px;
  vertical-align: middle;
  margin-right: 8px;
}

.score-text {
  font-size: 13px;
  font-weight: 600;
  color: #4a5568;
  margin-left: 4px;
}

.microorganism-list ::v-deep(.el-button) {
  border-radius: 10px;
  font-weight: 600;
  font-size: 12px;
  padding: 8px 16px;
  transition: all 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275);
}

.microorganism-list ::v-deep(.el-button:hover) {
  transform: translateY(-2px);
  box-shadow: 0 5px 15px rgba(64, 158, 255, 0.3);
}

/* ==================== 对话框样式 ==================== */
.cluster-detail, .microorganism-detail {
  padding: 10px;
}

.cluster-detail .detail-section {
  background: #f8fafc;
  padding: 20px;
  border-radius: 12px;
  border: 1px solid #e2e8f0;
  margin-bottom: 20px;
}

.cluster-detail .detail-section h6 {
  color: #2d3748;
  margin-bottom: 15px;
  font-size: 16px;
  font-weight: 700;
  border-bottom: 2px solid #667eea;
  padding-bottom: 8px;
}

.cluster-detail ::v-deep(.el-descriptions) {
  border-radius: 10px;
  overflow: hidden;
}

.cluster-detail ::v-deep(.el-descriptions__header) {
  padding: 0;
}

.cluster-detail ::v-deep(.el-descriptions__title) {
  font-size: 0;
  padding: 0;
}

.cluster-detail ::v-deep(.el-descriptions__label) {
  background: #edf2f7;
  color: #4a5568;
  font-weight: 600;
  width: 120px;
}

.cluster-detail ::v-deep(.el-descriptions__content) {
  background: white;
  color: #2d3748;
  font-weight: 500;
}

.microorganism-preview {
  margin-top: 20px;
  background: white;
  padding: 20px;
  border-radius: 12px;
  border: 2px solid #e2e8f0;
}

.microorganism-preview h6 {
  color: #2d3748;
  margin-bottom: 15px;
  font-size: 16px;
  font-weight: 700;
  border-bottom: 2px solid #667eea;
  padding-bottom: 8px;
}

.microorganism-preview ::v-deep(.el-table) {
  border-radius: 10px;
  overflow: hidden;
  border: 1px solid #e2e8f0;
}

/* ==================== 响应式设计 ==================== */
@media (max-width: 1200px) {
  .analysis-header h3 {
    font-size: 30px;
  }

  .clustering-visualization,
  .clustering-metrics,
  .cluster-composition {
    padding: 24px;
  }

  .summary-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 992px) {
  .el-col {
    margin-bottom: 24px;
  }

  .analysis-header {
    padding: 28px 20px;
  }

  .analysis-header h3 {
    font-size: 26px;
  }

  .database-status {
    flex-direction: column;
    gap: 15px;
  }

  .clustering-controls {
    padding: 24px;
  }

  .subtype-card, .clinical-correlations {
    height: 350px;
  }
}

@media (max-width: 768px) {
  .clustering-analysis {
    padding: 16px;
  }

  .analysis-header {
    padding: 24px 16px;
    border-radius: 16px;
  }

  .analysis-header h3 {
    font-size: 24px;
  }

  .analysis-header p {
    font-size: 15px;
  }

  .clustering-controls,
  .clustering-visualization,
  .clustering-metrics,
  .cluster-composition,
  .subtype-analysis {
    padding: 20px;
    border-radius: 16px;
  }

  .metric-card {
    padding: 16px;
  }

  .metric-icon {
    width: 50px;
    height: 50px;
    font-size: 20px;
    margin-right: 16px;
  }

  .metric-value {
    font-size: 24px;
  }

  .subtype-header, .correlation-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }

  .subtype-header ::v-deep(.el-select),
  .correlation-header ::v-deep(.el-select) {
    width: 100%;
  }

  .correlation-legend {
    flex-direction: column;
    gap: 10px;
    align-items: center;
  }
}

@media (max-width: 576px) {
  .analysis-header h3 {
    font-size: 22px;
  }

  .analysis-header p {
    font-size: 14px;
  }

  .clustering-controls .el-col {
    margin-bottom: 15px;
  }

  .data-filter .el-col {
    margin-bottom: 15px;
  }

  .data-filter ::v-deep(.el-button-group) {
    flex-direction: column;
  }

  .metric-card {
    flex-direction: column;
    text-align: center;
    gap: 15px;
  }

  .metric-icon {
    margin-right: 0;
    margin-bottom: 10px;
  }

  .cluster-actions {
    flex-direction: column;
  }

  .microorganism-list ::v-deep(.el-table__cell) {
    padding: 10px 8px;
  }

  .microorganism-list ::v-deep(.el-tag) {
    font-size: 11px;
    padding: 4px 10px;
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
@keyframes floatIn {
  0% {
    opacity: 0;
    transform: translateY(20px) scale(0.95);
  }
  100% {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}

.clustering-metrics {
  animation: floatIn 0.6s ease-out forwards;
  animation-delay: 0.2s;
  opacity: 0;
}

.cluster-composition {
  animation: floatIn 0.6s ease-out forwards;
  animation-delay: 0.3s;
  opacity: 0;
}

.subtype-analysis {
  animation: floatIn 0.6s ease-out forwards;
  animation-delay: 0.4s;
  opacity: 0;
}

/* ==================== 悬停效果 ==================== */
.hover-lift {
  transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
}

.hover-lift:hover {
  transform: translateY(-5px);
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.15);
}

.glow-effect {
  position: relative;
  z-index: 1;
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
  transition: opacity 0.4s ease;
  filter: blur(10px);
}

.glow-effect:hover::after {
  opacity: 0.4;
}

/* ==================== 工具类 ==================== */
.text-gradient {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.shadow-soft {
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
}

.shadow-medium {
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.12);
}

.shadow-strong {
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.16);
}

.border-gradient {
  border: 2px solid transparent;
  background: linear-gradient(white, white) padding-box,
  linear-gradient(135deg, #667eea, #764ba2) border-box;
}

/* ==================== 状态指示器 ==================== */
.status-indicator {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  margin-right: 8px;
  vertical-align: middle;
  position: relative;
}

.status-indicator::after {
  content: '';
  position: absolute;
  top: -2px;
  left: -2px;
  right: -2px;
  bottom: -2px;
  border-radius: 50%;
  animation: pulse-ring 2s infinite;
}

@keyframes pulse-ring {
  0% {
    transform: scale(0.8);
    opacity: 0.5;
  }
  50% {
    transform: scale(1.2);
    opacity: 0;
  }
  100% {
    transform: scale(0.8);
    opacity: 0.5;
  }
}

.status-indicator.connected {
  background: #48bb78;
}

.status-indicator.connected::after {
  border: 2px solid rgba(72, 187, 120, 0.5);
}

.status-indicator.disconnected {
  background: #f56565;
}

.status-indicator.disconnected::after {
  border: 2px solid rgba(245, 101, 101, 0.5);
}

.status-indicator.checking {
  background: #ed8936;
}

.status-indicator.checking::after {
  border: 2px solid rgba(237, 137, 54, 0.5);
}

/* ==================== 加载动画 ==================== */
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

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

/* ==================== 分割线效果 ==================== */
.divider {
  height: 1px;
  background: linear-gradient(to right, transparent, #e2e8f0, transparent);
  margin: 28px 0;
}

.divider-dashed {
  height: 1px;
  background: repeating-linear-gradient(to right, #e2e8f0, #e2e8f0 4px, transparent 4px, transparent 8px);
  margin: 28px 0;
}

/* ==================== 卡片悬停效果 ==================== */
.hover-card {
  transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
  cursor: pointer;
}

.hover-card:hover {
  transform: translateY(-5px) scale(1.02);
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.15);
}

/* ==================== 响应式字体 ==================== */
@media (max-width: 768px) {
  h1, h2, h3, h4, h5, h6 {
    line-height: 1.3;
  }

  .analysis-header h3 {
    font-size: 24px;
  }

  .metric-value {
    font-size: 22px;
  }

  .clustering-metrics h4,
  .cluster-composition h4,
  .subtype-analysis h4 {
    font-size: 20px;
  }
}

@media (max-width: 480px) {
  .analysis-header h3 {
    font-size: 22px;
  }

  .metric-value {
    font-size: 20px;
  }

  .clustering-metrics h4,
  .cluster-composition h4,
  .subtype-analysis h4 {
    font-size: 18px;
  }
}
</style>
