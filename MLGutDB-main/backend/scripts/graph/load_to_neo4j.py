from pathlib import Path
import math
import os
import pandas as pd
from neo4j import GraphDatabase
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config_loader import load_env_file

load_env_file(override=True)

# =========================
# 基础配置
# =========================
RESOURCE_DIR = PROJECT_ROOT.parent / "project_graph"
GRAPH_DIR = RESOURCE_DIR / "graph_export"

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "")

BATCH_SIZE = 500

driver = GraphDatabase.driver(
    NEO4J_URI,
    auth=(NEO4J_USER, NEO4J_PASSWORD)
)


# =========================
# 工具函数
# =========================
def safe_str(x):
    if x is None:
        return ""
    if isinstance(x, float) and math.isnan(x):
        return ""
    s = str(x).strip()
    if s.lower() in {"nan", "none", "null"}:
        return ""
    return s


def safe_float(x):
    if x is None:
        return None
    try:
        if pd.isna(x):
            return None
    except Exception:
        pass
    s = safe_str(x)
    if s == "":
        return None
    try:
        return float(s)
    except ValueError:
        return None


def read_csv_records(filename: str):
    path = GRAPH_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {path}")

    df = pd.read_csv(path)

    # 统一清洗
    records = []
    for row in df.to_dict("records"):
        cleaned = {}
        for k, v in row.items():
            # 尝试保留数值
            if isinstance(v, (int, float)) and not pd.isna(v):
                cleaned[k] = v
            else:
                cleaned[k] = safe_str(v)
        records.append(cleaned)

    return records


def chunked(records, batch_size=BATCH_SIZE):
    for i in range(0, len(records), batch_size):
        yield records[i:i + batch_size]


def run_query(query: str, rows: list, desc: str = ""):
    total = len(rows)
    if total == 0:
        print(f"[SKIP] {desc}: no rows")
        return

    with driver.session() as session:
        for idx, batch in enumerate(chunked(rows), start=1):
            session.run(query, rows=batch)
            print(f"[OK] {desc}: batch {idx}, rows={len(batch)}")


def create_constraints():
    queries = [
        """
        CREATE CONSTRAINT micro_id IF NOT EXISTS
        FOR (n:Microorganism) REQUIRE n.microorganism_id IS UNIQUE
        """,
        """
        CREATE CONSTRAINT disease_id IF NOT EXISTS
        FOR (n:Disease) REQUIRE n.disease_id IS UNIQUE
        """,
        """
        CREATE CONSTRAINT pub_id IF NOT EXISTS
        FOR (n:Publication) REQUIRE n.pubmed_id IS UNIQUE
        """,
        """
        CREATE CONSTRAINT assoc_id IF NOT EXISTS
        FOR (n:Association) REQUIRE n.association_id IS UNIQUE
        """,
        """
        CREATE CONSTRAINT pathway_id IF NOT EXISTS
        FOR (n:Pathway) REQUIRE n.pathway_id IS UNIQUE
        """,
        """
        CREATE CONSTRAINT metabolite_id IF NOT EXISTS
        FOR (n:Metabolite) REQUIRE n.metabolite_id IS UNIQUE
        """,
        """
        CREATE CONSTRAINT context_id IF NOT EXISTS
        FOR (n:ExperimentContext) REQUIRE n.context_id IS UNIQUE
        """
    ]

    with driver.session() as session:
        for q in queries:
            session.run(q)
    print("[OK] Constraints created.")


# =========================
# 节点导入
# =========================
def load_microorganisms():
    rows = read_csv_records("microorganisms.csv")
    query = """
    UNWIND $rows AS row
    MERGE (n:Microorganism {microorganism_id: row.microorganism_id})
    SET n.name = row.name,
        n.canonical_name = row.canonical_name,
        n.entity_type = row.entity_type
    """
    run_query(query, rows, "Load Microorganism")


