# MLGutDB

阿尔茨海默病相关肠道微生物数据库与整合分析平台。

## 0. 当前项目入口

当前仓库已经收敛为一个主项目：

- 平台主目录：`MLGutDB-main`
- 前端入口：`MLGutDB-main/src`
- 后端入口：`MLGutDB-main/backend/app.py`
- GraphRAG 服务实现：`MLGutDB-main/backend/rag_services`
- RAG 调试脚本：`MLGutDB-main/backend/scripts/test_rag.py`
- 图谱离线脚本：`MLGutDB-main/backend/scripts/graph`

仓库中的 `project_graph` 目录仍然保留，但它现在主要承担以下角色：

- Neo4j 构图脚本
- 图谱导出 CSV
- 图谱原始数据资源
- 历史说明文档

运行时请以 `MLGutDB-main` 为唯一入口，不再需要单独启动 `project_graph/app/api.py`。

### 0.1 统一配置文件

后端和调试脚本都会自动读取：

- [`.env`](/Users/guxiao/Downloads/Coding/生物数据库-RAG-codex/MLGutDB-main/.env)

示例模板见：

- [`.env.example`](/Users/guxiao/Downloads/Coding/生物数据库-RAG-codex/MLGutDB-main/.env.example)

你需要在 `.env` 中维护以下关键项：

```env
NEO4J_URI="bolt://localhost:7687"
NEO4J_USER="neo4j"
NEO4J_PASSWORD="your_neo4j_password"
LLM_BASE_URL="https://your-openai-compatible-endpoint/v1"
LLM_API_KEY="your_api_key"
LLM_MODEL="your_model_name"
```

### 0.2 启动方式

后端：

```bash
cd MLGutDB-main/backend
python3 app.py
```

前端：

```bash
cd MLGutDB-main
npm run serve
```

本地 RAG 调试：

```bash
cd MLGutDB-main
python3 backend/scripts/test_rag.py "Bacteroides fragilis 和阿尔茨海默病之间可能是什么关系？"
```

本项目的目标不是做一个静态展示网站，而是构建一个可持续更新、可追溯、可用于论文写作与研究复现的数据库系统。系统以原始文献记录为基础，经过标准化、分类学映射、研究特征聚合、官方数据库整合和严格交集筛选后，向前端提供详情查询、统计分析和研究辅助功能。

---

## 1. 项目定位

MLGutDB 当前的研究定位是：

- 以 `microorganism_alzheimer` 为原始证据层，保存阿尔茨海默病相关肠道微生物文献记录。
- 以标准化名称和 `TaxID` 为桥梁，对接官方外部数据库。
- 以机制主题、证据强度、方向一致性和来源数量为基础，支持数据库驱动的统计与计算分析。
- 以官方食品/安全目录做严格交集筛选，避免不严谨的属级外推。

本项目明确不把文献证据库伪装成临床诊断系统。当前“疾病分类”与“预测”模块的科学定位是：

- 用数据库中阿尔茨海默病相关微生物特征构建“AD 相关风险签名分类/预测”。
- 不直接宣称为患者临床诊断器。

---

## 2. 数据库架构

### 2.1 原始层

核心源表：

- `microorganism_alzheimer`

该表保留原始研究记录，例如：

- 原始菌名
- 原始菌名 ID 或文献中给出的标识
- 丰度变化方向
- 相关性评分
- 主要通路/代谢产物
- 显著性水平
- PubMed ID / DOI / 国家等来源字段

原始层的职责是“证据追溯”，不是直接承担严格的分类学结论。

### 2.2 派生整合层

系统自动维护以下 `curated_*` 派生表：

- `curated_microorganism_index`
  - 原始菌名标准化索引
  - `canonical_name`
  - `taxid`
  - 分类学层级、谱系信息
  - 审核状态 `curation_status`
  - 肠道相关性 `gut_relevance`
  - 问题标记 `issue_flags_json`

- `curated_microorganism_profile`
  - 以原始菌名为主键的研究特征档案
  - 共识方向 `consensus_direction`
  - 平均/最大证据分数
  - 机制主题汇总
  - 代谢物与通路分布
  - 来源文献和来源记录数量

- `curated_external_database_profile`
  - 外部官方数据库整合结果
  - 目前整合 `NCBI Taxonomy / Assembly / Nucleotide / BioSample / BioProject`

