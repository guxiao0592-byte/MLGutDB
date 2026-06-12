from pathlib import Path
import sqlite3
import hashlib
import pandas as pd
import sys
import os


PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config_loader import load_env_file

load_env_file(override=True)


# =========================
# 基础路径配置
# =========================
RESOURCE_DIR = PROJECT_ROOT.parent / "project_graph"
DATA_DIR = RESOURCE_DIR / "data"
OUTPUT_DIR = RESOURCE_DIR / "graph_export"

DB_PATH = Path(
    os.getenv(
        "MLGUTDB_GRAPH_SOURCE_DB",
        str(DATA_DIR / "kimi_impact_sample_alzheimer_microbiome_standardized.db"),
    )
)
TABLE_NAME = "microorganism_alzheimer"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# =========================
# 工具函数
# =========================
def stable_hash(*parts) -> str:
    raw = "||".join("" if p is None else str(p).strip() for p in parts)
    return hashlib.md5(raw.encode("utf-8")).hexdigest()


def normalize_text(x):
    if x is None:
        return ""
    s = str(x).strip()
    if s.lower() in {"nan", "none", "null"}:
        return ""
    return s


def normalize_ad_relation(x: str) -> str:
    x = normalize_text(x)
    mapping = {
        "促进": "promotes",
        "抑制": "inhibits",
        "相关": "associated",
        "未知": "unknown",
        "": "unknown",

        # 兼容英文或其他可能值
        "promote": "promotes",
        "promotes": "promotes",
        "inhibit": "inhibits",
        "inhibits": "inhibits",
        "associated": "associated",
        "association": "associated",
        "unknown": "unknown",
    }
    return mapping.get(x.lower() if x.isascii() else x, x.lower() if x.isascii() else x)


def normalize_abundance(x: str) -> str:
    x = normalize_text(x).lower()
    mapping = {
        "increased": "increased",
        "increase": "increased",
        "decreased": "decreased",
        "decrease": "decreased",
        "unchanged": "no_change",
        "no_change": "no_change",
        "no change": "no_change",
        "unknown": "unknown",
        "": "unknown"
    }
    return mapping.get(x, x)


def normalize_sample_source(x: str) -> str:
    x = normalize_text(x)
    mapping = {
        "老鼠": "mouse",
        "小鼠": "mouse",
        "鼠": "mouse",
        "人": "human",
        "人体": "human",
        "human": "human",
        "mouse": "mouse",
        "rat": "rat",
        "大鼠": "rat",
        "": "unknown"
    }
    return mapping.get(x, x.lower())


def normalize_sig(x: str) -> str:
    x = normalize_text(x).lower()
    mapping = {
        "significant": "significant",
        "significance": "significant",
        "not_significant": "not_significant",
        "not significant": "not_significant",
        "ns": "not_significant",
        "unknown": "unknown",
        "": "unknown"
    }
    return mapping.get(x, x)


def normalize_evidence(x: str) -> str:
    x = normalize_text(x).lower()
    mapping = {
        "yes": "direct",
        "true": "direct",
        "direct": "direct",
        "no": "indirect",
        "false": "indirect",
        "indirect": "indirect",
        "observational": "observational",
        "review_only": "review_only",
        "unknown": "unknown",
        "": "unknown"
    }
    return mapping.get(x, x)


def ensure_columns(df: pd.DataFrame, required_cols: list[str]) -> pd.DataFrame:
    for col in required_cols:
        if col not in df.columns:
            df[col] = ""
    return df


def save_csv(df: pd.DataFrame, filename: str):
    path = OUTPUT_DIR / filename
    df.to_csv(path, index=False, encoding="utf-8")
    print(f"[OK] wrote {path} rows={len(df)}")