def load_diseases():
    rows = read_csv_records("diseases.csv")
    query = """
    UNWIND $rows AS row
    MERGE (n:Disease {disease_id: row.disease_id})
    SET n.name = row.name
    """
    run_query(query, rows, "Load Disease")


def load_publications():
    rows = read_csv_records("publications.csv")
    query = """
    UNWIND $rows AS row
    MERGE (n:Publication {pubmed_id: row.pubmed_id})
    SET n.doi = row.doi,
        n.journal = row.journal,
        n.pubmed_url = row.pubmed_url,
        n.doi_url = row.doi_url,
        n.paper_country = row.paper_country
    """
    run_query(query, rows, "Load Publication")


def load_pathways():
    rows = read_csv_records("pathways.csv")
    query = """
    UNWIND $rows AS row
    MERGE (n:Pathway {pathway_id: row.pathway_id})
    SET n.name = row.name
    """
    run_query(query, rows, "Load Pathway")


def load_metabolites():
    rows = read_csv_records("metabolites.csv")
    query = """
    UNWIND $rows AS row
    MERGE (n:Metabolite {metabolite_id: row.metabolite_id})
    SET n.name = row.name
    """
    run_query(query, rows, "Load Metabolite")


def load_contexts():
    rows = read_csv_records("contexts.csv")
    query = """
    UNWIND $rows AS row
    MERGE (n:ExperimentContext {context_id: row.context_id})
    SET n.sample_source_tag = row.sample_source_tag,
        n.sample_country = row.sample_country,
        n.country = row.country
    """
    run_query(query, rows, "Load ExperimentContext")


def load_associations():
    raw_rows = read_csv_records("associations.csv")
    rows = []
    for r in raw_rows:
        rows.append({
            "association_id": safe_str(r.get("association_id")),
            "ad_relation": safe_str(r.get("ad_relation")),
            "relative_abundance_change": safe_str(r.get("relative_abundance_change")),
            "relevance_score": safe_float(r.get("relevance_score")),
            "experimental_evidence": safe_str(r.get("experimental_evidence")),
            "significance_level": safe_str(r.get("significance_level")),
            "fold_change": safe_str(r.get("fold_change")),
            "p_value": safe_str(r.get("p_value")),
            "created_at": safe_str(r.get("created_at")),
        })

    query = """
    UNWIND $rows AS row
    MERGE (n:Association {association_id: row.association_id})
    SET n.ad_relation = row.ad_relation,
        n.relative_abundance_change = row.relative_abundance_change,
        n.relevance_score = row.relevance_score,
        n.experimental_evidence = row.experimental_evidence,
        n.significance_level = row.significance_level,
        n.fold_change = row.fold_change,
        n.p_value = row.p_value,
        n.created_at = row.created_at
    """
    run_query(query, rows, "Load Association")


# =========================
# 关系导入
# =========================
def load_rel_micro_assoc():
    rows = read_csv_records("rel_micro_assoc.csv")
    query = """
    UNWIND $rows AS row
    MATCH (a:Microorganism {microorganism_id: row.microorganism_id})
    MATCH (b:Association {association_id: row.association_id})
    MERGE (a)-[:HAS_ASSOCIATION]->(b)
    """
    run_query(query, rows, "Load HAS_ASSOCIATION")


def load_rel_assoc_disease():
    rows = read_csv_records("rel_assoc_disease.csv")
    query = """
    UNWIND $rows AS row
    MATCH (a:Association {association_id: row.association_id})
    MATCH (b:Disease {disease_id: row.disease_id})
    MERGE (a)-[:WITH_DISEASE]->(b)
    """
    run_query(query, rows, "Load WITH_DISEASE")


def load_rel_pub_assoc():
    rows = read_csv_records("rel_pub_assoc.csv")
    query = """
    UNWIND $rows AS row
    MATCH (a:Publication {pubmed_id: row.pubmed_id})
    MATCH (b:Association {association_id: row.association_id})
    MERGE (a)-[:SUPPORTS]->(b)
    """
    run_query(query, rows, "Load SUPPORTS")


