<template>
  <div class="custom-analysis">
    <!-- 头部 -->
    <div class="analysis-header">
      <h2>自定义分析</h2>
      <p>上传真实样本数据并进行格式校验、预处理与探索性分析</p>
    </div>

    <el-alert
      title="研究边界说明"
      description="该模块基于你上传的样本文件进行即时统计与探索性分析，用于方法探索和数据质控；正式论文中的阿尔茨海默病相关结论应优先引用数据库标准化分析页的结果。"
      type="info"
      :closable="false"
      show-icon
      class="analysis-boundary-alert"
    />

    <!-- 步骤指示器 -->
    <div class="analysis-steps">
      <el-steps :active="currentStep" align-center>
        <el-step title="数据上传"></el-step>
        <el-step title="数据预处理"></el-step>
        <el-step title="选择分析"></el-step>
        <el-step title="执行分析"></el-step>
        <el-step title="查看结果"></el-step>
      </el-steps>
    </div>

    <!-- 步骤内容 -->
    <div class="step-content">
      <!-- 步骤1: 数据上传 -->
      <div v-if="currentStep === 1" class="step-1">
        <div class="upload-section">
          <div class="upload-area" @click="triggerFileUpload">
            <i class="el-icon-upload"></i>
            <p>点击上传数据文件</p>
            <p class="upload-hint">支持 CSV、Excel 格式</p>
            <input
                ref="fileInput"
                type="file"
                accept=".csv,.xlsx,.xls"
                @change="handleFileUpload"
                style="display: none"
            />
          </div>

          <div class="upload-actions">
            <el-button type="primary" @click="triggerFileUpload">
              <i class="el-icon-upload"></i> 上传文件
            </el-button>
            <el-button @click="downloadTemplate" type="success">
              <i class="el-icon-download"></i> 下载示例模板
            </el-button>
          </div>
        </div>

        <!-- 格式说明 -->
        <div class="format-guide">
          <div class="guide-header" @click="showFormatGuide = !showFormatGuide">
            <h4>
              <i :class="showFormatGuide ? 'el-icon-arrow-down' : 'el-icon-arrow-right'"></i>
              📋 数据格式要求说明
            </h4>
          </div>

          <div v-if="showFormatGuide" class="guide-content">
            <div class="format-example">
              <p><strong>请按照以下格式准备数据（下载示例模板查看完整结构）：</strong></p>

              <div class="format-table-wrapper">
                <table class="format-table">
                  <thead>
                  <tr>
                    <th>sample_id</th>
                    <th>microorganism</th>
                    <th>abundance</th>
                    <th>relative_abundance</th>
                    <th>group</th>
                    <th>age</th>
                    <th>gender</th>
                  </tr>
                  </thead>
                  <tbody>
                  <tr>
                    <td>Sample_001</td>
                    <td>Bacteroides</td>
                    <td>45.2</td>
                    <td>0.125</td>
                    <td>AD</td>
                    <td>72</td>
                    <td>M</td>
                  </tr>
                  <tr>
                    <td>Sample_002</td>
                    <td>Escherichia</td>
                    <td>23.1</td>
                    <td>0.064</td>
                    <td>Control</td>
                    <td>68</td>
                    <td>F</td>
                  </tr>
                  </tbody>
                </table>
              </div>

              <div class="format-notes">
                <div class="notes-columns">
                  <div class="column">
                    <h5>必需字段：</h5>
                    <ul>
                      <li><strong>sample_id</strong>: 样本编号（唯一标识）</li>
                      <li><strong>microorganism</strong>: 微生物名称</li>
                      <li><strong>group</strong>: 实验分组（如 AD/Control）</li>
                    </ul>
                  </div>
                  <div class="column">
                    <h5>可选字段：</h5>
                    <ul>
                      <li><strong>abundance</strong>: 丰度值</li>
                      <li><strong>relative_abundance</strong>: 相对丰度(0-1)</li>
                      <li><strong>age</strong>: 年龄</li>
                      <li><strong>gender</strong>: 性别(M/F)</li>
                    </ul>
                  </div>
                </div>

                <div class="format-tips">
                  <p><strong>💡 使用建议：</strong></p>
                  <p>1. 先下载示例模板，在其基础上修改数据</p>
                  <p>2. 确保表头名称与示例一致</p>
                  <p>3. 数值字段填写数字，文本字段填写文字</p>
                  <p>4. 缺失值可以留空，系统会自动处理</p>
                  <p>5. 建议使用Excel编辑后保存为CSV格式</p>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- 文件预览 -->
        <div v-if="uploadedFile" class="file-preview">
          <div class="file-info">
            <div class="file-info-left">
              <el-tag type="success" size="medium">
                <i class="el-icon-document"></i> {{ uploadedFile.name }}
              </el-tag>
              <span class="file-size">{{ formatFileSize(uploadedFile.size) }}</span>
              <span class="file-rows">{{ uploadedData.length }} 行数据</span>
            </div>
            <div class="file-info-right">
              <el-button size="small" @click="validateData" type="warning">
                <i class="el-icon-check"></i> 验证格式
              </el-button>
              <el-button size="small" @click="removeFile" type="danger">
                <i class="el-icon-delete"></i> 移除
              </el-button>
            </div>
          </div>

          <div v-if="previewData.length > 0" class="data-preview">
            <h4>数据预览 (前10行)</h4>
            <div class="table-wrapper">
              <el-table :data="previewData" border stripe height="250" style="width: 100%">
                <el-table-column
                    v-for="col in previewColumns"
                    :key="col"
                    :prop="col"
                    :label="col"
                    min-width="120"
                    show-overflow-tooltip
                >
                  <template #default="{ row }">
                    <span :class="{ 'number-cell': typeof row[col] === 'number' }">
                      {{ row[col] }}
                    </span>
                  </template>
                </el-table-column>
              </el-table>
            </div>
            <div class="preview-footer">
              <span class="preview-info">共 {{ uploadedData.length }} 行，{{ previewColumns.length }} 列</span>
              <el-button size="mini" @click="downloadCurrentData" type="text">
                <i class="el-icon-download"></i> 下载完整数据
              </el-button>
            </div>
          </div>

          <!-- 验证结果 -->
          <div v-if="validationResult" class="validation-result">
            <div :class="['validation-alert', validationResult.status]">
              <div class="alert-content">
                <i :class="validationResult.icon"></i>
                <div>
                  <p>{{ validationResult.message }}</p>
                  <p v-if="validationResult.details" class="alert-details">
                    {{ validationResult.details }}
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 步骤2: 数据预处理 -->
      <div v-if="currentStep === 2" class="step-2">
        <div class="preprocess-section">
          <h4><i class="el-icon-setting"></i> 预处理选项</h4>

          <div class="preprocess-options">
            <el-form label-width="140px">
              <el-form-item label="缺失值处理">
                <el-radio-group v-model="preprocess.missing">
                  <el-radio label="remove">删除缺失行</el-radio>
                  <el-radio label="mean">均值填充</el-radio>
                  <el-radio label="median">中位数填充</el-radio>
                </el-radio-group>
              </el-form-item>

              <el-form-item label="标准化方法">
                <el-radio-group v-model="preprocess.normalization">
                  <el-radio label="zscore">Z-score标准化</el-radio>
                  <el-radio label="minmax">Min-Max归一化</el-radio>
                  <el-radio label="log">对数转换</el-radio>
                  <el-radio label="none">不处理</el-radio>
                </el-radio-group>
              </el-form-item>

              <el-form-item label="过滤低丰度">
                <div class="filter-options">
                  <el-switch v-model="preprocess.filterLow"></el-switch>
                  <template v-if="preprocess.filterLow">
                    <span style="margin: 0 10px">阈值:</span>
                    <el-input-number
                        v-model="preprocess.minAbundance"
                        :min="0"
                        :max="0.1"
                        :step="0.001"
                        :precision="3"
                        size="small"
                        controls-position="right"
                    />
                  </template>
                </div>
              </el-form-item>

              <el-form-item label="移除低方差">
                <el-switch v-model="preprocess.removeLowVariance"></el-switch>
                <span v-if="preprocess.removeLowVariance" style="margin-left: 10px; color: #666; font-size: 12px">
                  方差阈值: 0.001
                </span>
              </el-form-item>
            </el-form>
          </div>

          <div class="process-actions">
            <el-button
                type="primary"
                @click="applyPreprocess"
                :loading="processing"
                icon="el-icon-refresh"
            >
              应用预处理
            </el-button>
            <el-button @click="resetPreprocess" icon="el-icon-refresh-left">
              重置
            </el-button>
          </div>
        </div>

        <!-- 预览 -->
        <div v-if="processedData.length > 0" class="preview-section">
          <div class="preview-header">
            <h4><i class="el-icon-data-analysis"></i> 预处理效果预览</h4>
            <div class="stats-summary">
              <el-tag type="info">原始: {{ uploadedData.length }}行</el-tag>
              <i class="el-icon-right"></i>
              <el-tag type="success">处理后: {{ processedData.length }}行</el-tag>
            </div>
          </div>

          <div class="data-tabs">
            <el-tabs v-model="previewTab">
              <el-tab-pane label="处理后数据" name="processed">
                <div class="table-wrapper">
                  <el-table :data="processedPreview" border stripe height="280">
                    <el-table-column
                        v-for="col in processedColumns"
                        :key="col"
                        :prop="col"
                        :label="col"
                        min-width="120"
                        show-overflow-tooltip
                    />
                  </el-table>
                </div>
              </el-tab-pane>
              <el-tab-pane label="原始数据" name="original">
                <div class="table-wrapper">
                  <el-table :data="previewData" border stripe height="280">
                    <el-table-column
                        v-for="col in previewColumns"
                        :key="col"
                        :prop="col"
                        :label="col"
                        min-width="120"
                        show-overflow-tooltip
                    />
                  </el-table>
                </div>
              </el-tab-pane>
            </el-tabs>
          </div>

          <div class="preview-footer">
            <div class="summary-stats">
              <div class="stat-item">
                <span class="stat-label">数值列:</span>
                <span class="stat-value">{{ numericColumns.length }}</span>
              </div>
              <div class="stat-item">
                <span class="stat-label">文本列:</span>
                <span class="stat-value">{{ textColumns.length }}</span>
              </div>
              <div class="stat-item">
                <span class="stat-label">缺失值:</span>
                <span class="stat-value">{{ missingValueCount }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 步骤3: 选择分析方法 -->
      <div v-if="currentStep === 3" class="step-3">
        <div class="methods-section">
          <h4><i class="el-icon-menu"></i> 选择分析方法</h4>
          <p class="methods-intro">请选择您需要的分析方法（可多选）：</p>

          <div class="method-cards">
            <div
                v-for="method in analysisMethods"
                :key="method.id"
                :class="['method-card', { selected: selectedMethods.includes(method.id) }]"
                @click="toggleMethod(method.id)"
            >
              <div class="card-check">
                <i v-if="selectedMethods.includes(method.id)" class="el-icon-check"></i>
              </div>
              <div class="method-icon" :style="{ background: method.color }">
                <i :class="method.icon"></i>
              </div>
              <div class="method-info">
                <h5>{{ method.name }}</h5>
                <p>{{ method.description }}</p>
                <div class="method-tags">
                  <el-tag size="mini" type="info">{{ method.duration }}</el-tag>
                  <el-tag size="mini" :type="method.complexity === '高' ? 'danger' : method.complexity === '中' ? 'warning' : 'success'">
                    {{ method.complexity }}
                  </el-tag>
                </div>
              </div>
            </div>
          </div>

          <div class="selected-info" v-if="selectedMethods.length > 0">
            <div class="selected-summary">
              <i class="el-icon-check"></i>
              <span>已选择 {{ selectedMethods.length }} 种分析方法</span>
            </div>
            <div class="selected-list">
              <el-tag
                  v-for="methodId in selectedMethods"
                  :key="methodId"
                  closable
                  @close="removeMethod(methodId)"
                  size="small"
              >
                {{ getMethodName(methodId) }}
              </el-tag>
            </div>
          </div>

          <div v-else class="empty-selection">
            <i class="el-icon-warning-outline"></i>
            <p>请至少选择一种分析方法</p>
          </div>
        </div>
      </div>

      <!-- 步骤4: 执行分析 -->
      <div v-if="currentStep === 4" class="step-4">
        <div class="progress-section">
          <h4><i class="el-icon-timer"></i> 分析进度</h4>

          <div class="progress-main">
            <div class="progress-bar-wrapper">
              <el-progress
                  :percentage="progress.total"
                  :stroke-width="16"
                  :status="progress.status"
                  :show-text="false"
              />
              <div class="progress-text">
                {{ progress.status === 'success' ? '✅ 完成' :
                  progress.status === 'exception' ? '❌ 失败' :
                      `分析中... ${progress.total}%` }}
              </div>
            </div>

            <div class="progress-info">
              <div class="info-item">
                <i class="el-icon-time"></i>
                <span>开始时间: {{ formatTime(startTime) }}</span>
              </div>
              <div class="info-item">
                <i class="el-icon-timer"></i>
                <span>运行时间: {{ runningTime }}</span>
              </div>
              <div class="info-item">
                <i class="el-icon-time"></i>
                <span>剩余时间: {{ estimateTime }}</span>
              </div>
            </div>
          </div>

          <!-- 方法进度 -->
          <div class="method-progress" v-if="selectedMethods.length > 0">
            <h5>方法执行进度</h5>
            <div
                v-for="methodId in selectedMethods"
                :key="methodId"
                class="method-item"
            >
              <div class="method-name">
                <i :class="getMethodIcon(methodId)"></i>
                <span>{{ getMethodName(methodId) }}</span>
              </div>
              <div class="method-progress-bar">
                <el-progress
                    :percentage="progress.methods[methodId] || 0"
                    :stroke-width="8"
                    :show-text="false"
                />
              </div>
              <div class="method-status">
                <el-tag
                    size="mini"
                    :type="getMethodStatusType(methodId)"
                >
                  {{ getMethodStatusText(methodId) }}
                </el-tag>
              </div>
            </div>
          </div>

          <!-- 日志 -->
          <div class="progress-logs">
            <div class="logs-header">
              <h5><i class="el-icon-chat-dot-round"></i> 分析日志</h5>
              <div class="logs-actions">
                <el-button size="mini" @click="clearLogs" icon="el-icon-delete">
                  清空
                </el-button>
                <el-button size="mini" @click="exportLogs" icon="el-icon-download">
                  导出
                </el-button>
              </div>
            </div>
            <div class="logs-content">
              <div
                  v-for="(log, index) in progressLogs"
                  :key="index"
                  class="log-item"
                  :class="log.type"
              >
                <span class="log-time">{{ log.time }}</span>
                <i :class="getLogIcon(log.type)"></i>
                <span class="log-message">{{ log.message }}</span>
              </div>
              <div v-if="progressLogs.length === 0" class="empty-logs">
                暂无日志
              </div>
            </div>
          </div>

          <!-- 控制按钮 -->
          <div class="control-buttons">
            <el-button
                type="primary"
                @click="startAnalysis"
                :loading="isRunning"
                :disabled="selectedMethods.length === 0 || isRunning"
                icon="el-icon-video-play"
                size="medium"
            >
              {{ isRunning ? '分析中...' : '开始分析' }}
            </el-button>
            

            <!-- 修改停止按钮 -->
            <el-button
                @click.prevent="handleStopAnalysis"
                :disabled="!isRunning"
                type="danger"
                icon="el-icon-switch-button"
                size="medium"
            >
              停止
            </el-button>
            <el-button
                @click="restartAnalysis"
                :disabled="isRunning"
                icon="el-icon-refresh"
                size="medium"
            >
              重新开始
            </el-button>
          </div>
        </div>
      </div>

      <!-- 步骤5: 查看结果 -->
      <div v-if="currentStep === 5" class="step-5">
        <div class="results-section">
          <div class="results-header">
            <h4><i class="el-icon-finished"></i> 分析结果</h4>
            <div class="results-summary">
              <el-tag type="success">分析完成</el-tag>
              <span class="summary-time">完成时间: {{ formatTime(new Date()) }}</span>
            </div>
          </div>

          <!-- 结果概览 -->
          <div class="results-overview">
            <el-row :gutter="20">
              <el-col :span="6" v-for="stat in resultStats" :key="stat.label">
                <div class="stat-card" :class="stat.type">
                  <div class="stat-icon">
                    <i :class="stat.icon"></i>
                  </div>
                  <div class="stat-content">
                    <div class="stat-value">{{ stat.value }}</div>
                    <div class="stat-label">{{ stat.label }}</div>
                  </div>
                </div>
              </el-col>
            </el-row>
          </div>

          <!-- 结果列表 -->
          <div class="results-list">
            <div class="list-header">
              <h5><i class="el-icon-tickets"></i> 详细结果</h5>
              <div class="list-actions">
                <el-button size="small" @click="exportAllResults" icon="el-icon-download">
                  导出所有结果
                </el-button>
                <el-button size="small" @click="saveAnalysis" icon="el-icon-folder-checked">
                  保存分析
                </el-button>
              </div>
            </div>

            <el-table :data="analysisResults" border stripe>
              <el-table-column prop="name" label="分析项目" width="180">
                <template #default="{ row }">
                  <div class="result-title">
                    <div class="result-icon" :style="{ background: row.color }">
                      <i :class="row.icon"></i>
                    </div>
                    <div>
                      <div class="result-name">{{ row.name }}</div>
                      <div class="result-method">{{ row.method }}</div>
                    </div>
                  </div>
                </template>
              </el-table-column>
              <el-table-column prop="status" label="状态" width="100">
                <template #default="{ row }">
                  <el-tag :type="row.status === 'success' ? 'success' : 'warning'" size="small">
                    {{ row.status === 'success' ? '成功' : row.status }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="time" label="耗时" width="100" />
              <el-table-column prop="fileSize" label="文件大小" width="100" />
              <el-table-column label="操作" width="250">
                <template #default="{ row }">
                  <div class="result-actions">

                    <el-button
                        size="mini"
                        @click="downloadResultFile(row)"
                        :disabled="row.status !== 'success'"
                        icon="el-icon-download"
                    >
                      下载
                    </el-button>
                    <el-dropdown @command="handleResultCommand($event, row)">
                      <el-button size="mini">
                        更多<i class="el-icon-arrow-down el-icon--right"></i>
                      </el-button>
                      <template #dropdown>
                        <el-dropdown-menu>
                          <el-dropdown-item command="saveChart" v-if="row.chartId">保存图片</el-dropdown-item>
                          <el-dropdown-item command="share">分享</el-dropdown-item>
                          <el-dropdown-item command="delete" divided>删除</el-dropdown-item>
                        </el-dropdown-menu>
                      </template>
                    </el-dropdown>
                  </div>
                </template>
              </el-table-column>
            </el-table>
          </div>

          <!-- 可视化展示 -->
          <div class="visualization-section">
            <div class="viz-header">
              <h5><i class="el-icon-data-line"></i> 可视化结果</h5>
              <div class="viz-controls">
                <el-select v-model="selectedVizType" placeholder="选择图表类型" size="small" @change="renderSelectedChart">
                  <el-option label="多样性分析" value="diversity"></el-option>
                  <el-option label="相关性分析" value="correlation"></el-option>
                  <el-option label="组成分析" value="composition"></el-option>
                  <el-option label="差异分析" value="differential"></el-option>
                </el-select>
                <el-button
                    size="small"
                    @click="exportVisualization"
                    icon="el-icon-download"
                    :disabled="!selectedVizType"
                >
                  导出图表
                </el-button>
              </div>
            </div>

            <div class="chart-container">
              <!-- 多样性分析图表 -->
              <div v-if="selectedVizType === 'diversity'" class="chart-wrapper">
                <div class="chart-header">
                  <h6>α多样性指数对比</h6>
                  <div class="chart-tools">
                    <el-button size="mini" @click="saveChartAsImage('diversity')" icon="el-icon-picture">
                      保存图片
                    </el-button>
                    <el-button size="mini" @click="showFullscreen('diversity')" icon="el-icon-full-screen">
                      全屏
                    </el-button>
                  </div>
                </div>
                <div class="chart-content">
                  <div id="diversity-chart" style="width: 100%; height: 400px;"></div>
                </div>
              </div>

              <!-- 相关性分析图表 -->
              <div v-if="selectedVizType === 'correlation'" class="chart-wrapper">
                <div class="chart-header">
                  <h6>物种相关性热图</h6>
                  <div class="chart-tools">
                    <el-button size="mini" @click="saveChartAsImage('correlation')" icon="el-icon-picture">
                      保存图片
                    </el-button>
                    <el-button size="mini" @click="showFullscreen('correlation')" icon="el-icon-full-screen">
                      全屏
                    </el-button>
                  </div>
                </div>
                <div class="chart-content">
                  <div id="correlation-chart" style="width: 100%; height: 400px;"></div>
                </div>
              </div>

              <!-- 组成分析图表 -->
              <div v-if="selectedVizType === 'composition'" class="chart-wrapper">
                <div class="chart-header">
                  <h6>Top 10 微生物组成</h6>
                  <div class="chart-tools">
                    <el-button size="mini" @click="saveChartAsImage('composition')" icon="el-icon-picture">
                      保存图片
                    </el-button>
                    <el-button size="mini" @click="showFullscreen('composition')" icon="el-icon-full-screen">
                      全屏
                    </el-button>
                  </div>
                </div>
                <div class="chart-content">
                  <div id="composition-chart" style="width: 100%; height: 400px;"></div>
                </div>
              </div>

              <!-- 差异分析图表 -->
              <div v-if="selectedVizType === 'differential'" class="chart-wrapper">
                <div class="chart-header">
                  <h6>差异物种火山图</h6>
                  <div class="chart-tools">
                    <el-button size="mini" @click="saveChartAsImage('differential')" icon="el-icon-picture">
                      保存图片
                    </el-button>
                    <el-button size="mini" @click="showFullscreen('differential')" icon="el-icon-full-screen">
                      全屏
                    </el-button>
                  </div>
                </div>
                <div class="chart-content">
                  <div id="differential-chart" style="width: 100%; height: 400px;"></div>
                </div>
              </div>

              <!-- 空状态 -->
              <div v-if="!selectedVizType" class="empty-viz">
                <div class="empty-content">
                  <i class="el-icon-pie-chart"></i>
                  <p>请选择要查看的图表类型</p>
                  <el-button size="small" @click="selectedVizType = 'diversity'" type="primary">
                    查看多样性分析
                  </el-button>
                </div>
              </div>
            </div>
          </div>

          <!-- 结果操作 -->
          <div class="result-operations">
            <div class="operations-buttons">
              <el-button-group>

                <el-button @click="shareResults" icon="el-icon-share">
                  分享结果
                </el-button>
              </el-button-group>

              <el-button-group style="margin-left: 20px">
                <el-button @click="restartAnalysis" icon="el-icon-refresh-left">
                  重新开始
                </el-button>
              </el-button-group>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 底部导航 -->
    <div class="step-navigation">
      <div class="nav-left">
        <el-button
            @click="prevStep"
            :disabled="currentStep === 1 || isRunning"
            icon="el-icon-arrow-left"
        >
          上一步
        </el-button>
      </div>

      <div class="nav-center">
        <span class="step-info">步骤 {{ currentStep }}/5</span>
      </div>

      <div class="nav-right">
        <el-button
            type="primary"
            @click="nextStep"
            :disabled="!canProceed || isRunning"
            :loading="stepLoading"
            icon="el-icon-arrow-right"
        >
          {{ currentStep === 5 ? '完成' : '下一步' }}
        </el-button>
      </div>
    </div>

    <!-- 结果详情对话框 -->
    <el-dialog
        :title="selectedResult ? `${selectedResult.name} - 详细结果` : '结果详情'"
        :visible.sync="showResultDialog"
        width="80%"
        top="5vh"
        class="result-dialog"
    >
      <div v-if="selectedResult" class="dialog-content">
        <div class="result-detail-header">
          <div class="result-basic-info">
            <el-tag :type="selectedResult.status === 'success' ? 'success' : 'warning'">
              {{ selectedResult.status === 'success' ? '成功' : selectedResult.status }}
            </el-tag>
            <span class="result-meta">分析方法: {{ selectedResult.method }}</span>
            <span class="result-meta">执行时间: {{ selectedResult.time }}</span>
            <span class="result-meta">文件大小: {{ selectedResult.fileSize }}</span>
          </div>

          <div class="result-actions">
            <el-button @click="downloadResultFile(selectedResult)" icon="el-icon-download" size="small">
              下载结果
            </el-button>
            <el-button @click="saveChartAsImage(selectedResult.chartId)" icon="el-icon-picture" size="small">
              保存图表
            </el-button>
          </div>
        </div>

        <div class="result-content">
          <div v-if="selectedResult.id === 'diversity'" class="diversity-detail">
            <h5>多样性分析结果</h5>
            <div class="detail-chart" style="width: 100%; height: 300px;" ref="diversityDetailChart"></div>
            <div class="detail-table">
              <el-table :data="buildDiversitySummary()" border style="width: 100%">
                <el-table-column prop="group" label="分组" width="120"></el-table-column>
                <el-table-column prop="shannon" label="Shannon指数" width="120"></el-table-column>
                <el-table-column prop="simpson" label="Simpson指数" width="120"></el-table-column>
                <el-table-column prop="richness" label="Richness" width="120"></el-table-column>
                <el-table-column prop="observed" label="Observed Species" width="140"></el-table-column>
              </el-table>
            </div>
          </div>

          <div v-else-if="selectedResult.id === 'correlation'" class="correlation-detail">
            <h5>相关性分析结果</h5>
            <div class="detail-chart" style="width: 100%; height: 300px;" ref="correlationDetailChart"></div>
          </div>

          <div v-else-if="selectedResult.id === 'composition'" class="composition-detail">
            <h5>群落组成分析结果</h5>
            <div class="detail-chart" style="width: 100%; height: 300px;" ref="compositionDetailChart"></div>
          </div>

          <div v-else-if="selectedResult.id === 'differential'" class="differential-detail">
            <h5>差异分析结果</h5>
            <div class="detail-chart" style="width: 100%; height: 300px;" ref="differentialDetailChart"></div>
          </div>

          <div v-else class="generic-detail">
            <h5>{{ selectedResult.name }} 结果详情</h5>
            <p>分析已完成，结果数据已生成。</p>
            <p>请点击下载按钮获取完整分析结果文件。</p>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script>
import { Message, MessageBox } from 'element-ui'
import { buildApiUrl } from '@/utils/runtimeConfig'

export default {
  name: 'CustomAnalysis',
  data() {
    return {
      currentStep: 1,
      stepLoading: false,
      showFormatGuide: true,
      showResultDialog: false,

      // 文件上传相关
      uploadedFile: null,
      uploadedData: [],
      previewData: [],
      previewColumns: [],
      previewTab: 'processed',
      validationResult: null,

      // 预处理相关
      preprocess: {
        missing: 'mean',
        normalization: 'zscore',
        filterLow: true,
        minAbundance: 0.001,
        removeLowVariance: false
      },
      processing: false,
      processedData: [],

      // 分析方法
      analysisMethods: [
        {
          id: 'diversity',
          name: '多样性分析',
          description: '计算α/β多样性指数，评估微生物群落多样性',
          icon: 'el-icon-pie-chart',
          color: '#667eea',
          duration: '约5分钟',
          complexity: '低'
        },
        {
          id: 'composition',
          name: '组成分析',
          description: '分析微生物群落组成结构',
          icon: 'el-icon-data-board',
          color: '#f56c6c',
          duration: '约3分钟',
          complexity: '低'
        },
        {
          id: 'correlation',
          name: '相关性分析',
          description: '分析物种间的相关性网络',
          icon: 'el-icon-connection',
          color: '#e6a23c',
          duration: '约8分钟',
          complexity: '中'
        },
        {
          id: 'differential',
          name: '差异分析',
          description: '识别组间差异微生物',
          icon: 'el-icon-trend-charts',
          color: '#67c23a',
          duration: '约10分钟',
          complexity: '高'
        }
      ],
      selectedMethods: ['diversity', 'correlation'],

      // 分析进度
      isRunning: false,
      progress: {
        total: 0,
        status: '',
        methods: {}
      },
      startTime: null,
      progressLogs: [],

      // 分析结果
      analysisResults: [],
      selectedResult: null,
      selectedVizType: 'diversity',

      // 图表相关
      charts: {},
      detailCharts: {},

      // 计时器
      timer: null,
      runningTimer: null,
      runningTime: '00:00:00'
    }
  },
  computed: {
    canProceed() {
      switch (this.currentStep) {
        case 1:
          return this.uploadedFile !== null
        case 2:
          return this.processedData.length > 0
        case 3:
          return this.selectedMethods.length > 0
        case 4:
          return this.progress.total === 100 || !this.isRunning
        default:
          return true
      }
    },

    processedPreview() {
      return this.processedData.slice(0, 10)
    },

    processedColumns() {
      return this.processedData.length > 0 ? Object.keys(this.processedData[0]) : []
    },

    numericColumns() {
      if (this.processedData.length === 0) return []
      const firstRow = this.processedData[0]
      return Object.keys(firstRow).filter(key =>
          typeof firstRow[key] === 'number'
      )
    },

    textColumns() {
      if (this.processedData.length === 0) return []
      const firstRow = this.processedData[0]
      return Object.keys(firstRow).filter(key =>
          typeof firstRow[key] === 'string'
      )
    },

    missingValueCount() {
      if (this.processedData.length === 0) return 0
      let count = 0
      this.processedData.forEach(row => {
        Object.values(row).forEach(value => {
          if (value === null || value === undefined || value === '' || (typeof value === 'number' && isNaN(value))) {
            count++
          }
        })
      })
      return count
    },

    estimateTime() {
      if (this.progress.total === 0) return '--'
      if (this.progress.total === 100) return '已完成'

      const elapsed = (Date.now() - this.startTime) / 1000
      const remaining = (elapsed / this.progress.total) * (100 - this.progress.total)

      if (remaining > 3600) return `${Math.floor(remaining / 3600)}小时${Math.floor((remaining % 3600) / 60)}分钟`
      if (remaining > 60) return `${Math.floor(remaining / 60)}分钟${Math.floor(remaining % 60)}秒`
      return `${Math.floor(remaining)}秒`
    },

    resultStats() {
      const successCount = this.analysisResults.filter(r => r.status === 'success').length
      const totalCount = this.analysisResults.length

      return [
        {
          label: '总分析数',
          value: totalCount,
          icon: 'el-icon-document',
          type: 'primary'
        },
        {
          label: '成功数',
          value: successCount,
          icon: 'el-icon-success',
          type: 'success'
        },
        {
          label: '失败数',
          value: totalCount - successCount,
          icon: 'el-icon-warning',
          type: 'warning'
        },
        {
          label: '总耗时',
          value: this.runningTime,
          icon: 'el-icon-timer',
          type: 'info'
        }
      ]
    }
  },
  watch: {
    selectedVizType: {
      immediate: true,
      handler(newVal) {
        if (newVal && this.currentStep === 5) {
          this.$nextTick(() => {
            this.renderSelectedChart()
          })
        }
      }
    }
  },
  methods: {
    // 添加新的停止处理方法
    async handleStopAnalysis() {
      try {
        await this.stopAnalysis()
      } catch (error) {
        // 用户取消的情况不需要提示错误
        if (error.message !== '用户取消') {
          console.error('停止分析出错:', error)
          this.safeMessage({
            type: 'error',
            message: '停止分析时出错',
            duration: 2000
          })
        }
      }
    },
    // 步骤导航
    async nextStep() {
      if (this.currentStep < 5) {
        this.stepLoading = true

        // 验证当前步骤
        if (this.currentStep === 1 && !this.uploadedFile) {
          Message.error('请先上传数据文件')
          this.stepLoading = false
          return
        }

        if (this.currentStep === 2 && this.processedData.length === 0) {
          Message.warning('请先应用数据预处理')
          this.stepLoading = false
          return
        }

        if (this.currentStep === 3 && this.selectedMethods.length === 0) {
          Message.error('请至少选择一种分析方法')
          this.stepLoading = false
          return
        }

        // 切换到下一步
        await new Promise(resolve => setTimeout(resolve, 300))
        this.currentStep++
        this.stepLoading = false

        // 如果是第5步，初始化图表
        if (this.currentStep === 5) {
          this.$nextTick(() => {
            if (!this.selectedVizType) {
              this.selectedVizType = 'diversity'
            }
            this.renderSelectedChart()
          })
        }
      } else {
        this.completeAnalysis()
      }
    },

    prevStep() {
      if (this.currentStep > 1) {
        this.currentStep--
      }
    },

    // 文件操作
    triggerFileUpload() {
      this.$refs.fileInput.click()
    },

    async handleFileUpload(event) {
      const file = event.target.files[0]
      if (!file) return

      // 验证文件类型
      const ext = file.name.split('.').pop().toLowerCase()
      if (!['csv', 'xlsx', 'xls'].includes(ext)) {
        Message.error('只支持 CSV、Excel 格式')
        return
      }

      // 验证文件大小
      if (file.size > 20 * 1024 * 1024) {
        Message.error('文件大小不能超过20MB')
        return
      }

      this.uploadedFile = file
      this.validationResult = null

      try {
        // 调用专用上传解析接口，确保自定义分析使用完整文件而非预览截断数据
        const formData = new FormData()
        formData.append('file', file)

        const response = await fetch(buildApiUrl('/api/analysis/custom/upload'), {
          method: 'POST',
          body: formData
        })

        if (!response.ok) throw new Error('上传失败')

        const result = await response.json()

        if (result.success) {
          this.processUploadedData(result.rows || result.preview || [])

          // 验证数据格式
          this.validateData()

          Message.success(`文件上传成功，共解析 ${result.total_rows || this.uploadedData.length} 行数据`)
        } else {
          throw new Error(result.error || '上传失败')
        }
      } catch (error) {
        console.error('上传失败:', error)
        Message.error(error.message || '上传失败，请检查文件格式与编码')
      }
    },

    formatFileSize(bytes) {
      if (bytes < 1024) return bytes + ' B'
      if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
      return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
    },

    removeFile() {
      this.uploadedFile = null
      this.uploadedData = []
      this.processedData = []
      this.previewData = []
      this.validationResult = null
      this.$refs.fileInput.value = ''
      Message.info('文件已移除')
    },

    downloadTemplate() {
      const template = `sample_id,microorganism,abundance,relative_abundance,group,age,gender,bmi,mmse_score,pathway,metabolite,correlation_score,p_value
Sample_001,Bacteroides,45.2,0.125,AD,72,M,24.5,18,氨基酸代谢,丁酸,0.856,0.001
Sample_002,Escherichia,23.1,0.064,Control,68,F,26.1,29,碳水化合物代谢,丙酸,-0.423,0.035
Sample_003,Lactobacillus,67.8,0.188,AD,75,M,23.8,16,脂质代谢,乙酸,0.721,0.002
Sample_004,Bifidobacterium,34.5,0.096,Control,70,F,25.2,28,能量代谢,乳酸,0.543,0.015
Sample_005,Clostridium,28.9,0.080,AD,78,M,22.9,14,氨基酸代谢,丁酸,0.612,0.008
Sample_006,Faecalibacterium,12.3,0.034,AD,74,F,25.8,19,短链脂肪酸代谢,丁酸,0.789,0.003
Sample_007,Ruminococcus,8.9,0.025,Control,65,M,26.3,27,纤维素分解,乙酸,0.234,0.142
Sample_008,Akkermansia,5.6,0.016,AD,80,F,23.2,15,粘蛋白降解,丙酸,0.456,0.028
Sample_009,Prevotella,34.1,0.095,Control,71,M,24.9,30,碳水化合物发酵,乙酸,-0.321,0.065
Sample_010,Enterococcus,7.2,0.020,AD,76,F,22.5,17,乳糖代谢,乳酸,0.389,0.042`

      this.downloadCSV(template, 'microbiome_template.csv')
      Message.success('模板下载成功！请在该模板基础上修改数据')
    },

    downloadCSV(content, filename) {
      const blob = new Blob(['\ufeff' + content], { type: 'text/csv;charset=utf-8;' })
      const link = document.createElement('a')
      const url = URL.createObjectURL(blob)

      link.href = url
      link.download = filename
      link.click()
      URL.revokeObjectURL(url)
    },

    validateData() {
      if (this.uploadedData.length === 0) {
        this.validationResult = {
          status: 'error',
          icon: 'el-icon-error',
          message: '数据为空，请检查文件格式'
        }
        return false
      }

      const firstRow = this.uploadedData[0]
      const requiredFields = ['sample_id', 'microorganism', 'group']
      const missingFields = requiredFields.filter(field => !(field in firstRow))

      if (missingFields.length > 0) {
        this.validationResult = {
          status: 'warning',
          icon: 'el-icon-warning',
          message: '数据格式不完整',
          details: `缺少字段: ${missingFields.join(', ')}。建议下载示例模板参考。`
        }
        return false
      }

      // 检查数据质量
      const rowCount = this.uploadedData.length
      const colCount = Object.keys(firstRow).length

      if (colCount < 3) {
        this.validationResult = {
          status: 'warning',
          icon: 'el-icon-warning',
          message: '数据列数较少',
          details: `仅检测到 ${colCount} 列数据，可能影响分析结果。`
        }
      } else {
        this.validationResult = {
          status: 'success',
          icon: 'el-icon-success',
          message: '数据格式验证通过',
          details: `共 ${rowCount} 行，${colCount} 列数据。`
        }
      }

      return true
    },

    processUploadedData(data) {
      this.uploadedData = data.map(item => {
        const processed = {}
        Object.keys(item).forEach(key => {
          // 统一字段名
          const normalizedKey = key.toLowerCase().replace(/\s+/g, '_')
          const val = item[key]

          // 尝试转换为数字
          if (val !== '' && val != null) {
            const numVal = parseFloat(val)
            processed[normalizedKey] = isNaN(numVal) ? val : numVal
          } else {
            processed[normalizedKey] = null
          }
        })
        return processed
      })

      this.processedData = [...this.uploadedData]
      this.previewData = this.uploadedData.slice(0, 10)
      this.previewColumns = Object.keys(this.uploadedData[0] || {})
    },

    downloadCurrentData() {
      if (this.uploadedData.length === 0) {
        Message.warning('没有数据可下载')
        return
      }

      const headers = this.previewColumns.join(',')
      const rows = this.uploadedData.map(row =>
          this.previewColumns.map(col => row[col]).join(',')
      ).join('\n')

      const csvContent = headers + '\n' + rows
      this.downloadCSV(csvContent, 'uploaded_data.csv')
    },

    // 预处理
    async applyPreprocess() {
      this.processing = true

      try {
        this.addLog('info', '开始数据预处理...')

        // 模拟预处理过程
        await new Promise(resolve => setTimeout(resolve, 1500))

        // 这里应该调用后端API进行预处理
        // 暂时使用前端简单处理
        this.processedData = this.uploadedData.map(row => {
          const processed = { ...row }

          // 处理缺失值
          Object.keys(processed).forEach(key => {
            if (processed[key] === null || processed[key] === undefined || processed[key] === '') {
              if (this.preprocess.missing === 'mean') {
                // 计算该列平均值
                const values = this.uploadedData
                    .map(r => parseFloat(r[key]))
                    .filter(v => !isNaN(v))
                processed[key] = values.length > 0 ?
                    (values.reduce((a, b) => a + b, 0) / values.length).toFixed(4) : 0
              } else if (this.preprocess.missing === 'median') {
                // 计算中位数
                const sortedValues = this.uploadedData
                    .map(r => parseFloat(r[key]))
                    .filter(v => !isNaN(v))
                    .sort((a, b) => a - b)
                processed[key] = sortedValues.length > 0 ?
                    sortedValues[Math.floor(sortedValues.length / 2)] : 0
              }
              // 'remove' 选项在行级别处理，这里简化
            }
          })

          return processed
        })

        // 过滤低丰度
        if (this.preprocess.filterLow) {
          const abundanceCols = this.previewColumns.filter(col =>
              col.toLowerCase().includes('abundance') || col.toLowerCase().includes('丰度')
          )

          if (abundanceCols.length > 0) {
            const originalCount = this.processedData.length
            this.processedData = this.processedData.filter(row => {
              for (const col of abundanceCols) {
                const value = parseFloat(row[col])
                if (!isNaN(value) && value < this.preprocess.minAbundance) {
                  return false
                }
              }
              return true
            })
            this.addLog('info', `过滤低丰度数据，移除 ${originalCount - this.processedData.length} 行`)
          }
        }

        this.addLog('success', '数据预处理完成！')
        Message.success('预处理完成！')
      } catch (error) {
        this.addLog('error', `预处理失败: ${error.message}`)
        Message.error('预处理失败')
        console.error(error)
      } finally {
        this.processing = false
      }
    },

    resetPreprocess() {
      this.processedData = [...this.uploadedData]
      this.preprocess = {
        missing: 'mean',
        normalization: 'zscore',
        filterLow: true,
        minAbundance: 0.001,
        removeLowVariance: false
      }
      this.addLog('info', '预处理设置已重置')
      Message.info('预处理设置已重置')
    },

    previewPreprocess() {
      if (this.processedData.length === 0) {
        Message.warning('请先应用预处理')
        return
      }
      this.previewTab = 'processed'
    },

    // 分析方法
    toggleMethod(methodId) {
      const index = this.selectedMethods.indexOf(methodId)
      if (index === -1) {
        this.selectedMethods.push(methodId)
      } else {
        this.selectedMethods.splice(index, 1)
      }
    },

    removeMethod(methodId) {
      const index = this.selectedMethods.indexOf(methodId)
      if (index > -1) {
        this.selectedMethods.splice(index, 1)
      }
    },

    getMethodName(methodId) {
      const method = this.analysisMethods.find(m => m.id === methodId)
      return method ? method.name : methodId
    },

    getMethodIcon(methodId) {
      const method = this.analysisMethods.find(m => m.id === methodId)
      return method ? method.icon : 'el-icon-question'
    },

    // 分析执行
    startAnalysis() {
      if (this.selectedMethods.length === 0) {
        Message.error('请先选择分析方法')
        return
      }

      this.isRunning = true
      this.progress.total = 0
      this.progress.status = ''
      this.progress.methods = {}
      this.startTime = Date.now()
      this.progressLogs = []
      this.runningTime = '00:00:00'

      // 初始化进度
      this.selectedMethods.forEach(method => {
        this.progress.methods[method] = 0
      })

      // 开始计时
      this.startRunningTimer()

      // 添加开始日志
      this.addLog('info', '开始数据分析流程...')
      this.addLog('info', `选择的分析方法: ${this.selectedMethods.map(m => this.getMethodName(m)).join(', ')}`)
      this.addLog('info', `数据统计: ${this.processedData.length} 个样本，${this.processedColumns.length} 个特征`)

      // 进度展示
      this.timer = setInterval(() => {
        this.updateProgress()
      }, 500)

      Message.info('开始分析...')
    },

    updateProgress() {
      if (this.progress.total < 100) {
        const increment = 100 / (this.selectedMethods.length * 20)
        this.progress.total = Math.min(this.progress.total + increment, 100)

        // 更新各个方法的进度
        this.selectedMethods.forEach(method => {
          if (this.progress.methods[method] < 100) {
            this.progress.methods[method] = Math.min(this.progress.methods[method] + 5, 100)
          }
        })

        // 更新进度日志
        this.simulateAnalysisSteps()

        // 更新运行时间
        this.updateRunningTime()

        // 进度完成
        if (this.progress.total >= 100) {
          this.finishAnalysis()
        }
      }
    },

    simulateAnalysisSteps() {
      const progress = this.progress.total

      // 根据当前进度更新日志提示
      this.selectedMethods.forEach((method, index) => {
        const methodProgress = this.progress.methods[method]
        const startThreshold = index * (100 / this.selectedMethods.length)

        if (progress >= startThreshold && progress < startThreshold + 5) {
          if (methodProgress < 5) {
            this.addLog('info', `开始 ${this.getMethodName(method)}...`)
          }
        }

        // 方法完成提示
        if (methodProgress >= 95 && methodProgress < 100) {
          this.addLog('success', `${this.getMethodName(method)} 完成`)
        }
      })
    },

    finishAnalysis() {
      clearInterval(this.timer)
      this.stopRunningTimer()

      this.isRunning = false
      this.progress.total = 100
      this.progress.status = 'success'

      // 确保所有方法都标记为完成
      this.selectedMethods.forEach(method => {
        this.progress.methods[method] = 100
      })

      // 生成结果
      this.generateResults()

      this.addLog('success', '🎉 所有分析完成！')
      this.addLog('info', '正在生成可视化结果...')

      Message.success('分析完成！')

      // 自动跳转到结果页面
      setTimeout(() => {
        this.currentStep = 5
        this.$nextTick(() => {
          this.renderSelectedChart()
        })
      }, 1000)
    },

    pauseAnalysis() {
      try {
        if (this.timer) {
          clearInterval(this.timer)
          this.timer = null
          this.isRunning = false
          this.addLog('warning', '分析已暂停')

          // 使用更稳定的消息提示方式
          setTimeout(() => {
            this.$message({
              type: 'info',
              message: '分析已暂停',
              duration: 2000
            })
          }, 0)
        }
      } catch (error) {
        console.error('暂停分析时出错:', error)
        // 避免使用可能导致覆盖层错误的提示方式
        this.addLog('error', '暂停失败')
      }
    },

    stopAnalysis() {
      // 使用 Promise 避免 MessageBox 的异步问题
      return new Promise((resolve, reject) => {
        try {
          this.$confirm('确定要停止分析吗？当前进度将丢失。', '确认', {
            confirmButtonText: '确定',
            cancelButtonText: '取消',
            type: 'warning'
          }).then(() => {
            if (this.timer) {
              clearInterval(this.timer)
            }
            this.stopRunningTimer()

            this.isRunning = false
            this.progress.total = 0
            this.progress.status = 'exception'
            this.progressLogs = []

            // 重置所有方法状态
            Object.keys(this.progress.methods).forEach(method => {
              this.progress.methods[method] = 0
            })

            this.addLog('error', '分析已停止')

            // 使用延迟的消息提示
            setTimeout(() => {
              this.$message({
                type: 'info',
                message: '分析已停止',
                duration: 2000
              })
            }, 0)

            resolve()
          }).catch(() => {
            reject(new Error('用户取消'))
          })
        } catch (error) {
          console.error('停止分析时出错:', error)
          reject(error)
        }
      })
    },

    restartAnalysis() {
      MessageBox.confirm('确定要重新开始分析吗？当前进度将丢失。', '确认', {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }).then(() => {
        // 停止当前分析
        if (this.timer) {
          clearInterval(this.timer)
        }
        this.stopRunningTimer()

        // 重置所有状态
        this.isRunning = false
        this.progress.total = 0
        this.progress.status = ''
        this.progress.methods = {}
        this.progressLogs = []
        this.analysisResults = []
        this.runningTime = '00:00:00'
        this.selectedVizType = 'diversity'

        // 销毁图表
        this.destroyCharts()

        // 跳回第一步
        this.currentStep = 1

        Message.success('分析流程已重置')
      })
    },

    // 时间处理
    startRunningTimer() {
      this.runningTimer = setInterval(() => {
        this.updateRunningTime()
      }, 1000)
    },

    stopRunningTimer() {
      if (this.runningTimer) {
        clearInterval(this.runningTimer)
        this.runningTimer = null
      }
    },

    updateRunningTime() {
      if (!this.startTime) return

      const elapsed = Math.floor((Date.now() - this.startTime) / 1000)
      const hours = Math.floor(elapsed / 3600)
      const minutes = Math.floor((elapsed % 3600) / 60)
      const seconds = elapsed % 60

      this.runningTime =
          `${hours.toString().padStart(2, '0')}:` +
          `${minutes.toString().padStart(2, '0')}:` +
          `${seconds.toString().padStart(2, '0')}`
    },

    formatTime(date) {
      if (!date) return '--'
      const d = new Date(date)
      return d.toLocaleTimeString('zh-CN', {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
      })
    },

    // 日志管理
    addLog(type, message) {
      const timestamp = new Date().toLocaleTimeString()
      this.progressLogs.unshift({
        type,
        message,
        time: timestamp
      })

      // 限制日志数量
      if (this.progressLogs.length > 50) {
        this.progressLogs = this.progressLogs.slice(0, 50)
      }
    },

    getLogIcon(type) {
      const icons = {
        info: 'el-icon-info',
        success: 'el-icon-success',
        warning: 'el-icon-warning',
        error: 'el-icon-error'
      }
      return icons[type] || 'el-icon-info'
    },

    clearLogs() {
      this.progressLogs = []
      Message.success('日志已清空')
    },

    exportLogs() {
      const logText = this.progressLogs.map(log =>
          `[${log.time}] [${log.type}] ${log.message}`
      ).join('\n')

      const blob = new Blob([logText], { type: 'text/plain;charset=utf-8' })
      const link = document.createElement('a')
      link.href = URL.createObjectURL(blob)
      link.download = `analysis_logs_${new Date().getTime()}.txt`
      link.click()

      Message.success('日志导出成功')
    },

    getMethodStatusType(methodId) {
      const progress = this.progress.methods[methodId] || 0
      if (progress === 100) return 'success'
      if (progress === 0) return 'info'
      return ''
    },

    getMethodStatusText(methodId) {
      const progress = this.progress.methods[methodId] || 0
      if (progress === 100) return '已完成'
      if (progress > 0) return `${progress}%`
      return '等待中'
    },

    getColumnByCandidates(candidates) {
      return candidates.find(column => this.processedColumns.includes(column)) || null
    },

    getSampleIdColumn() {
      return this.getColumnByCandidates(['sample_id', 'sample', 'id'])
    },

    getMicroorganismColumn() {
      return this.getColumnByCandidates(['microorganism', 'microbe', 'taxon', 'species'])
    },

    getGroupColumn() {
      return this.getColumnByCandidates(['group', 'condition', 'cohort', 'class'])
    },

    getAbundanceColumn() {
      return this.getColumnByCandidates(['relative_abundance', 'abundance'])
    },

    toNumeric(value) {
      const parsed = Number(value)
      return Number.isFinite(parsed) ? parsed : 0
    },

    normalizeGroupName(value) {
      const text = String(value || '').trim()
      return text || 'All'
    },

    buildLongFormatRecords() {
      const microorganismColumn = this.getMicroorganismColumn()
      if (!microorganismColumn) return []

      const sampleIdColumn = this.getSampleIdColumn()
      const groupColumn = this.getGroupColumn()
      const abundanceColumn = this.getAbundanceColumn()
      const aggregated = new Map()

      this.processedData.forEach((row, index) => {
        const microorganism = String(row[microorganismColumn] || '').trim()
        if (!microorganism) return

        const sampleId = String(row[sampleIdColumn] || `sample_${index + 1}`).trim()
        const group = this.normalizeGroupName(row[groupColumn])
        const abundance = abundanceColumn ? this.toNumeric(row[abundanceColumn]) : 1
        const key = `${sampleId}||${microorganism}`
        const existing = aggregated.get(key)

        if (existing) {
          existing.abundance += abundance
        } else {
          aggregated.set(key, {
            sampleId,
            group,
            microorganism,
            abundance
          })
        }
      })

      return Array.from(aggregated.values())
    },

    buildSampleProfiles() {
      const records = this.buildLongFormatRecords()
      const sampleMap = new Map()

      records.forEach(record => {
        if (!sampleMap.has(record.sampleId)) {
          sampleMap.set(record.sampleId, {
            sampleId: record.sampleId,
            group: record.group,
            abundances: {}
          })
        }
        sampleMap.get(record.sampleId).abundances[record.microorganism] = record.abundance
      })

      return Array.from(sampleMap.values())
    },

    entropyMetrics(values) {
      const positive = values.filter(value => value > 0)
      const total = positive.reduce((sum, value) => sum + value, 0)
      if (total <= 0 || positive.length === 0) {
        return { shannon: 0, simpson: 0, observed: 0, richness: 0 }
      }

      const proportions = positive.map(value => value / total)
      const shannon = -proportions.reduce((sum, value) => sum + (value * Math.log(value)), 0)
      const simpson = 1 - proportions.reduce((sum, value) => sum + (value * value), 0)
      const observed = positive.length

      return {
        shannon,
        simpson,
        observed,
        richness: observed
      }
    },

    buildDiversitySummary() {
      const profiles = this.buildSampleProfiles()
      const grouped = new Map()

      profiles.forEach(profile => {
        const metrics = this.entropyMetrics(Object.values(profile.abundances))
        if (!grouped.has(profile.group)) {
          grouped.set(profile.group, [])
        }
        grouped.get(profile.group).push(metrics)
      })

      return Array.from(grouped.entries()).map(([group, metricsList]) => {
        const count = metricsList.length || 1
        const sum = metricsList.reduce((accumulator, item) => {
          accumulator.shannon += item.shannon
          accumulator.simpson += item.simpson
          accumulator.observed += item.observed
          accumulator.richness += item.richness
          return accumulator
        }, { shannon: 0, simpson: 0, observed: 0, richness: 0 })

        return {
          group,
          shannon: Number((sum.shannon / count).toFixed(3)),
          simpson: Number((sum.simpson / count).toFixed(3)),
          observed: Number((sum.observed / count).toFixed(2)),
          richness: Number((sum.richness / count).toFixed(2))
        }
      }).sort((left, right) => left.group.localeCompare(right.group))
    },

    buildCompositionSummary(limit = 10) {
      const records = this.buildLongFormatRecords()
      const totals = new Map()

      records.forEach(record => {
        totals.set(record.microorganism, (totals.get(record.microorganism) || 0) + record.abundance)
      })

      const overall = Array.from(totals.values()).reduce((sum, value) => sum + value, 0) || 1
      return Array.from(totals.entries())
        .map(([name, abundance]) => ({
          name,
          abundance,
          proportion: abundance / overall
        }))
        .sort((left, right) => right.abundance - left.abundance)
        .slice(0, limit)
    },

    rankValues(values) {
      const ranked = values.map((value, index) => ({ value, index })).sort((left, right) => left.value - right.value)
      const result = new Array(values.length)
      let cursor = 0

      while (cursor < ranked.length) {
        let next = cursor + 1
        while (next < ranked.length && ranked[next].value === ranked[cursor].value) {
          next += 1
        }
        const averageRank = (cursor + next - 1) / 2 + 1
        for (let position = cursor; position < next; position += 1) {
          result[ranked[position].index] = averageRank
        }
        cursor = next
      }

      return result
    },

    pearsonCorrelation(left, right) {
      if (!left.length || left.length !== right.length) return 0
      const leftMean = left.reduce((sum, value) => sum + value, 0) / left.length
      const rightMean = right.reduce((sum, value) => sum + value, 0) / right.length
      let numerator = 0
      let leftVariance = 0
      let rightVariance = 0

      for (let index = 0; index < left.length; index += 1) {
        const leftDelta = left[index] - leftMean
        const rightDelta = right[index] - rightMean
        numerator += leftDelta * rightDelta
        leftVariance += leftDelta * leftDelta
        rightVariance += rightDelta * rightDelta
      }

      if (leftVariance === 0 || rightVariance === 0) return 0
      return numerator / Math.sqrt(leftVariance * rightVariance)
    },

    spearmanCorrelation(left, right) {
      if (!left.length || left.length !== right.length) return 0
      return this.pearsonCorrelation(this.rankValues(left), this.rankValues(right))
    },

    buildCorrelationSummary(limit = 10) {
      const profiles = this.buildSampleProfiles()
      const composition = this.buildCompositionSummary(limit)
      const microbes = composition.map(item => item.name)
      const heatmapData = []
      const nodes = microbes.map((name, index) => ({
        name,
        value: Number((composition[index]?.proportion || 0).toFixed(4))
      }))
      const links = []

      if (profiles.length === 0 || microbes.length === 0) {
        return { microbes: [], heatmapData: [], nodes: [], links: [] }
      }

      const vectors = microbes.map(name =>
        profiles.map(profile => this.toNumeric(profile.abundances[name]))
      )

      for (let rowIndex = 0; rowIndex < microbes.length; rowIndex += 1) {
        for (let columnIndex = 0; columnIndex < microbes.length; columnIndex += 1) {
          const correlation = rowIndex === columnIndex
            ? 1
            : this.spearmanCorrelation(vectors[rowIndex], vectors[columnIndex])
          const bounded = Number.isFinite(correlation) ? Number(correlation.toFixed(3)) : 0
          heatmapData.push([columnIndex, rowIndex, bounded])

          if (columnIndex > rowIndex && Math.abs(bounded) >= 0.3) {
            links.push({
              source: microbes[rowIndex],
              target: microbes[columnIndex],
              value: bounded
            })
          }
        }
      }

      return { microbes, heatmapData, nodes, links }
    },

    erf(value) {
      const sign = value < 0 ? -1 : 1
      const x = Math.abs(value)
      const a1 = 0.254829592
      const a2 = -0.284496736
      const a3 = 1.421413741
      const a4 = -1.453152027
      const a5 = 1.061405429
      const p = 0.3275911
      const t = 1 / (1 + p * x)
      const y = 1 - (((((a5 * t + a4) * t) + a3) * t + a2) * t + a1) * t * Math.exp(-x * x)
      return sign * y
    },

    normalCdf(value) {
      return 0.5 * (1 + this.erf(value / Math.sqrt(2)))
    },

    mannWhitneyPValue(left, right) {
      const leftValues = left.filter(value => Number.isFinite(value))
      const rightValues = right.filter(value => Number.isFinite(value))
      const n1 = leftValues.length
      const n2 = rightValues.length

      if (n1 < 2 || n2 < 2) return 1

      const combined = leftValues.map(value => ({ value, group: 0 })).concat(
        rightValues.map(value => ({ value, group: 1 }))
      ).sort((a, b) => a.value - b.value)

      let rank = 1
      let index = 0
      let rankSum = 0

      while (index < combined.length) {
        let next = index + 1
        while (next < combined.length && combined[next].value === combined[index].value) {
          next += 1
        }
        const averageRank = (rank + (rank + (next - index) - 1)) / 2
        for (let cursor = index; cursor < next; cursor += 1) {
          if (combined[cursor].group === 0) {
            rankSum += averageRank
          }
        }
        rank += next - index
        index = next
      }

      const u1 = rankSum - (n1 * (n1 + 1)) / 2
      const u2 = n1 * n2 - u1
      const u = Math.min(u1, u2)
      const mean = (n1 * n2) / 2
      const sd = Math.sqrt((n1 * n2 * (n1 + n2 + 1)) / 12)
      if (sd === 0) return 1

      const z = (u - mean + 0.5) / sd
      const pValue = 2 * (1 - this.normalCdf(Math.abs(z)))
      return Math.max(0, Math.min(1, pValue))
    },

    resolveComparisonGroups(groups) {
      const normalizedGroups = [...groups]
      const adIndex = normalizedGroups.findIndex(group => /^ad$/i.test(group) || /alzheimer/i.test(group))
      const controlIndex = normalizedGroups.findIndex(group => /control/i.test(group) || /healthy/i.test(group))

      if (adIndex !== -1 && controlIndex !== -1) {
        return [normalizedGroups[adIndex], normalizedGroups[controlIndex]]
      }

      return normalizedGroups.slice(0, 2)
    },

    buildDifferentialSummary(limit = 50) {
      const profiles = this.buildSampleProfiles()
      const groupedProfiles = profiles.reduce((accumulator, profile) => {
        if (!accumulator[profile.group]) {
          accumulator[profile.group] = []
        }
        accumulator[profile.group].push(profile)
        return accumulator
      }, {})

      const groupNames = this.resolveComparisonGroups(Object.keys(groupedProfiles))
      if (groupNames.length < 2) {
        return { comparison: [], groupA: 'Group A', groupB: 'Group B' }
      }

      const [groupA, groupB] = groupNames
      const profilesA = groupedProfiles[groupA] || []
      const profilesB = groupedProfiles[groupB] || []
      const microbes = new Set()

      profilesA.forEach(profile => Object.keys(profile.abundances).forEach(name => microbes.add(name)))
      profilesB.forEach(profile => Object.keys(profile.abundances).forEach(name => microbes.add(name)))

      const comparison = Array.from(microbes).map(name => {
        const valuesA = profilesA.map(profile => this.toNumeric(profile.abundances[name]))
        const valuesB = profilesB.map(profile => this.toNumeric(profile.abundances[name]))
        const meanA = valuesA.length ? valuesA.reduce((sum, value) => sum + value, 0) / valuesA.length : 0
        const meanB = valuesB.length ? valuesB.reduce((sum, value) => sum + value, 0) / valuesB.length : 0
        const log2fc = Math.log2((meanA + 1e-6) / (meanB + 1e-6))
        const pValue = this.mannWhitneyPValue(valuesA, valuesB)

        return {
          name,
          log2fc: Number(log2fc.toFixed(3)),
          pValue: Number(pValue.toFixed(6)),
          negLog10P: Number((-Math.log10(Math.max(pValue, 1e-12))).toFixed(3)),
          meanA: Number(meanA.toFixed(4)),
          meanB: Number(meanB.toFixed(4))
        }
      })

      comparison.sort((left, right) => {
        if (left.pValue !== right.pValue) return left.pValue - right.pValue
        return Math.abs(right.log2fc) - Math.abs(left.log2fc)
      })

      return {
        comparison: comparison.slice(0, limit),
        groupA,
        groupB
      }
    },

    buildResultPayload(methodId) {
      switch (methodId) {
        case 'diversity':
          return {
            diversity: this.buildDiversitySummary()
          }
        case 'correlation':
          return this.buildCorrelationSummary()
        case 'composition':
          return {
            composition: this.buildCompositionSummary()
          }
        case 'differential':
          return this.buildDifferentialSummary()
        default:
          return { message: 'Analysis completed successfully' }
      }
    },

    generateResults() {
      const methodConfig = {
        diversity: {
          name: '多样性分析',
          method: '基于样本-微生物矩阵的 α 多样性汇总',
          icon: 'el-icon-pie-chart',
          color: '#667eea',
          chartId: 'diversity'
        },
        composition: {
          name: '群落组成分析',
          method: '物种组成结构分析',
          icon: 'el-icon-data-board',
          color: '#f56c6c',
          chartId: 'composition'
        },
        correlation: {
          name: '相关性分析',
          method: 'Spearman相关性网络',
          icon: 'el-icon-connection',
          color: '#e6a23c',
          chartId: 'correlation'
        },
        differential: {
          name: '差异分析',
          method: '组间效应量与显著性联合评估',
          icon: 'el-icon-trend-charts',
          color: '#67c23a',
          chartId: 'differential'
        }
      }

      this.analysisResults = this.selectedMethods.map(methodId => {
        const config = methodConfig[methodId] || {}
        const payload = this.buildResultPayload(methodId)
        const fileSize = new Blob([JSON.stringify(payload)]).size
        const elapsedSeconds = Math.max(1, Math.ceil((Date.now() - this.startTime) / 1000))

        return {
          id: methodId,
          ...config,
          status: 'success',
          time: `${elapsedSeconds}秒`,
          fileSize: `${(fileSize / 1024).toFixed(2)} KB`,
          createdAt: new Date().toISOString(),
          filePath: `/results/${methodId}_${Date.now()}.json`,
          chartId: methodId
        }
      })
    },

    // 图表功能 - 修复图表初始化问题
    async renderSelectedChart() {
      // 等待DOM更新
      await this.$nextTick()

      if (!this.selectedVizType) return

      // 销毁之前的图表
      if (this.charts[this.selectedVizType]) {
        this.charts[this.selectedVizType].dispose()
      }

      // 等待DOM渲染完成
      setTimeout(() => {
        const chartId = `${this.selectedVizType}-chart`
        const chartElement = document.getElementById(chartId)

        if (!chartElement) {
          console.warn(`图表元素 ${chartId} 未找到`)
          return
        }

        try {
          // 动态导入 ECharts
          import('echarts').then(echarts => {
            const chart = echarts.init(chartElement)

            switch (this.selectedVizType) {
              case 'diversity':
                this.renderDiversityChart(chart)
                break
              case 'correlation':
                this.renderCorrelationChart(chart)
                break
              case 'composition':
                this.renderCompositionChart(chart)
                break
              case 'differential':
                this.renderDifferentialChart(chart)
                break
            }

            this.charts[this.selectedVizType] = chart

            // 窗口大小调整时重绘图表
            window.addEventListener('resize', () => {
              chart.resize()
            })
          })
        } catch (error) {
          console.error('图表初始化失败:', error)
          // 如果 ECharts 加载失败，显示备选方案
          this.renderFallbackChart(chartElement)
        }
      }, 300)
    },

    renderFallbackChart(element) {
      element.innerHTML = `
        <div style="padding: 40px; text-align: center; color: #666;">
          <i class="el-icon-picture" style="font-size: 48px; margin-bottom: 20px; color: #ccc;"></i>
          <p>图表加载失败</p>
          <p style="font-size: 12px; margin-top: 10px;">请刷新页面或尝试其他浏览器</p>
        </div>
      `
    },

    renderDiversityChart(chart) {
      const diversity = this.buildDiversitySummary()
      const groups = diversity.map(item => item.group)
      const option = {
        title: {
          text: 'α多样性指数对比',
          left: 'center'
        },
        tooltip: {
          trigger: 'axis'
        },
        legend: {
          data: ['Shannon', 'Simpson', 'Observed'],
          top: '10%'
        },
        xAxis: {
          type: 'category',
          data: groups,
          axisLabel: {
            rotate: 45
          }
        },
        yAxis: {
          type: 'value',
          name: '多样性指数'
        },
        series: [
          {
            name: 'Shannon',
            type: 'bar',
            data: diversity.map(item => item.shannon),
            itemStyle: {
              color: '#5470c6'
            }
          },
          {
            name: 'Simpson',
            type: 'bar',
            data: diversity.map(item => item.simpson),
            itemStyle: {
              color: '#91cc75'
            }
          },
          {
            name: 'Observed',
            type: 'bar',
            data: diversity.map(item => item.observed),
            itemStyle: {
              color: '#fac858'
            }
          }
        ]
      }

      chart.setOption(option)
    },

    renderCorrelationChart(chart) {
      const { microbes, heatmapData } = this.buildCorrelationSummary()

      const option = {
        title: {
          text: '微生物相关性热图',
          left: 'center'
        },
        tooltip: {
          position: 'top',
          formatter: (params) => {
            const xIndex = params.value[0]
            const yIndex = params.value[1]
            const value = params.value[2]
            return `${microbes[yIndex]} ↔ ${microbes[xIndex]}<br/>相关性: ${value.toFixed(3)}`
          }
        },
        grid: {
          height: '70%',
          top: '15%'
        },
        xAxis: {
          type: 'category',
          data: microbes,
          splitArea: {
            show: true
          },
          axisLabel: {
            rotate: 45
          }
        },
        yAxis: {
          type: 'category',
          data: microbes,
          splitArea: {
            show: true
          }
        },
        visualMap: {
          min: -1,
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
          name: '相关性',
          type: 'heatmap',
          data: heatmapData,
          label: {
            show: true,
            formatter: (params) => {
              return params.value[2].toFixed(2)
            }
          },
          emphasis: {
            itemStyle: {
              shadowBlur: 10,
              shadowColor: 'rgba(0, 0, 0, 0.5)'
            }
          }
        }]
      }

      chart.setOption(option)
    },

    renderCompositionChart(chart) {
      const composition = this.buildCompositionSummary()
      const option = {
        title: {
          text: 'Top 10 微生物组成',
          left: 'center'
        },
        tooltip: {
          trigger: 'item',
          formatter: '{a} <br/>{b}: {c} ({d}%)'
        },
        legend: {
          orient: 'vertical',
          left: 'left',
          top: 'center'
        },
        series: [
          {
            name: '组成比例',
            type: 'pie',
            radius: ['40%', '70%'],
            avoidLabelOverlap: false,
            itemStyle: {
              borderRadius: 10,
              borderColor: '#fff',
              borderWidth: 2
            },
            label: {
              show: false,
              position: 'center'
            },
            emphasis: {
              label: {
                show: true,
                fontSize: '16',
                fontWeight: 'bold'
              }
            },
            labelLine: {
              show: false
            },
            data: composition.map(item => ({
              value: Number((item.proportion * 100).toFixed(2)),
              name: item.name
            }))
          }
        ]
      }

      chart.setOption(option)
    },

    renderDifferentialChart(chart) {
      const differential = this.buildDifferentialSummary()
      const data = differential.comparison.map(item => ({
        name: item.name,
        value: [item.log2fc, item.negLog10P]
      }))

      const option = {
        title: {
          text: `${differential.groupA} vs ${differential.groupB} 差异物种火山图`,
          left: 'center'
        },
        tooltip: {
          formatter: (params) => {
            return `${params.data.name}<br/>log2FC: ${params.value[0]}<br/>-log10(p): ${params.value[1].toFixed(2)}`
          }
        },
        grid: {
          left: '3%',
          right: '7%',
          bottom: '10%',
          containLabel: true
        },
        xAxis: {
          type: 'value',
          name: 'log2(Fold Change)',
          splitLine: {
            show: true
          }
        },
        yAxis: {
          type: 'value',
          name: '-log10(p-value)',
          splitLine: {
            show: true
          }
        },
        visualMap: {
          show: false,
          dimension: 1,
          pieces: [
            { gte: 1.3, lte: 10, color: '#d62728' },
            { gt: 0, lt: 1.3, color: '#2ca02c' }
          ]
        },
        series: [
          {
            name: '差异物种',
            type: 'scatter',
            symbolSize: 10,
            data: data,
            markLine: {
              silent: true,
              lineStyle: {
                color: '#999',
                type: 'dashed'
              },
              data: [
                { xAxis: -1 },
                { xAxis: 1 },
                { yAxis: 1.3 }
              ]
            }
          }
        ]
      }

      chart.setOption(option)
    },

    // 图表操作
    async saveChartAsImage(chartType) {
      try {
        const chart = this.charts[chartType]
        if (!chart) {
          // 如果图表未初始化，先初始化
          await this.renderSelectedChart()
          // 等待图表渲染
          await new Promise(resolve => setTimeout(resolve, 500))
        }

        const currentChart = this.charts[chartType]
        if (!currentChart) {
          Message.error('图表未初始化，无法保存')
          return
        }

        // 获取图表图片
        const imageData = currentChart.getDataURL({
          type: 'png',
          pixelRatio: 2,
          backgroundColor: '#fff'
        })

        // 创建下载链接
        const link = document.createElement('a')
        link.href = imageData
        link.download = `${chartType}_chart_${new Date().getTime()}.png`
        document.body.appendChild(link)
        link.click()
        document.body.removeChild(link)

        Message.success('图表图片保存成功！')
      } catch (error) {
        console.error('保存图表失败:', error)
        Message.error('保存图表失败，请稍后重试')
      }
    },

    exportVisualization() {
      if (!this.selectedVizType) {
        Message.warning('请先选择要导出的图表类型')
        return
      }

      this.saveChartAsImage(this.selectedVizType)
    },

    showFullscreen(chartType) {
      const chart = this.charts[chartType]
      if (!chart) {
        Message.error('图表未初始化')
        return
      }

      // 获取当前图表的配置
      const option = chart.getOption()

      // 创建全屏容器
      const fullscreenDiv = document.createElement('div')
      fullscreenDiv.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        width: 100vw;
        height: 100vh;
        background: white;
        z-index: 9999;
        padding: 20px;
        box-sizing: border-box;
      `

      // 添加标题和关闭按钮
      const header = document.createElement('div')
      header.style.cssText = `
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 20px;
        padding-bottom: 10px;
        border-bottom: 1px solid #eee;
      `

      const titleEl = document.createElement('h2')
      titleEl.textContent = `${this.getMethodName(chartType)} 图表`
      titleEl.style.margin = '0'

      const closeBtn = document.createElement('button')
      closeBtn.innerHTML = '✕'
      closeBtn.style.cssText = `
        background: none;
        border: none;
        font-size: 24px;
        cursor: pointer;
        color: #666;
        padding: 0;
        width: 40px;
        height: 40px;
        line-height: 40px;
        text-align: center;
      `
      closeBtn.onclick = () => {
        document.body.removeChild(fullscreenDiv)
        if (fullscreenChart) {
          fullscreenChart.dispose()
        }
      }

      header.appendChild(titleEl)
      header.appendChild(closeBtn)

      // 创建图表容器
      const chartDiv = document.createElement('div')
      chartDiv.style.cssText = `
        width: 100%;
        height: calc(100vh - 100px);
      `

      fullscreenDiv.appendChild(header)
      fullscreenDiv.appendChild(chartDiv)
      document.body.appendChild(fullscreenDiv)

      // 初始化全屏图表
      let fullscreenChart = null
      setTimeout(() => {
        import('echarts').then(echarts => {
          fullscreenChart = echarts.init(chartDiv)
          fullscreenChart.setOption(option)

          // 添加窗口大小调整监听
          const resizeHandler = () => fullscreenChart.resize()
          window.addEventListener('resize', resizeHandler)

          // 清理函数
          closeBtn.onclick = () => {
            window.removeEventListener('resize', resizeHandler)
            document.body.removeChild(fullscreenDiv)
            if (fullscreenChart) {
              fullscreenChart.dispose()
            }
          }
        })
      }, 100)
    },

    // 销毁图表
    destroyChart(chartType) {
      if (this.charts[chartType]) {
        this.charts[chartType].dispose()
        delete this.charts[chartType]
      }
    },

    destroyCharts() {
      Object.keys(this.charts).forEach(chartType => {
        this.destroyChart(chartType)
      })
      this.charts = {}
    },

    // 结果操作 - 修复下载和查看功能
    async viewResultDetail(row) {
      this.selectedResult = row
      this.showResultDialog = true

      // 等待对话框打开后初始化详情图表
      this.$nextTick(() => {
        setTimeout(() => {
          this.initDetailChart(row.id)
        }, 300)
      })
    },

    async initDetailChart(chartType) {
      await import('echarts').then(echarts => {
        let chartElement = null
        let option = null

        switch (chartType) {
          case 'diversity':
            chartElement = this.$refs.diversityDetailChart
            option = this.getDiversityDetailOption()
            break
          case 'correlation':
            chartElement = this.$refs.correlationDetailChart
            option = this.getCorrelationDetailOption()
            break
          case 'composition':
            chartElement = this.$refs.compositionDetailChart
            option = this.getCompositionDetailOption()
            break
          case 'differential':
            chartElement = this.$refs.differentialDetailChart
            option = this.getDifferentialDetailOption()
            break
        }

        if (chartElement && option) {
          // 销毁之前的图表
          if (this.detailCharts[chartType]) {
            this.detailCharts[chartType].dispose()
          }

          const chart = echarts.init(chartElement)
          chart.setOption(option)
          this.detailCharts[chartType] = chart
        }
      })
    },

    getDiversityDetailOption() {
      const diversity = this.buildDiversitySummary()
      return {
        title: {
          text: '多样性指数详细对比',
          left: 'center'
        },
        tooltip: {
          trigger: 'axis'
        },
        legend: {
          data: ['Shannon', 'Simpson', 'Observed'],
          top: '10%'
        },
        xAxis: {
          type: 'category',
          data: diversity.map(item => item.group)
        },
        yAxis: {
          type: 'value',
          name: '指数值'
        },
        series: [
          {
            name: 'Shannon',
            type: 'line',
            data: diversity.map(item => item.shannon),
            smooth: true,
            lineStyle: {
              width: 3
            }
          },
          {
            name: 'Simpson',
            type: 'line',
            data: diversity.map(item => item.simpson),
            smooth: true,
            lineStyle: {
              width: 3
            }
          },
          {
            name: 'Observed',
            type: 'line',
            data: diversity.map(item => item.observed),
            smooth: true,
            lineStyle: {
              width: 3
            }
          }
        ]
      }
    },

    getCorrelationDetailOption() {
      const { nodes, links } = this.buildCorrelationSummary()
      return {
        title: {
          text: '物种相关性网络',
          left: 'center'
        },
        series: [{
          type: 'graph',
          layout: 'force',
          symbolSize: 30,
          roam: true,
          label: {
            show: true
          },
          force: {
            repulsion: 100,
            edgeLength: 100
          },
          data: nodes.map(node => ({
            ...node,
            symbolSize: Math.max(22, Number((node.value * 120).toFixed(0)))
          })),
          links: links.map(link => ({
            ...link,
            lineStyle: {
              width: Math.max(1.5, Math.abs(link.value) * 4),
              color: link.value >= 0 ? '#d62728' : '#2ca02c',
              opacity: 0.9,
              curveness: 0.1
            }
          })),
          lineStyle: {
            opacity: 0.9,
            width: 2,
            curveness: 0.1
          }
        }]
      }
    },

    getCompositionDetailOption() {
      const composition = this.buildCompositionSummary()
      return {
        title: {
          text: '群落组成详细分布',
          left: 'center'
        },
        tooltip: {
          trigger: 'item',
          formatter: '{a} <br/>{b}: {c} ({d}%)'
        },
        series: [{
          name: '组成比例',
          type: 'pie',
          radius: ['30%', '60%'],
          center: ['50%', '50%'],
          roseType: 'area',
          data: composition.map(item => ({
            value: Number((item.proportion * 100).toFixed(2)),
            name: item.name
          }))
        }]
      }
    },

    getDifferentialDetailOption() {
      const differential = this.buildDifferentialSummary(12)
      return {
        title: {
          text: `${differential.groupA} vs ${differential.groupB} 差异物种详细分析`,
          left: 'center'
        },
        xAxis: {
          type: 'category',
          data: differential.comparison.map(item => item.name)
        },
        yAxis: {
          type: 'value',
          name: 'log2(Fold Change)'
        },
        series: [{
          type: 'bar',
          data: differential.comparison.map(item => item.log2fc),
          itemStyle: {
            color: function(params) {
              return params.value > 0 ? '#d62728' : '#2ca02c'
            }
          },
          label: {
            show: true,
            position: 'top',
            formatter: '{c}'
          }
        }]
      }
    },

    async downloadResultFile(row) {
      Message.info(`开始下载 ${row.name} 结果文件...`)

      try {
        // 模拟生成分析结果文件
        const resultData = {
          analysisName: row.name,
          analysisMethod: row.method,
          executionTime: row.time,
          timestamp: new Date().toISOString(),
          dataSummary: {
            samples: this.processedData.length,
            features: this.processedColumns.length,
            groups: [...new Set(this.processedData.map(d => d.group))].length
          },
          results: this.generateResultData(row.id)
        }

        const resultStr = JSON.stringify(resultData, null, 2)
        const blob = new Blob([resultStr], { type: 'application/json' })
        const url = URL.createObjectURL(blob)

        const link = document.createElement('a')
        link.href = url
        link.download = `${row.name}_${new Date().getTime()}.json`
        link.click()

        // 清理 URL
        setTimeout(() => URL.revokeObjectURL(url), 100)

        Message.success(`${row.name} 文件下载完成`)
      } catch (error) {
        console.error('下载失败:', error)
        Message.error('下载失败，请稍后重试')
      }
    },

    generateResultData(methodId) {
      switch (methodId) {
        case 'diversity':
          return {
            alphaDiversity: this.buildDiversitySummary()
          }
        case 'correlation':
          return this.buildCorrelationSummary()
        case 'composition':
          return {
            topSpecies: this.buildCompositionSummary()
          }
        case 'differential':
          return this.buildDifferentialSummary()
        default:
          return { message: 'Analysis completed successfully' }
      }
    },

    handleResultCommand(command, row) {
      switch (command) {
        case 'saveChart':
          if (row.chartId) {
            this.saveChartAsImage(row.chartId)
          } else {
            Message.info('该结果没有可视化图表')
          }
          break
        case 'share':
          this.shareResult(row)
          break
        case 'delete':
          this.deleteResult(row)
          break
      }
    },

    shareResult(row) {
      const shareData = {
        title: `MLGutDB分析结果 - ${row.name}`,
        text: '查看我的微生物数据分析结果',
        url: window.location.href + `?result=${row.id}`
      }

      if (navigator.share && navigator.canShare && navigator.canShare(shareData)) {
        navigator.share(shareData)
            .then(() => Message.success('分享成功'))
            .catch(err => {
              console.error('分享失败:', err)
              this.copyShareLink(shareData.url)
            })
      } else {
        this.copyShareLink(shareData.url)
      }
    },

    copyShareLink(link) {
      navigator.clipboard.writeText(link)
          .then(() => Message.success('分享链接已复制到剪贴板'))
          .catch(err => {
            console.error('复制失败:', err)
            Message.error('复制失败，请手动复制链接')
          })
    },

    deleteResult(row) {
      MessageBox.confirm(`确定要删除 "${row.name}" 的结果吗？`, '确认删除', {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning'
      }).then(() => {
        const index = this.analysisResults.findIndex(r => r.id === row.id)
        if (index !== -1) {
          this.analysisResults.splice(index, 1)

          // 如果删除的是当前显示的图表类型，更新显示
          if (row.id === this.selectedVizType) {
            this.selectedVizType = this.analysisResults.length > 0 ? this.analysisResults[0].id : ''
          }

          Message.success('结果已删除')
        }
      })
    },

    exportAllResults() {
      const resultsData = {
        analysisConfig: {
          methods: this.selectedMethods,
          preprocessing: this.preprocess,
          data: {
            samples: this.processedData.length,
            features: this.processedColumns.length,
            uploadedFile: this.uploadedFile?.name
          }
        },
        results: this.analysisResults.map(r => ({
          id: r.id,
          name: r.name,
          method: r.method,
          status: r.status,
          time: r.time,
          fileSize: r.fileSize
        })),
        summary: {
          analysisDate: new Date().toISOString(),
          runningTime: this.runningTime,
          totalMethods: this.selectedMethods.length
        }
      }

      const dataStr = JSON.stringify(resultsData, null, 2)
      const dataUri = 'data:application/json;charset=utf-8,' + encodeURIComponent(dataStr)

      const link = document.createElement('a')
      link.href = dataUri
      link.download = `analysis_results_${new Date().getTime()}.json`
      link.click()

      Message.success('所有结果导出成功！')
    },

    generateReport() {
      MessageBox.prompt('请输入报告名称', '生成分析报告', {
        confirmButtonText: '生成',
        cancelButtonText: '取消',
        inputPattern: /.+/,
        inputErrorMessage: '报告名称不能为空'
      }).then(({ value }) => {
        Message.info(`正在生成 "${value}" 报告...`)

        // 模拟报告生成过程
        setTimeout(() => {
          const reportData = {
            title: value,
            date: new Date().toLocaleDateString(),
            methods: this.selectedMethods.map(m => this.getMethodName(m)),
            results: this.analysisResults.length,
            summary: '分析报告生成完成'
          }

          const reportStr = JSON.stringify(reportData, null, 2)
          const blob = new Blob([reportStr], { type: 'application/json' })
          const url = URL.createObjectURL(blob)

          const link = document.createElement('a')
          link.href = url
          link.download = `${value}_${new Date().getTime()}.json`
          link.click()

          Message.success(`分析报告 "${value}" 生成完成！`)
        }, 2000)
      })
    },

    sendResults() {
      MessageBox.prompt('请输入邮箱地址', '发送分析结果', {
        confirmButtonText: '发送',
        cancelButtonText: '取消',
        inputPattern: /^[^\s@]+@[^\s@]+\.[^\s@]+$/,
        inputErrorMessage: '请输入有效的邮箱地址'
      }).then(({ value }) => {
        Message.info(`正在发送结果到 ${value}...`)

        // 模拟发送过程
        setTimeout(() => {
          Message.success(`结果已发送到 ${value}`)
        }, 1500)
      })
    },

    saveTemplate() {
      const template = {
        name: `分析模板_${new Date().getTime()}`,
        preprocessing: this.preprocess,
        selectedMethods: this.selectedMethods,
        created: new Date().toISOString(),
        dataFormat: '按照示例模板格式'
      }

      // 保存到localStorage
      const templates = JSON.parse(localStorage.getItem('analysisTemplates') || '[]')
      templates.push(template)
      localStorage.setItem('analysisTemplates', JSON.stringify(templates))

      Message.success('分析模板保存成功！')
    },

    saveAnalysis() {
      const analysis = {
        id: new Date().getTime(),
        name: `分析_${new Date().toLocaleDateString()}`,
        methods: this.selectedMethods,
        sampleCount: this.processedData.length,
        featureCount: this.processedColumns.length,
        progress: this.progress.total,
        status: 'completed',
        createdAt: new Date().toISOString()
      }

      // 保存到localStorage
      const history = JSON.parse(localStorage.getItem('analysisHistory') || '[]')
      history.unshift(analysis)
      localStorage.setItem('analysisHistory', JSON.stringify(history.slice(0, 50)))

      Message.success('分析已保存到历史记录')
    },

    shareResults() {
      const shareData = {
        title: 'MLGutDB微生物分析结果',
        text: `我刚刚完成了微生物数据分析，共分析了${this.processedData.length}个样本`,
        url: window.location.href
      }

      if (navigator.share && navigator.canShare(shareData)) {
        navigator.share(shareData)
            .then(() => Message.success('分享成功'))
            .catch(err => {
              console.error('分享失败:', err)
              this.copyShareLink(window.location.href)
            })
      } else {
        this.copyShareLink(window.location.href)
      }
    },

    completeAnalysis() {
      Message.success('分析流程完成！')

      // 保存分析历史
      this.saveAnalysis()

      // 可以跳转到其他页面或关闭
    }
  },

  mounted() {
    // 如果已经有结果，初始化图表
    if (this.currentStep === 5 && this.selectedVizType) {
      this.$nextTick(() => {
        this.renderSelectedChart()
      })
    }
  },

  beforeUnmount() {
    // 清理计时器
    if (this.timer) {
      clearInterval(this.timer)
    }
    if (this.runningTimer) {
      clearInterval(this.runningTimer)
    }

    // 销毁图表
    this.destroyCharts()

    // 销毁详情图表
    Object.values(this.detailCharts).forEach(chart => {
      if (chart && chart.dispose) {
        chart.dispose()
      }
    })

    // 移除事件监听
    window.removeEventListener('resize', () => {
      Object.values(this.charts).forEach(chart => {
        if (chart && chart.resize) {
          chart.resize()
        }
      })
    })
  }
}
</script>



<style scoped>
.custom-analysis {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
}

/* 结果详情对话框样式 */
.result-dialog .el-dialog__body {
  padding: 20px;
}

.dialog-content {
  max-height: 70vh;
  overflow-y: auto;
}

.result-detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding-bottom: 15px;
  border-bottom: 1px solid #e8e8e8;
}

.result-basic-info {
  display: flex;
  align-items: center;
  gap: 15px;
  flex-wrap: wrap;
}

.result-meta {
  color: #666;
  font-size: 0.9rem;
  background: #f5f5f5;
  padding: 4px 10px;
  border-radius: 4px;
}

.result-content {
  margin-top: 20px;
}

.detail-chart {
  margin: 20px 0;
  border: 1px solid #e8e8e8;
  border-radius: 8px;
  background: #fafafa;
}

.detail-table {
  margin-top: 20px;
}

/* 图表容器样式 */
.chart-wrapper {
  background: #fafafa;
  border-radius: 8px;
  border: 1px solid #e8e8e8;
  margin-bottom: 20px;
  overflow: hidden;
  transition: all 0.3s ease;
}

.chart-wrapper:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.chart-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 15px 20px;
  background: white;
  border-bottom: 1px solid #e8e8e8;
}

.chart-header h6 {
  margin: 0;
  color: #333;
  font-size: 1rem;
}

.chart-tools {
  display: flex;
  gap: 8px;
}

.chart-content {
  padding: 20px;
  background: white;
  min-height: 400px;
}

.empty-viz {
  height: 400px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #fafafa;
  border-radius: 8px;
  border: 2px dashed #e8e8e8;
}

.empty-content {
  text-align: center;
  color: #999;
}

.empty-content i {
  font-size: 3rem;
  margin-bottom: 15px;
  color: #ccc;
}

/* 响应式调整 */
@media (max-width: 768px) {
  .result-detail-header {
    flex-direction: column;
    align-items: stretch;
    gap: 15px;
  }

  .result-basic-info {
    justify-content: center;
  }

  .chart-header {
    flex-direction: column;
    align-items: stretch;
    gap: 10px;
  }

  .chart-tools {
    justify-content: center;
  }
}

.analysis-header {
  text-align: center;
  margin-bottom: 30px;
}

.analysis-header h2 {
  color: #2c3e50;
  margin-bottom: 10px;
  font-size: 1.8rem;
}

.analysis-header p {
  color: #666;
  font-size: 1rem;
}

.analysis-boundary-alert {
  margin-bottom: 24px;
}

.analysis-steps {
  margin-bottom: 40px;
}

.step-content {
  min-height: 500px;
  margin-bottom: 30px;
  background: #fff;
  border-radius: 12px;
  padding: 30px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
}

/* 步骤1样式 */
.step-1 .upload-section {
  text-align: center;
  margin-bottom: 30px;
}

.upload-area {
  border: 2px dashed #409eff;
  border-radius: 12px;
  padding: 60px 20px;
  margin-bottom: 20px;
  cursor: pointer;
  transition: all 0.3s ease;
  background: linear-gradient(135deg, #f5f7fa 0%, #f0f7ff 100%);
  position: relative;
}

.upload-area:hover {
  border-color: #1890ff;
  background: linear-gradient(135deg, #e6f7ff 0%, #d9ecff 100%);
  transform: translateY(-2px);
  box-shadow: 0 8px 25px rgba(24, 144, 255, 0.15);
}

.upload-area i {
  font-size: 3.5rem;
  color: #409eff;
  margin-bottom: 15px;
}

.upload-area p {
  color: #333;
  margin: 5px 0;
  font-size: 1.1rem;
}

.upload-hint {
  font-size: 0.95rem;
  color: #999;
}

.upload-actions {
  display: flex;
  justify-content: center;
  gap: 15px;
  margin-top: 20px;
  flex-wrap: wrap;
}

/* 格式指南 */
.format-guide {
  margin-top: 30px;
  border: 1px solid #e9ecef;
  border-radius: 12px;
  overflow: hidden;
}

.guide-header {
  background: #f8f9fa;
  padding: 15px 20px;
  border-bottom: 1px solid #e9ecef;
  cursor: pointer;
  transition: background-color 0.3s;
}

.guide-header:hover {
  background: #f1f3f4;
}

.guide-header h4 {
  color: #2c3e50;
  margin: 0;
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 1.1rem;
}

.guide-content {
  background: #fff;
  padding: 20px;
}

.format-example {
  background: white;
}

.format-table-wrapper {
  margin: 15px 0;
  overflow-x: auto;
  border-radius: 8px;
  border: 1px solid #dee2e6;
}

.format-table {
  width: 100%;
  border-collapse: collapse;
  font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
  font-size: 0.9rem;
}

.format-table thead {
  background: #f8f9fa;
}

.format-table th {
  padding: 12px 8px;
  border-bottom: 2px solid #dee2e6;
  text-align: left;
  color: #495057;
  font-weight: 600;
  white-space: nowrap;
}

.format-table td {
  padding: 10px 8px;
  border-bottom: 1px solid #e9ecef;
  color: #6c757d;
}

.format-table tbody tr:hover {
  background: #f8f9fa;
}

.format-notes {
  margin-top: 25px;
}

.notes-columns {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 30px;
  margin-bottom: 25px;
}

.notes-columns .column h5 {
  color: #495057;
  margin-bottom: 12px;
  font-size: 1rem;
}

.notes-columns ul {
  list-style: none;
  padding: 0;
  margin: 0;
}

.notes-columns li {
  padding: 8px 0;
  border-bottom: 1px dashed #e9ecef;
  color: #6c757d;
  font-size: 0.95rem;
}

.notes-columns li:last-child {
  border-bottom: none;
}

.format-tips {
  background: #e3f2fd;
  padding: 20px;
  border-radius: 8px;
  border-left: 4px solid #2196f3;
}

.format-tips p {
  margin: 6px 0;
  color: #1976d2;
  font-size: 0.95rem;
}

.format-tips strong {
  color: #0d47a1;
}

/* 文件预览 */
.file-preview {
  margin-top: 30px;
  padding: 25px;
  background: #f8f9fa;
  border-radius: 12px;
  border: 1px solid #e9ecef;
}

.file-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  flex-wrap: wrap;
  gap: 15px;
}

.file-info-left {
  display: flex;
  align-items: center;
  gap: 15px;
  flex-wrap: wrap;
}

.file-info-right {
  display: flex;
  gap: 10px;
}

.file-size, .file-rows {
  color: #666;
  font-size: 0.9rem;
  background: #fff;
  padding: 4px 10px;
  border-radius: 4px;
  border: 1px solid #dee2e6;
}

.data-preview {
  margin-top: 20px;
}

.data-preview h4 {
  color: #333;
  margin-bottom: 15px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.table-wrapper {
  border-radius: 8px;
  overflow: hidden;
  border: 1px solid #e9ecef;
  background: white;
}

.preview-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 15px;
  padding-top: 15px;
  border-top: 1px solid #e9ecef;
}

.preview-info {
  color: #999;
  font-size: 0.9rem;
}

.number-cell {
  font-family: 'Consolas', monospace;
  color: #1890ff;
}

.validation-result {
  margin-top: 20px;
}

.validation-alert {
  padding: 15px;
  border-radius: 8px;
  border: 1px solid transparent;
}

.validation-alert.success {
  background: #d4edda;
  border-color: #c3e6cb;
  color: #155724;
}

.validation-alert.warning {
  background: #fff3cd;
  border-color: #ffeaa7;
  color: #856404;
}

.validation-alert.error {
  background: #f8d7da;
  border-color: #f5c6cb;
  color: #721c24;
}

.alert-content {
  display: flex;
  align-items: flex-start;
  gap: 12px;
}

.alert-content i {
  font-size: 1.2rem;
  margin-top: 2px;
}

.alert-details {
  font-size: 0.9rem;
  margin-top: 5px;
  color: inherit;
  opacity: 0.9;
}

/* 步骤2样式 */
.preprocess-section {
  background: #f8f9fa;
  padding: 25px;
  border-radius: 12px;
  margin-bottom: 30px;
  border: 1px solid #e9ecef;
}

.preprocess-section h4 {
  color: #2c3e50;
  margin-bottom: 25px;
  display: flex;
  align-items: center;
  gap: 10px;
}

.preprocess-options {
  margin-bottom: 25px;
}

.filter-options {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.process-actions {
  display: flex;
  gap: 15px;
  margin-top: 25px;
}

.preview-section {
  background: #f8f9fa;
  padding: 25px;
  border-radius: 12px;
  border: 1px solid #e9ecef;
}

.preview-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  flex-wrap: wrap;
  gap: 15px;
}

.preview-header h4 {
  color: #2c3e50;
  margin: 0;
  display: flex;
  align-items: center;
  gap: 10px;
}

.stats-summary {
  display: flex;
  align-items: center;
  gap: 10px;
}

.data-tabs {
  margin-bottom: 20px;
}

.summary-stats {
  display: flex;
  gap: 25px;
  flex-wrap: wrap;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 8px;
  background: white;
  padding: 8px 16px;
  border-radius: 6px;
  border: 1px solid #e9ecef;
}

.stat-label {
  color: #666;
  font-size: 0.9rem;
}

.stat-value {
  color: #333;
  font-weight: 600;
  font-size: 1.1rem;
}

/* 步骤3样式 */
.methods-section {
  background: #f8f9fa;
  padding: 25px;
  border-radius: 12px;
  border: 1px solid #e9ecef;
}

.methods-section h4 {
  color: #2c3e50;
  margin-bottom: 15px;
  display: flex;
  align-items: center;
  gap: 10px;
}

.methods-intro {
  color: #666;
  margin-bottom: 25px;
  font-size: 0.95rem;
}

.method-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 20px;
  margin-bottom: 30px;
}

.method-card {
  background: white;
  border: 2px solid #e9ecef;
  border-radius: 12px;
  padding: 20px;
  cursor: pointer;
  transition: all 0.3s ease;
  position: relative;
  overflow: hidden;
}

.method-card:hover {
  border-color: #409eff;
  transform: translateY(-3px);
  box-shadow: 0 8px 25px rgba(64, 158, 255, 0.1);
}

.method-card.selected {
  border-color: #409eff;
  background: linear-gradient(135deg, #f0f7ff 0%, #e6f7ff 100%);
}

.card-check {
  position: absolute;
  top: 10px;
  right: 10px;
  width: 24px;
  height: 24px;
  background: #409eff;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 0.8rem;
  opacity: 0;
  transform: scale(0);
  transition: all 0.3s ease;
}

.method-card.selected .card-check {
  opacity: 1;
  transform: scale(1);
}

.method-icon {
  width: 60px;
  height: 60px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 1.8rem;
  margin-bottom: 15px;
}

.method-info h5 {
  margin: 0 0 8px 0;
  color: #2c3e50;
  font-size: 1.1rem;
}

.method-info p {
  margin: 0 0 12px 0;
  color: #666;
  font-size: 0.9rem;
  line-height: 1.4;
}

.method-tags {
  display: flex;
  gap: 8px;
}

.selected-info {
  background: white;
  padding: 20px;
  border-radius: 8px;
  border: 1px solid #e9ecef;
  margin-top: 20px;
}

.selected-summary {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 15px;
  color: #1890ff;
  font-weight: 500;
}

.selected-summary i {
  font-size: 1.2rem;
}

.selected-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.empty-selection {
  text-align: center;
  padding: 40px 20px;
  color: #999;
}

.empty-selection i {
  font-size: 3rem;
  margin-bottom: 15px;
  color: #ccc;
}

/* 步骤4样式 */
.progress-section {
  background: #f8f9fa;
  padding: 25px;
  border-radius: 12px;
  border: 1px solid #e9ecef;
}

.progress-section h4 {
  color: #2c3e50;
  margin-bottom: 25px;
  display: flex;
  align-items: center;
  gap: 10px;
}

.progress-main {
  margin-bottom: 30px;
}

.progress-bar-wrapper {
  position: relative;
  margin-bottom: 20px;
}

.progress-text {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  color: #666;
  font-weight: 500;
  font-size: 0.95rem;
}

.progress-info {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 15px;
}

.info-item {
  display: flex;
  align-items: center;
  gap: 10px;
  background: white;
  padding: 12px 16px;
  border-radius: 8px;
  border: 1px solid #e9ecef;
}

.info-item i {
  color: #409eff;
}

.info-item span {
  color: #666;
  font-size: 0.9rem;
}

.method-progress {
  margin: 30px 0;
  padding: 20px;
  background: white;
  border-radius: 8px;
  border: 1px solid #e9ecef;
}

.method-progress h5 {
  color: #495057;
  margin-bottom: 15px;
  font-size: 1rem;
}

.method-item {
  display: grid;
  grid-template-columns: 200px 1fr 100px;
  gap: 15px;
  align-items: center;
  margin-bottom: 12px;
  padding: 10px;
  border-radius: 6px;
  background: #fafafa;
}

.method-item:last-child {
  margin-bottom: 0;
}

.method-name {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #333;
  font-weight: 500;
}

.method-progress-bar {
  flex: 1;
}

.progress-logs {
  margin: 30px 0;
  background: white;
  border-radius: 8px;
  border: 1px solid #e9ecef;
  overflow: hidden;
}

.logs-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 15px 20px;
  background: #f8f9fa;
  border-bottom: 1px solid #e9ecef;
}

.logs-header h5 {
  margin: 0;
  color: #495057;
  display: flex;
  align-items: center;
  gap: 8px;
}

.logs-actions {
  display: flex;
  gap: 8px;
}

.logs-content {
  max-height: 200px;
  overflow-y: auto;
  padding: 15px;
}

.log-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px;
  margin-bottom: 8px;
  border-radius: 6px;
  background: #fafafa;
  border-left: 4px solid transparent;
}

.log-item.info {
  border-left-color: #1890ff;
  background: #e6f7ff;
}

.log-item.success {
  border-left-color: #52c41a;
  background: #f6ffed;
}

.log-item.warning {
  border-left-color: #faad14;
  background: #fffbe6;
}

.log-item.error {
  border-left-color: #ff4d4f;
  background: #fff2f0;
}

.log-time {
  flex: 0 0 70px;
  color: #999;
  font-size: 0.8rem;
}

.log-message {
  flex: 1;
  color: #333;
  font-size: 0.9rem;
}

.empty-logs {
  text-align: center;
  color: #999;
  padding: 30px;
  font-size: 0.9rem;
}

.control-buttons {
  display: flex;
  justify-content: center;
  gap: 15px;
  margin-top: 30px;
  flex-wrap: wrap;
}

/* 步骤5样式 */
.results-section {
  background: #f8f9fa;
  padding: 25px;
  border-radius: 12px;
  border: 1px solid #e9ecef;
}

.results-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 30px;
  flex-wrap: wrap;
  gap: 15px;
}

.results-header h4 {
  color: #2c3e50;
  margin: 0;
  display: flex;
  align-items: center;
  gap: 10px;
}

.results-summary {
  display: flex;
  align-items: center;
  gap: 15px;
}

.summary-time {
  color: #666;
  font-size: 0.9rem;
}

.results-overview {
  margin-bottom: 30px;
}

.stat-card {
  background: white;
  border-radius: 12px;
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 15px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  border: 1px solid #e8e8e8;
  transition: transform 0.3s ease;
}

.stat-card:hover {
  transform: translateY(-2px);
}

.stat-icon {
  width: 50px;
  height: 50px;
  border-radius: 10px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 1.5rem;
}

.stat-card.primary .stat-icon {
  background: linear-gradient(135deg, #409eff 0%, #1890ff 100%);
}

.stat-card.success .stat-icon {
  background: linear-gradient(135deg, #67c23a 0%, #52c41a 100%);
}

.stat-card.warning .stat-icon {
  background: linear-gradient(135deg, #e6a23c 0%, #faad14 100%);
}

.stat-card.info .stat-icon {
  background: linear-gradient(135deg, #909399 0%, #a6a9ad 100%);
}

.stat-value {
  font-size: 1.8rem;
  font-weight: bold;
  color: #333;
  margin-bottom: 5px;
}

.stat-label {
  color: #666;
  font-size: 0.9rem;
}

/* 结果列表 */
.results-list {
  margin-bottom: 30px;
  background: white;
  padding: 25px;
  border-radius: 12px;
  border: 1px solid #e9ecef;
}

.list-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  flex-wrap: wrap;
  gap: 15px;
}

.list-header h5 {
  color: #495057;
  margin: 0;
  display: flex;
  align-items: center;
  gap: 8px;
}

.result-title {
  display: flex;
  align-items: center;
  gap: 15px;
}

.result-icon {
  width: 40px;
  height: 40px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 1.2rem;
  flex-shrink: 0;
}

.result-name {
  font-weight: 600;
  color: #2c3e50;
  margin-bottom: 2px;
}

.result-method {
  font-size: 0.8rem;
  color: #999;
}

.result-actions {
  display: flex;
  gap: 8px;
  align-items: center;
}

/* 可视化区域 */
.visualization-section {
  margin-bottom: 30px;
  background: white;
  padding: 25px;
  border-radius: 12px;
  border: 1px solid #e9ecef;
}

.viz-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  flex-wrap: wrap;
  gap: 15px;
}

.viz-header h5 {
  color: #495057;
  margin: 0;
  display: flex;
  align-items: center;
  gap: 8px;
}

.viz-controls {
  display: flex;
  gap: 15px;
  align-items: center;
}

.chart-container {
  min-height: 500px;
  border-radius: 8px;
  overflow: hidden;
}

.chart-wrapper {
  background: #fafafa;
  border-radius: 8px;
  border: 1px solid #e8e8e8;
  margin-bottom: 20px;
  overflow: hidden;
}

.chart-wrapper:last-child {
  margin-bottom: 0;
}

.chart-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 15px 20px;
  background: white;
  border-bottom: 1px solid #e8e8e8;
}

.chart-header h6 {
  margin: 0;
  color: #333;
  font-size: 1rem;
}

.chart-tools {
  display: flex;
  gap: 8px;
}

.chart-content {
  padding: 20px;
  background: white;
}

.empty-viz {
  height: 400px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #fafafa;
  border-radius: 8px;
  border: 2px dashed #e8e8e8;
}

.empty-content {
  text-align: center;
  color: #999;
}

.empty-content i {
  font-size: 3rem;
  margin-bottom: 15px;
  color: #ccc;
}

/* 结果操作 */
.result-operations {
  margin-top: 30px;
  padding-top: 20px;
  border-top: 1px solid #e8e8e8;
}

.operations-buttons {
  display: flex;
  justify-content: center;
  flex-wrap: wrap;
  gap: 20px;
}

/* 底部导航 */
.step-navigation {
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: center;
  padding-top: 25px;
  border-top: 1px solid #e8e8e8;
  margin-top: 20px;
}

.nav-left {
  justify-self: start;
}

.nav-center {
  justify-self: center;
}

.nav-right {
  justify-self: end;
}

.step-info {
  color: #666;
  font-size: 0.95rem;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .custom-analysis {
    padding: 15px;
  }

  .step-content {
    padding: 20px;
  }

  .upload-actions {
    flex-direction: column;
    align-items: stretch;
  }

  .upload-actions .el-button {
    width: 100%;
  }

  .notes-columns {
    grid-template-columns: 1fr;
  }

  .file-info {
    flex-direction: column;
    align-items: stretch;
  }

  .file-info-left, .file-info-right {
    width: 100%;
  }

  .method-cards {
    grid-template-columns: 1fr;
  }

  .method-item {
    grid-template-columns: 1fr;
    gap: 8px;
  }

  .step-navigation {
    grid-template-columns: 1fr;
    gap: 15px;
  }

  .nav-left, .nav-center, .nav-right {
    justify-self: center;
    width: 100%;
  }

  .nav-left .el-button, .nav-right .el-button {
    width: 100%;
  }

  .results-header, .list-header, .viz-header {
    flex-direction: column;
    align-items: stretch;
  }

  .operations-buttons {
    flex-direction: column;
  }

  .result-actions {
    flex-wrap: wrap;
  }
}

@media (max-width: 480px) {
  .analysis-steps {
    display: none;
  }

  .control-buttons {
    flex-direction: column;
    align-items: stretch;
  }

  .control-buttons .el-button {
    width: 100%;
  }
}
</style>