- `curated_reference_catalog`
  - 官方食品/安全参考目录
  - 用于食品、婴幼儿食品、QPS 等官方目录对照

- `curated_food_intersection`
  - 本库与官方目录的严格交集结果
  - 只保留官方明确可对应的菌

- `curated_build_metadata`
  - 派生层构建元数据
  - 包括版本、源表指纹、刷新状态、错误记录、分析预览等

### 2.3 为什么采用分层结构

这样设计的原因是：

1. 原始文献记录必须保留，便于回溯。
2. 论文级研究不能把原始自由文本直接当作标准分类学实体。
3. 统计分析、详情页、外部数据库跳转、官方目录筛选，都必须建立在标准化索引之上。
4. 当底层源表更新时，派生层可以自动重建，而不是把结果写死在代码里。

---

## 3. 自动刷新与持续更新机制

这是当前项目非常关键的设计点。

### 3.1 更新原则

系统不是把数字、详情、统计结果写死在前端或后端代码中，而是遵循：

- 你更新底层源表 `microorganism_alzheimer`
- 系统在下一次启动或第一次访问相关接口时检查源表指纹
- 如果源表没有变化，直接复用已有 `curated_*` 派生表
- 如果源表有变化，自动重建标准化与分析派生层

### 3.2 自动检查内容

系统会记录并比较：

- 源表名
- schema 签名
- 数据指纹
- 行数
- 去重后的菌名数量
- 当前构建版本

### 3.3 自动刷新结果

自动刷新会更新：

- 微生物标准化索引
- 微生物研究特征档案
- 食品/安全目录交集
- 分析预览指标

### 3.4 外部数据库整合模式

自动刷新默认使用：

- `on_demand`

含义是：

- 标准化、交集、统计分析可先立即可用
- 某个具体微生物的 NCBI 外部档案在打开详情页时按需补齐
- 补齐后写回数据库，后续可直接复用

如果需要一次性做严格的全量重建，可以运行：

```bash
python3 backend/rebuild_integrations.py --database backend/data/mlgut.db
```

这个命令会重建标准化层，并尽可能补齐外部整合档案。

### 3.5 状态查看

当前派生层状态可通过：

```http
GET /api/curation/summary
```

查看关键字段：

- `derived_refresh`
- `analysis_preview`
- `integration_build_version`
- `source_row_count`
- `external_profile_prefetch_mode`

---

## 4. 外部官方数据库整合

当前以数据库中标准化后的菌名和 `TaxID` 为索引，整合以下权威来源：

- NCBI Taxonomy
- NCBI Assembly
- NCBI Nucleotide
- NCBI BioSample
- NCBI BioProject
- BacDive 外链入口

### 4.1 详情页中的呈现方式

站内详情页以原始菌名为入口，同时展示：

- 原始菌名
- 标准化结果 `canonical_name`
- `TaxID`
- 审核状态
- 研究特征摘要
- 外部数据库档案摘要
- 权威数据库外链下拉组

### 4.2 外链策略

外链不是只跳一个 NCBI 页面，而是统一提供：

- Taxonomy
- Assembly
- Nucleotide
- BioSample
- BioProject
- BacDive

这样便于在一个站内详情页上快速完成：

- 分类学确认
- 基因组资源定位
- 样本来源回溯
- 项目级研究追踪

---

## 5. 官方目录交集功能

本项目提供“数据库交集”能力，用于从研究数据库中筛选那些有官方目录依据、可能涉及食品添加、安全使用或产业转化参考的菌。

### 5.1 设计原则

这一部分强调“严格”，不做以下行为：

- 不做属级外推为种级
- 不因为同属中有可食用菌就把整个属都视为可食用
- 不因为名称相似就自动判定交集成立

### 5.2 当前交集逻辑

交集建立依赖：

- 标准化名称
- `TaxID`
- 菌株/名称签名
- 官方目录名称

只有满足严格对应关系的条目，才会进入：

- `curated_food_intersection`

### 5.3 研究意义

这个模块可用于回答：

- 本库中哪些 AD 相关菌同时出现在官方食品/安全目录中？
- 哪些菌具有进一步做食品或功能产品研究的参考价值？
- 哪些候选菌已有较高的监管或安全参考基础？

---

## 6. 分析模块与科学实现边界

### 6.1 丰度/差异/相关类页面

这些页面已从原始数据库或派生数据库读取真实数据，不再使用前端随机抽样来生成展示结果。

### 6.2 富集分析

