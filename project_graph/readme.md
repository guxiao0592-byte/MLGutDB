# Alzheimer Microbiome Knowledge Graph Platform

> 说明：本目录当前不再作为线上运行入口。平台运行时已经合并到
> `MLGutDB-main/backend/rag_services` 与 `MLGutDB-main/backend/app.py`。
> 本目录主要保留图谱导出数据、Neo4j 构图脚本、历史原型实现和离线验证脚本。

一个面向 **“微生物 / 菌群 / 代谢物 / 通路 / 阿尔兹海默症（Alzheimer's disease, AD）”** 关系研究的知识图谱与 GraphRAG 原型系统。

本项目当前已经具备以下能力：

- 从 **SQLite 关系数据库** 抽取和清洗数据
- 构建 **知识图谱中间层 CSV**
- 导入 **Neo4j 图数据库**
- 对图谱进行 **质量检查**
- 提供 **图谱检索服务**
- 提供 **专业建议生成**
- 提供 **GraphRAG 问答接口**
- 提供 **FastAPI 服务接口**
- 提供一组 **命令行调试脚本**

---

# 1. 项目目标

本项目用于把关系数据库中的生物医学证据数据，转成一个可检索、可追溯、可解释、可供大模型使用的知识图谱平台，主要服务于以下需求：

1. 研究人员查询某个微生物与 AD 的关系
2. 研究人员查询某个代谢物、通路与 AD 的关联机制
3. 基于文献证据和实验上下文，给出结构化的专业建议
4. 将图谱结果整理成适合大模型使用的上下文，支持 GraphRAG / 后续 Hybrid RAG

---

# 2. 当前系统能力概览

## 已完成能力

### 数据构建
- 从 SQLite 数据库读取原始表
- 做字段归一化与主键补全
- 导出节点 CSV 和关系 CSV

### 图谱构建
- 将 CSV 导入 Neo4j
- 建立微生物、疾病、代谢物、通路、文献、实验上下文、事实关联节点
- 建立微生物到 AD 的证据链条

### 数据质量检查
- 检查 CSV 文件是否齐全
- 检查字段是否完整
- 检查主键是否为空或重复
- 检查关系表是否存在悬空引用
- 检查 Neo4j 中的节点和关系数是否与 CSV 一致

### 图谱检索
- 搜索微生物
- 搜索通路
- 搜索代谢物
- 查询某个微生物的完整详情
- 查询某个通路的完整详情
- 查询某个代谢物的完整详情
- 查询微生物子图
- 查询高相关促进/抑制 AD 的微生物

### 建议生成
- 判断某个微生物更可能促进还是抑制 AD
- 估计证据强度（强 / 中 / 弱）
- 判断是否存在文献冲突
- 输出主要机制线索
- 输出风险提示和后续研究建议

### GraphRAG
- 从自然语言问题中提取候选关键词
- 同时解析微生物 / 通路 / 代谢物三类实体
- 从图谱中召回相关报告
- 将图谱结果压缩为大模型可读上下文
- 调用 OpenAI 兼容接口生成回答（如果配置了 LLM）

### API 服务
- 提供 FastAPI 服务
- 提供 Swagger 文档
- 提供图谱检索接口
- 提供建议接口
- 提供 RAG 问答接口
- 提供 RAG 调试接口

---

# 3. 项目目录结构