# =========================
# 主逻辑
# =========================
def main():
    print(f"[INFO] RESOURCE_DIR = {RESOURCE_DIR}")
    print(f"[INFO] DB_PATH    = {DB_PATH}")
    print(f"[INFO] OUTPUT_DIR = {OUTPUT_DIR}")

    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")

    conn = sqlite3.connect(DB_PATH)
    try:
        df = pd.read_sql_query(f"SELECT * FROM {TABLE_NAME}", conn)
    finally:
        conn.close()

    print(f"[INFO] source rows = {len(df)}")
    print(f"[INFO] columns = {list(df.columns)}")

    # 兼容缺列
    required_cols = [
        "microorganism",
        "microorganism_id",
        "pubmed_id",
        "doi",
        "journal",
        "pubmed_url",
        "doi_url",
        "paper_country",
        "country",
        "sample_country",
        "sample_source_tag",
        "main_pathway",
        "main_metabolite",
        "ad_relation",
        "relative_abundance_change",
        "relevance_score",
        "experimental_evidence",
        "significance_level",
        "fold_change",
        "p_value",
        "created_at"
    ]
    df = ensure_columns(df, required_cols)

    # 基础清洗
    for col in df.columns:
        df[col] = df[col].apply(normalize_text)

    # 归一化字段
    df["ad_relation_norm"] = df["ad_relation"].apply(normalize_ad_relation)
    df["relative_abundance_change_norm"] = df["relative_abundance_change"].apply(normalize_abundance)
    df["sample_source_tag_norm"] = df["sample_source_tag"].apply(normalize_sample_source)
    df["significance_level_norm"] = df["significance_level"].apply(normalize_sig)
    df["experimental_evidence_norm"] = df["experimental_evidence"].apply(normalize_evidence)

    # =========================
    # 固定 Disease 节点
    # =========================
    disease_df = pd.DataFrame([
        {
            "disease_id": "DOID:10652",
            "name": "Alzheimer's disease"
        }
    ])

    # =========================
    # Microorganism 节点
    # =========================
    micro_df = df[["microorganism_id", "microorganism"]].copy()
    micro_df = micro_df[(micro_df["microorganism_id"] != "") | (micro_df["microorganism"] != "")]
    micro_df["microorganism_id"] = micro_df.apply(
        lambda r: r["microorganism_id"] if r["microorganism_id"] != "" else f"micro:{stable_hash(r['microorganism'])}",
        axis=1
    )
    micro_df["canonical_name"] = micro_df["microorganism"]
    micro_df["entity_type"] = "microorganism"
    micro_df.rename(columns={"microorganism": "name"}, inplace=True)
    micro_df = micro_df.drop_duplicates(subset=["microorganism_id"])

    # =========================
    # Publication 节点
    # pubmed_id 允许为空时，用 hash 补主键，避免无法建图
    # =========================
    pub_df = df[["pubmed_id", "doi", "journal", "pubmed_url", "doi_url", "paper_country"]].copy()
    pub_df["pubmed_id"] = pub_df.apply(
        lambda r: r["pubmed_id"] if r["pubmed_id"] != "" else f"pub:{stable_hash(r['doi'], r['journal'], r['pubmed_url'])}",
        axis=1
    )
    pub_df = pub_df.drop_duplicates(subset=["pubmed_id"])

    # =========================
    # Pathway 节点
    # =========================
    pathway_df = df[df["main_pathway"] != ""][["main_pathway"]].copy()
    pathway_df["pathway_id"] = pathway_df["main_pathway"].apply(lambda x: "pathway:" + stable_hash(x))
    pathway_df.rename(columns={"main_pathway": "name"}, inplace=True)
    pathway_df = pathway_df.drop_duplicates(subset=["pathway_id"])

    # =========================
    # Metabolite 节点
    # =========================
    metabolite_df = df[df["main_metabolite"] != ""][["main_metabolite"]].copy()
    metabolite_df["metabolite_id"] = metabolite_df["main_metabolite"].apply(lambda x: "metabolite:" + stable_hash(x))
    metabolite_df.rename(columns={"main_metabolite": "name"}, inplace=True)
    metabolite_df = metabolite_df.drop_duplicates(subset=["metabolite_id"])

    # =========================
    # ExperimentContext 节点
    # =========================
    context_df = df[["sample_source_tag_norm", "sample_country", "country"]].copy()
    context_df["context_id"] = context_df.apply(
        lambda r: "context:" + stable_hash(r["sample_source_tag_norm"], r["sample_country"], r["country"]),
        axis=1
    )
    context_df.rename(columns={"sample_source_tag_norm": "sample_source_tag"}, inplace=True)
    context_df = context_df.drop_duplicates(subset=["context_id"])

    # =========================
    # Association 节点
    # 用多个字段生成唯一事实 ID
    # =========================
    # 先把动态主键补回原 df，保证关系表能对上
    df["microorganism_id_fixed"] = df.apply(
        lambda r: r["microorganism_id"] if r["microorganism_id"] != "" else f"micro:{stable_hash(r['microorganism'])}",
        axis=1
    )
    df["pubmed_id_fixed"] = df.apply(
        lambda r: r["pubmed_id"] if r["pubmed_id"] != "" else f"pub:{stable_hash(r['doi'], r['journal'], r['pubmed_url'])}",
        axis=1
    )

    df["association_id"] = df.apply(
        lambda r: "assoc:" + stable_hash(
            r["microorganism_id_fixed"],
            r["pubmed_id_fixed"],
            r["ad_relation_norm"],
            r["relative_abundance_change_norm"],
            r["main_pathway"],
            r["main_metabolite"],
            r["sample_source_tag_norm"],
            r["sample_country"],
            r["paper_country"]
        ),
        axis=1
    )

    assoc_df = df[[
        "association_id",
        "ad_relation_norm",
        "relative_abundance_change_norm",
        "relevance_score",
        "experimental_evidence_norm",
        "significance_level_norm",
        "fold_change",
        "p_value",
        "created_at"
    ]].copy()

    assoc_df.rename(columns={
        "ad_relation_norm": "ad_relation",
        "relative_abundance_change_norm": "relative_abundance_change",
        "experimental_evidence_norm": "experimental_evidence",
        "significance_level_norm": "significance_level"
    }, inplace=True)

    assoc_df = assoc_df.drop_duplicates(subset=["association_id"])

    # =========================
    # 关系表
    # =========================

    # 微生物 -> 关联事实
    rel_micro_assoc = df[["microorganism_id_fixed", "association_id"]].copy()
    rel_micro_assoc.rename(columns={"microorganism_id_fixed": "microorganism_id"}, inplace=True)
    rel_micro_assoc = rel_micro_assoc.drop_duplicates()

    # 关联事实 -> 疾病
    rel_assoc_disease = df[["association_id"]].copy()
    rel_assoc_disease["disease_id"] = "DOID:10652"
    rel_assoc_disease = rel_assoc_disease.drop_duplicates()

    # 文献 -> 关联事实
    rel_pub_assoc = df[["pubmed_id_fixed", "association_id"]].copy()
    rel_pub_assoc.rename(columns={"pubmed_id_fixed": "pubmed_id"}, inplace=True)
    rel_pub_assoc = rel_pub_assoc.drop_duplicates()

    # 关联事实 -> Pathway
    rel_assoc_pathway = df[df["main_pathway"] != ""][["association_id", "main_pathway"]].copy()
    rel_assoc_pathway["pathway_id"] = rel_assoc_pathway["main_pathway"].apply(
        lambda x: "pathway:" + stable_hash(x)
    )
    rel_assoc_pathway = rel_assoc_pathway[["association_id", "pathway_id"]].drop_duplicates()

    # 关联事实 -> Metabolite
    rel_assoc_metabolite = df[df["main_metabolite"] != ""][["association_id", "main_metabolite"]].copy()
    rel_assoc_metabolite["metabolite_id"] = rel_assoc_metabolite["main_metabolite"].apply(
        lambda x: "metabolite:" + stable_hash(x)
    )
    rel_assoc_metabolite = rel_assoc_metabolite[["association_id", "metabolite_id"]].drop_duplicates()

    # 关联事实 -> Context
    rel_assoc_context = df[["association_id", "sample_source_tag_norm", "sample_country", "country"]].copy()
    rel_assoc_context["context_id"] = rel_assoc_context.apply(
        lambda r: "context:" + stable_hash(r["sample_source_tag_norm"], r["sample_country"], r["country"]),
        axis=1
    )
    rel_assoc_context = rel_assoc_context[["association_id", "context_id"]].drop_duplicates()

    # =========================
    # 导出 CSV
    # =========================
    save_csv(micro_df, "microorganisms.csv")
    save_csv(disease_df, "diseases.csv")
    save_csv(pub_df, "publications.csv")
    save_csv(pathway_df, "pathways.csv")
    save_csv(metabolite_df, "metabolites.csv")
    save_csv(context_df, "contexts.csv")
    save_csv(assoc_df, "associations.csv")

    save_csv(rel_micro_assoc, "rel_micro_assoc.csv")
    save_csv(rel_assoc_disease, "rel_assoc_disease.csv")
    save_csv(rel_pub_assoc, "rel_pub_assoc.csv")
    save_csv(rel_assoc_pathway, "rel_assoc_pathway.csv")
    save_csv(rel_assoc_metabolite, "rel_assoc_metabolite.csv")
    save_csv(rel_assoc_context, "rel_assoc_context.csv")

    print("\n[DONE] graph CSV export completed successfully.")


if __name__ == "__main__":
    main()