富集分析当前不是把原始自由文本强行伪装成 KEGG/GO 标准 ID，而是：

1. 从通路、代谢物和分布字段中抽取标准化机制主题
2. 在指定目标分组中做富集检验
3. 采用单侧 `Fisher exact test`
4. 用 `Benjamini-Hochberg` 做 FDR 校正

当前前端中“通路”一词更多是用户友好的展示词，研究上应表述为：

- 机制主题富集
- 标准化机制项富集

### 6.3 网络分析

网络分析当前不是 `SparCC` 或 `SPRING` 重建的样本共现网络，而是：

- 基于机制主题 `Jaccard` 相似度
- 丰度方向一致性
- 证据强度相似性
- 代谢物一致性加权

构建微生物间加权网络，并使用：

- `greedy modularity community detection`

提取模块。

这一实现更适合当前项目“文献证据聚合数据库”的数据形态。

### 6.4 疾病分类

疾病分类模块当前的正确学术表述是：

- AD 相关风险签名分类

而不是：

- 临床患者诊断器

实现要点：

- 仅使用数据库中方向明确的微生物记录进行监督学习
- 模型支持逻辑回归、随机森林、支持向量机、梯度提升树
- 特征选择支持互信息和方差分析
- 使用分层重复留出验证
- 输出准确率、AUC、精确率、召回率、F1、ROC 等

### 6.5 聚类分析

聚类分析使用数据库全量微生物画像，而不是随机采样。

当前支持：

- `KMeans`
- `Agglomerative Clustering`
- `DBSCAN`
- `Gaussian Mixture Model`

返回：

- 聚类标签
- PCA 坐标
- 轮廓系数
- Calinski-Harabasz 指数
- Davies-Bouldin 指数
- 每个簇的特征摘要

### 6.6 预测分析

预测页与分类页共享数据库驱动的真实训练/预测链路。

页面不会再：

- 用抽样样本代替全库数据
- 用随机概率代替真实模型输出

### 6.7 自定义分析

`CustomAnalysis` 页面当前定位为用户上传数据的辅助模块，适合：

- 文件上传
- 数据格式校验
- 预处理
- 探索性结果导出
- 全量文件解析后再分析，而不是只基于预览前几行

论文主分析链路建议以数据库驱动模块为准，不建议把自定义上传页直接作为主文结果来源，除非上传数据本身经过独立质量控制并单独描述方法。

---

## 7. 微生物详情页

当前站内详情页采用单独页面设计。

主入口：

- 列表页按原始菌名点击进入详情页

详情页包含：

- 原始菌名
- 标准化名称
- `TaxID`
- 审核状态
- 肠道相关性
- 研究特征摘要
- 机制主题与代谢物摘要
- 来源文献与来源记录数
- 官方目录交集
- 外部数据库摘要
- 多个权威数据库外链

这为后续扩展：

- 机制比较
- 多菌联合特征分析
- 候选菌筛选
- 论文图表生成

提供了统一的对象级入口。

---

## 8. 前端与后端运行

### 8.1 后端开发运行

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 app.py
```

默认地址：

- `http://127.0.0.1:5001`

### 8.2 前端开发运行

```bash
npm install
VUE_APP_BASE_API=http://127.0.0.1:5001 npm run serve -- --host 127.0.0.1 --port 8080
```

默认地址：

- `http://127.0.0.1:8080`

### 8.3 生产运行

1. 复制 `.env.example` 为 `.env`
2. 配置数据库路径、密钥、跨域来源
3. 后端安装依赖并使用 Gunicorn 启动
4. 前端执行构建
5. 生产环境的 Web 服务器需将前端深链接路由回退到 `index.html`，否则直接刷新 `/tools`、`/microorganisms/profile` 等历史路由时会出现 404

```bash
gunicorn backend.wsgi:app --bind 0.0.0.0:5001 --workers 2 --threads 4
```

```bash
npm install
npm run build
```

---

## 9. 环境变量

示例见 `.env.example`。

关键变量：

- `MLGUTDB_ENV`
- `MLGUTDB_DEBUG`
- `PORT`
- `MLGUTDB_SECRET_KEY`
- `JWT_EXPIRES_HOURS`
- `MLGUTDB_DATABASE_PATH`
- `MLGUTDB_ALLOWED_ORIGINS`
- `MLGUTDB_FRONTEND_URL`
- `MLGUTDB_ENABLE_DEV_ENDPOINTS`
- `VUE_APP_BASE_API`