```text
project/
  app/
    __init__.py
    api.py
    services/
      __init__.py
      graph_service.py
      rag_service.py
      advice_engine.py

  data/
    kimi_impact_sample_alzheimer_microbiome_standardized.db

  graph_export/
    microorganisms.csv
    diseases.csv
    publications.csv
    pathways.csv
    metabolites.csv
    contexts.csv
    associations.csv
    rel_micro_assoc.csv
    rel_assoc_disease.csv
    rel_pub_assoc.csv
    rel_assoc_pathway.csv
    rel_assoc_metabolite.csv
    rel_assoc_context.csv

  neo4j/
    import_kg.cypher

  scripts/
    export_graph_csv.py
    load_to_neo4j.py
    check_graph_data.py
    query_graph.py
    test_rag.py
    test_advice.py
4. 数据流与系统链路
4.1 构图链路
SQLite数据库
  -> export_graph_csv.py
  -> graph_export/*.csv
  -> load_to_neo4j.py / import_kg.cypher
  -> Neo4j知识图谱
4.2 服务链路
Neo4j
  -> graph_service.py
  -> advice_engine.py / rag_service.py
  -> api.py
  -> 外部平台 / 前端 / 大模型应用
4.3 调试链路
graph_service.py
  -> query_graph.py
  -> test_advice.py
  -> test_rag.py
5. 图谱数据模型
当前图谱采用“关联事实节点（Association）”建模方式，而不是直接简单地把微生物连到疾病。

这样做的原因是：

同一个微生物在不同研究中的结论可能不同

不同样本来源（human / mouse / rat）会影响结论

不同通路和代谢物上下文会影响解释

需要保留文献证据链与实验上下文

5.1 节点类型
Microorganism
表示微生物实体

常见属性：

microorganism_id

name

canonical_name

entity_type

Disease
表示疾病实体

当前固定为：

Alzheimer's disease

Publication
表示文献实体

常见属性：

pubmed_id

doi

journal

pubmed_url

doi_url

paper_country

Pathway
表示通路实体

常见属性：

pathway_id

name

Metabolite
表示代谢物实体

常见属性：

metabolite_id

name

ExperimentContext
表示实验上下文

常见属性：

context_id

sample_source_tag

sample_country

country

Association
表示一条“微生物与 AD 的关联事实”

常见属性：

association_id

ad_relation

relative_abundance_change

relevance_score

experimental_evidence

significance_level

fold_change

p_value

created_at

5.2 关系类型
(:Microorganism)-[:HAS_ASSOCIATION]->(:Association)

(:Association)-[:WITH_DISEASE]->(:Disease)

(:Publication)-[:SUPPORTS]->(:Association)

(:Association)-[:INVOLVES_PATHWAY]->(:Pathway)

(:Association)-[:INVOLVES_METABOLITE]->(:Metabolite)

(:Association)-[:OBSERVED_IN]->(:ExperimentContext)

6. 环境准备
6.1 Python 版本
建议 Python 3.10 及以上。

6.2 Neo4j
建议本地安装 Neo4j Desktop 或 Neo4j Community Edition。

默认连接参数示例：

URI: bolt://localhost:7687

User: neo4j

Password: 你本地设置的密码

6.3 安装依赖
建议至少安装：

pip install pandas neo4j fastapi uvicorn pydantic requests
如果你想固定依赖版本，建议后续增加一个 requirements.txt。

示例：

pandas
neo4j
fastapi
uvicorn
pydantic
requests
安装：

pip install -r requirements.txt
7. 配置说明
当前项目主要依赖两类配置：

7.1 Neo4j 配置
在相关脚本或环境变量中配置：

NEO4J_URI

NEO4J_USER

NEO4J_PASSWORD

例如：

export NEO4J_URI="bolt://localhost:7687"
export NEO4J_USER="neo4j"
export NEO4J_PASSWORD="12345678"
Windows PowerShell:

$env:NEO4J_URI="bolt://localhost:7687"
$env:NEO4J_USER="neo4j"
$env:NEO4J_PASSWORD="12345678"
7.2 LLM 配置
rag_service.py 使用 OpenAI 兼容接口。

需要配置：

LLM_BASE_URL

LLM_API_KEY

LLM_MODEL

例如：

export LLM_BASE_URL="https://your-openai-compatible-endpoint/v1"
export LLM_API_KEY="your_api_key"
export LLM_MODEL="gpt-4o-mini"
如果不配置，RAG 仍可运行，但只会返回：

图谱上下文

匹配实体

advice 结果

prompt messages

不会真正生成 answer。

8. 文件说明与使用方法
8.1 data/kimi_impact_sample_alzheimer_microbiome_standardized.db
作用
原始 SQLite 数据库，是整个系统的数据源。

当前用途
被 scripts/export_graph_csv.py 读取

用于构建图谱中间 CSV

8.2 scripts/export_graph_csv.py
作用
从 SQLite 表中导出知识图谱节点和关系 CSV。

输入
data/kimi_impact_sample_alzheimer_microbiome_standardized.db

输出
graph_export/*.csv

运行方法
在项目根目录执行：

python scripts/export_graph_csv.py
适用场景
原始数据库更新后重新导图

首次构建图谱中间数据

8.3 graph_export/*.csv
作用
图谱构建中间层文件。

节点 CSV
microorganisms.csv

diseases.csv

publications.csv

pathways.csv

metabolites.csv

contexts.csv

associations.csv

关系 CSV
rel_micro_assoc.csv

rel_assoc_disease.csv

rel_pub_assoc.csv

rel_assoc_pathway.csv

rel_assoc_metabolite.csv

rel_assoc_context.csv

适用场景
导入 Neo4j

数据检查

手动核对导图逻辑

8.4 scripts/load_to_neo4j.py
作用
通过 Python 驱动将 graph_export/ 中所有 CSV 导入 Neo4j。

主要步骤
创建唯一约束

导入节点

导入关系

输出计数

运行方法
先修改 Neo4j 连接配置，再执行：

python scripts/load_to_neo4j.py
适用场景
自动化导图

日常重建图谱

8.5 neo4j/import_kg.cypher
作用
使用 Neo4j 的 LOAD CSV 方式手动导图。

使用方法
将 graph_export/*.csv 复制到 Neo4j 的 import/ 目录

打开 Neo4j Browser

执行 import_kg.cypher

适用场景
手动导图

排查 Cypher 导入问题

备注
与 load_to_neo4j.py 二选一即可。

8.6 scripts/check_graph_data.py
作用
检查图谱 CSV 和 Neo4j 导图结果是否一致。

检查内容
文件是否存在

字段是否完整

主键是否为空

主键是否重复

关系是否有悬空引用

Neo4j 中节点数和关系数是否与 CSV 一致

运行方法
先改 Neo4j 配置，再执行：

python scripts/check_graph_data.py
推荐在什么时候执行
CSV 导出后

Neo4j 导入后

怀疑导图有问题时

8.7 scripts/query_graph.py
作用
命令行方式查询图谱。

支持命令
查微生物
python scripts/query_graph.py find --keyword bacteroides
查微生物详情
python scripts/query_graph.py detail --name "Bacteroides ovatus"
查促进 AD 微生物排行
python scripts/query_graph.py top-promotes --limit 10
按代谢物查微生物
python scripts/query_graph.py metabolite --keyword LPC
按通路查微生物
python scripts/query_graph.py pathway --keyword ferroptosis
适用场景
命令行快速调试

验证图谱查询逻辑

8.8 app/services/graph_service.py
作用
图谱查询服务核心。

核心能力
基础实体搜索
find_microorganisms()

find_pathways()

find_metabolites()

实体详情报告
get_microorganism_report()

get_pathway_report()

get_metabolite_report()

排行与筛选
get_top_promoting_microorganisms()

get_top_inhibiting_microorganisms()

反查
get_microorganisms_by_metabolite()

get_microorganisms_by_pathway()

子图
get_microorganism_subgraph()

混合实体解析
resolve_entities()

get_entity_report()

适用场景
API 层使用

AdviceEngine 使用

RagService 使用

备注
这是整个项目最核心的“图谱数据访问层”。

8.9 app/services/advice_engine.py
作用
将微生物图谱报告转换为研究建议。

主要输出
总体关系判断

证据强度

冲突分析

机制摘要

风险提示

后续研究建议

核心方法
analyze_microorganism_report(report)

使用场景
/advice/microorganism

rag_service.py 中的 advice 摘要

后续研究辅助页面 / 报告生成

8.10 app/services/rag_service.py
作用
多实体 GraphRAG 服务层。

当前支持
微生物 / 通路 / 代谢物 三类实体混合召回

多实体上下文拼装

AdviceEngine 融合

LLM 回答生成（可选）

核心逻辑
预处理用户问题

提取候选关键词

解析三类实体

选择目标实体

获取 entity report

拼接上下文

构造 prompt

调用 LLM（如果配置了）

主要方法
answer_question()

answer_question_compact()

适用场景
/rag/ask

/rag/debug

test_rag.py

注意
当前是 多实体 GraphRAG MVP，还不是最终版 Hybrid RAG。

8.11 app/api.py
作用
FastAPI 对外接口层。

启动方式
在项目根目录执行：

uvicorn app.api:app --reload
打开 Swagger 文档
http://127.0.0.1:8000/docs
当前接口
基础
GET /

GET /health

微生物查询
GET/POST /microorganisms/search

GET/POST /microorganisms/detail

GET/POST /microorganisms/top-promotes

代谢物 / 通路
GET/POST /metabolites/microorganisms

GET/POST /pathways/microorganisms

建议
GET/POST /advice/microorganism

RAG
GET/POST /rag/ask

POST /rag/debug

适用场景
对接前端

对接数据库平台

对接外部服务

后续做内部接口统一入口

8.12 scripts/test_rag.py
作用
命令行测试 GraphRAG。

用法
python scripts/test_rag.py "Bacteroides ovatus和阿尔兹海默症的关系是什么？"
输出
Compact 结果

Full debug 结果

适用场景
调试 rag_service

不启动 API 快速验证

8.13 scripts/test_advice.py
作用
命令行测试建议引擎。

用法
python scripts/test_advice.py "Bacteroides ovatus"
输出
微生物的 advice JSON

适用场景
调试建议逻辑

评估专业建议是否合理

8.14 app/__init__.py
8.15 app/services/__init__.py
作用
将目录标记为 Python 包。

内容
空文件即可。

9. 推荐运行顺序
如果从头完整跑一遍，推荐顺序如下：

第一步：导出图谱 CSV
python scripts/export_graph_csv.py
第二步：导入 Neo4j
python scripts/load_to_neo4j.py
或者使用 neo4j/import_kg.cypher

第三步：检查数据质量
python scripts/check_graph_data.py
第四步：命令行验证图谱查询
python scripts/query_graph.py find --keyword bacteroides
python scripts/query_graph.py detail --name "Bacteroides ovatus"
第五步：验证建议层
python scripts/test_advice.py "Bacteroides ovatus"
第六步：验证 RAG 层
python scripts/test_rag.py "Bacteroides ovatus和阿尔兹海默症的关系是什么？"
第七步：启动 API
uvicorn app.api:app --reload
第八步：打开 Swagger
http://127.0.0.1:8000/docs
10. API 使用示例
健康检查
curl http://127.0.0.1:8000/health
搜索微生物
curl "http://127.0.0.1:8000/microorganisms/search?keyword=bacteroides&limit=10"
微生物详情
curl "http://127.0.0.1:8000/microorganisms/detail?name=Bacteroides%20ovatus"
建议接口
curl "http://127.0.0.1:8000/advice/microorganism?name=Bacteroides%20ovatus"
RAG 问答
curl -X POST "http://127.0.0.1:8000/rag/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "Bacteroides ovatus和阿尔兹海默症的关系是什么？",
    "use_llm": true
  }'
RAG 调试
curl -X POST "http://127.0.0.1:8000/rag/debug" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "哪些微生物可能通过LPC和ferroptosis影响阿尔兹海默症？",
    "use_llm": false
  }'
11. 当前系统边界
已完成
关系数据库到图谱

图谱质量检查

图谱 API

建议生成

多实体 GraphRAG MVP

尚未完成
向量检索层

文本摘要分块

embedding 生成

Hybrid RAG

更强的实体标准化与 alias 解析

citation 格式化输出

前端可视化页面

12. 推荐的后续开发方向
建议按以下优先级推进：

12.1 配置治理
新增：

.env

settings.py

将 Neo4j、LLM、端口等配置统一管理。

12.2 向量检索层
新增：

vector_service.py

build_fact_summary.py

实现：

事实摘要

论文摘要

向量检索

Hybrid RAG

12.3 实体解析增强
新增：

entity_resolver.py

实现：

alias

同义词

taxonomy 名称映射

更准确的实体识别

12.4 引证与输出格式优化
实现：

规范 citation

图谱证据可追溯展示

更适合研究人员阅读的输出结构

12.5 前端集成
实现：

图谱检索页面

微生物详情页

建议页

问答页

子图可视化

13. 常见问题与排错建议
问题 1：导图后节点数不对
先执行：

MATCH (n) DETACH DELETE n;
然后重新运行：

python scripts/load_to_neo4j.py
python scripts/check_graph_data.py
问题 2：/health 报 Neo4j 连接失败
检查：

Neo4j 是否启动

URI 是否正确

用户名密码是否正确

防火墙/端口是否被占用

问题 3：RAG 没有 answer
通常是没有配置：

LLM_BASE_URL

LLM_API_KEY

LLM_MODEL

问题 4：RAG 找不到实体
当前实体解析还是关键词匹配，后续应增加 alias / 同义词解析。

问题 5：建议结果不够理想
当前 AdviceEngine 使用规则打分，是第一版启发式实现。后续可以进一步：

引入证据分级体系

加入 publication 权重

区分 human / mouse / rat 权重

结合更多生物医学规则

14. 开发者建议
推荐开发习惯
每次更新数据库后，重新跑一次：

export_graph_csv.py

load_to_neo4j.py

check_graph_data.py

每次改图谱查询逻辑后，至少验证：

query_graph.py

test_advice.py

test_rag.py

每次改 API 后，在 /docs 中做回归测试

推荐后续增加
requirements.txt

.env.example

settings.py

logs/

tests/

15. 当前项目总结
当前项目已经完成了一个完整的后端原型闭环：

从 关系数据库 中提取数据

构建 知识图谱

使用 Neo4j 进行图谱存储和检索

使用 GraphService 做统一查询

使用 AdviceEngine 提供专业建议

使用 RagService 提供多实体 GraphRAG

使用 FastAPI 对外暴露服务

它已经是一个可以继续往“研究辅助平台”演进的有效底座。

当前最关键的下一步，不是重写，而是：

稳定当前版本

加配置管理

增加向量检索层

升级为真正的 Hybrid RAG