def load_rel_assoc_pathway():
    rows = read_csv_records("rel_assoc_pathway.csv")
    query = """
    UNWIND $rows AS row
    MATCH (a:Association {association_id: row.association_id})
    MATCH (b:Pathway {pathway_id: row.pathway_id})
    MERGE (a)-[:INVOLVES_PATHWAY]->(b)
    """
    run_query(query, rows, "Load INVOLVES_PATHWAY")


def load_rel_assoc_metabolite():
    rows = read_csv_records("rel_assoc_metabolite.csv")
    query = """
    UNWIND $rows AS row
    MATCH (a:Association {association_id: row.association_id})
    MATCH (b:Metabolite {metabolite_id: row.metabolite_id})
    MERGE (a)-[:INVOLVES_METABOLITE]->(b)
    """
    run_query(query, rows, "Load INVOLVES_METABOLITE")


def load_rel_assoc_context():
    rows = read_csv_records("rel_assoc_context.csv")
    query = """
    UNWIND $rows AS row
    MATCH (a:Association {association_id: row.association_id})
    MATCH (b:ExperimentContext {context_id: row.context_id})
    MERGE (a)-[:OBSERVED_IN]->(b)
    """
    run_query(query, rows, "Load OBSERVED_IN")


# =========================
# 验证
# =========================
def verify_counts():
    queries = {
        "Microorganism": "MATCH (n:Microorganism) RETURN count(n) AS c",
        "Disease": "MATCH (n:Disease) RETURN count(n) AS c",
        "Publication": "MATCH (n:Publication) RETURN count(n) AS c",
        "Pathway": "MATCH (n:Pathway) RETURN count(n) AS c",
        "Metabolite": "MATCH (n:Metabolite) RETURN count(n) AS c",
        "ExperimentContext": "MATCH (n:ExperimentContext) RETURN count(n) AS c",
        "Association": "MATCH (n:Association) RETURN count(n) AS c",
        "HAS_ASSOCIATION": "MATCH ()-[r:HAS_ASSOCIATION]->() RETURN count(r) AS c",
        "WITH_DISEASE": "MATCH ()-[r:WITH_DISEASE]->() RETURN count(r) AS c",
        "SUPPORTS": "MATCH ()-[r:SUPPORTS]->() RETURN count(r) AS c",
        "INVOLVES_PATHWAY": "MATCH ()-[r:INVOLVES_PATHWAY]->() RETURN count(r) AS c",
        "INVOLVES_METABOLITE": "MATCH ()-[r:INVOLVES_METABOLITE]->() RETURN count(r) AS c",
        "OBSERVED_IN": "MATCH ()-[r:OBSERVED_IN]->() RETURN count(r) AS c",
    }

    with driver.session() as session:
        print("\n===== Verify Counts =====")
        for name, q in queries.items():
            result = session.run(q).single()
            print(f"{name}: {result['c']}")
        print("=========================\n")


# =========================
# 主流程
# =========================
def main():
    print(f"[INFO] BASE_DIR   = {BASE_DIR}")
    print(f"[INFO] GRAPH_DIR  = {GRAPH_DIR}")
    print(f"[INFO] NEO4J_URI  = {NEO4J_URI}")

    try:
        create_constraints()

        # 先导节点
        load_microorganisms()
        load_diseases()
        load_publications()
        load_pathways()
        load_metabolites()
        load_contexts()
        load_associations()

        # 再导关系
        load_rel_micro_assoc()
        load_rel_assoc_disease()
        load_rel_pub_assoc()
        load_rel_assoc_pathway()
        load_rel_assoc_metabolite()
        load_rel_assoc_context()

        verify_counts()
        print("[DONE] All nodes and relationships loaded successfully.")

    finally:
        driver.close()


if __name__ == "__main__":
    main()