推荐原则：

- 生产环境固定数据库路径
- 不开放任意来源跨域
- 关闭开发接口
- 用强随机密钥

---

## 10. 论文写作建议

下面这套说法与当前实现是一致的，可直接作为论文方法部分的基础框架再做润色。

### 10.1 数据库构建部分可这样描述

可写成：

> 本研究构建了一个阿尔茨海默病相关肠道微生物整合数据库。数据库以文献原始记录为基础，保留原始菌名、丰度变化方向、显著性、实验依据、代谢通路和代谢产物等信息；随后对原始菌名进行标准化和分类学映射，并以 NCBI Taxonomy/Assembly/Nucleotide/BioSample/BioProject 为官方外部资源进行整合，形成可追溯、可更新的研究数据库。

### 10.2 富集分析部分可这样描述

> 由于原始数据中的通路信息主要以自由文本形式出现，本研究首先将通路与代谢物描述标准化为机制主题集合，再在目标分组与背景分组之间进行单侧 Fisher 精确检验，并采用 Benjamini-Hochberg 方法进行多重比较校正。

### 10.3 网络分析部分可这样描述

> 基于标准化机制主题、方向一致性和证据强度构建微生物间加权关联网络，并采用 greedy modularity 社区检测识别功能模块。

### 10.4 分类/预测部分可这样描述

> 分类与预测模块用于构建阿尔茨海默病相关微生物风险签名，而非直接用于患者临床诊断。模型在数据库全量微生物画像上进行训练，并通过分层重复留出验证评估模型稳定性。

### 10.5 交集功能部分可这样描述

> 为筛选具有进一步食品或产业研究潜力的候选菌，本研究将数据库中的标准化微生物条目与官方食品/安全参考目录进行严格交集，仅保留名称、TaxID 或菌株级签名可被明确对应的条目。

---

## 11. 推荐复现流程

如果用于正式研究，建议按以下顺序运行：

1. 准备或更新 `microorganism_alzheimer`
2. 启动后端，让系统自动检查并刷新派生层
3. 必要时手动运行 `backend/rebuild_integrations.py`
4. 访问 `/api/curation/summary` 记录本次构建信息
5. 在前端依次检查：
   - 微生物列表
   - 微生物详情页
   - 标准审查与交集页
   - 富集分析
   - 网络分析
   - 分类分析
   - 聚类分析
   - 预测分析
6. 将数据库文件、构建时间、外部目录版本、环境变量配置纳入研究记录

---

## 12. 当前实现的优势

- 不把关键结果写死在代码中
- 支持底层数据库更新后的自动刷新
- 保留原始记录与标准化层并存
- 支持对象级详情页与官方数据库联动
- 支持官方目录严格交集
- 支持数据库全量微生物参与统计与模型分析
- 支持研究复现和生产部署

---

## 13. 需要在论文中诚实说明的边界

建议在论文中明确说明以下边界，以保证学术严谨：

- 数据库本质是“文献证据整合库”，不是原始患者测序矩阵
- 当前分类/预测模块用于风险签名研究，不直接替代临床诊断
- 机制富集基于标准化机制主题，而不是直接来源于标准 KEGG/GO 条目
- 官方目录交集是严格交集，不应外推为广义“安全性已完全证实”

---

## 14. 关键文件

- `backend/app.py`：后端 API 主入口
- `backend/integration.py`：标准化、外部整合、自动刷新核心逻辑
- `backend/analysis_engine.py`：富集、网络、分类、聚类等分析核心
- `backend/rebuild_integrations.py`：手动重建脚本
- `backend/wsgi.py`：生产部署入口
- `src/views/Microorganisms.vue`：微生物列表页
- `src/views/MicroorganismProfile.vue`：微生物独立详情页
- `src/views/Standards.vue`：标准化与交集页
- `src/views/Tools.vue`：分析工具总入口

---

## 15. 结论

MLGutDB 当前版本已经不是静态展示站，而是一个以底层数据库驱动、支持自动派生刷新、支持官方数据库整合、支持研究级分析与论文复现记录的阿尔茨海默病相关肠道微生物研究平台。

如果后续要继续向正式论文和长期维护推进，建议优先做两件事：

1. 持续人工复核 `needs_manual_review` 条目。
2. 对研究使用时的数据库快照与官方目录版本进行归档。
