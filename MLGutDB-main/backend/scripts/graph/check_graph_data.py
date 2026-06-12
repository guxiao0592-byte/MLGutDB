from pathlib import Path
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


# =========================
# 文件与字段规范
# =========================
CSV_SPECS = {
    "microorganisms.csv": {
        "required_columns": ["microorganism_id", "name", "canonical_name", "entity_type"],
        "primary_key": "microorganism_id",
    },
    "diseases.csv": {
        "required_columns": ["disease_id", "name"],
        "primary_key": "disease_id",
    },
    "publications.csv": {
        "required_columns": ["pubmed_id", "doi", "journal", "pubmed_url", "doi_url", "paper_country"],
        "primary_key": "pubmed_id",
    },
    "pathways.csv": {
        "required_columns": ["pathway_id", "name"],
        "primary_key": "pathway_id",
    },
    "metabolites.csv": {
        "required_columns": ["metabolite_id", "name"],
        "primary_key": "metabolite_id",
    },
    "contexts.csv": {
        "required_columns": ["context_id", "sample_source_tag", "sample_country", "country"],
        "primary_key": "context_id",
    },
    "associations.csv": {
        "required_columns": [
            "association_id",
            "ad_relation",
            "relative_abundance_change",
            "relevance_score",
            "experimental_evidence",
            "significance_level",
            "fold_change",
            "p_value",
            "created_at",
        ],
        "primary_key": "association_id",
    },
    "rel_micro_assoc.csv": {
        "required_columns": ["microorganism_id", "association_id"],
        "primary_key": None,
    },
    "rel_assoc_disease.csv": {
        "required_columns": ["association_id", "disease_id"],
        "primary_key": None,
    },
    "rel_pub_assoc.csv": {
        "required_columns": ["pubmed_id", "association_id"],
        "primary_key": None,
    },
    "rel_assoc_pathway.csv": {
        "required_columns": ["association_id", "pathway_id"],
        "primary_key": None,
    },
    "rel_assoc_metabolite.csv": {
        "required_columns": ["association_id", "metabolite_id"],
        "primary_key": None,
    },
    "rel_assoc_context.csv": {
        "required_columns": ["association_id", "context_id"],
        "primary_key": None,
    },
}


NODE_COUNT_QUERIES = {
    "microorganisms.csv": ("Microorganism", "MATCH (n:Microorganism) RETURN count(n) AS c"),
    "diseases.csv": ("Disease", "MATCH (n:Disease) RETURN count(n) AS c"),
    "publications.csv": ("Publication", "MATCH (n:Publication) RETURN count(n) AS c"),
    "pathways.csv": ("Pathway", "MATCH (n:Pathway) RETURN count(n) AS c"),
    "metabolites.csv": ("Metabolite", "MATCH (n:Metabolite) RETURN count(n) AS c"),
    "contexts.csv": ("ExperimentContext", "MATCH (n:ExperimentContext) RETURN count(n) AS c"),
    "associations.csv": ("Association", "MATCH (n:Association) RETURN count(n) AS c"),
}

REL_COUNT_QUERIES = {
    "rel_micro_assoc.csv": ("HAS_ASSOCIATION", "MATCH ()-[r:HAS_ASSOCIATION]->() RETURN count(r) AS c"),
    "rel_assoc_disease.csv": ("WITH_DISEASE", "MATCH ()-[r:WITH_DISEASE]->() RETURN count(r) AS c"),
    "rel_pub_assoc.csv": ("SUPPORTS", "MATCH ()-[r:SUPPORTS]->() RETURN count(r) AS c"),
    "rel_assoc_pathway.csv": ("INVOLVES_PATHWAY", "MATCH ()-[r:INVOLVES_PATHWAY]->() RETURN count(r) AS c"),
    "rel_assoc_metabolite.csv": ("INVOLVES_METABOLITE", "MATCH ()-[r:INVOLVES_METABOLITE]->() RETURN count(r) AS c"),
    "rel_assoc_context.csv": ("OBSERVED_IN", "MATCH ()-[r:OBSERVED_IN]->() RETURN count(r) AS c"),
}


# =========================
# 工具函数
# =========================
def read_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path)


def as_clean_str(x):
    if pd.isna(x):
        return ""
    s = str(x).strip()
    if s.lower() in {"nan", "none", "null"}:
        return ""
    return s


def print_title(title: str):
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def print_ok(msg: str):
    print(f"[OK] {msg}")


def print_warn(msg: str):
    print(f"[WARN] {msg}")


def print_error(msg: str):
    print(f"[ERROR] {msg}")


# =========================
# CSV 检查
# =========================
def check_csv_files():
    print_title("1. CHECK CSV FILES")
    csv_counts = {}
    success = True

    for filename, spec in CSV_SPECS.items():
        path = GRAPH_DIR / filename
        if not path.exists():
            print_error(f"Missing file: {path}")
            success = False
            continue

        try:
            df = read_csv(path)
        except Exception as e:
            print_error(f"Failed to read {filename}: {e}")
            success = False
            continue

        csv_counts[filename] = len(df)
        print_ok(f"{filename}: rows={len(df)}")

        # 字段检查
        missing_cols = [c for c in spec["required_columns"] if c not in df.columns]
        if missing_cols:
            print_error(f"{filename}: missing columns = {missing_cols}")
            success = False
        else:
            print_ok(f"{filename}: required columns present")

        # 主键检查
        pk = spec["primary_key"]
        if pk and pk in df.columns:
            pk_series = df[pk].apply(as_clean_str)

            empty_count = (pk_series == "").sum()
            dup_count = pk_series.duplicated().sum()

            if empty_count > 0:
                print_error(f"{filename}: primary key '{pk}' has empty values = {empty_count}")
                success = False
            else:
                print_ok(f"{filename}: primary key '{pk}' has no empty values")

            if dup_count > 0:
                print_error(f"{filename}: primary key '{pk}' has duplicates = {dup_count}")
                success = False
            else:
                print_ok(f"{filename}: primary key '{pk}' is unique")

    return success, csv_counts


# =========================
# 关系文件引用完整性检查
# =========================
def check_relationship_integrity():
    print_title("2. CHECK RELATIONSHIP INTEGRITY")
    success = True

    # 读节点主键集合
    node_keys = {}
    for filename, spec in CSV_SPECS.items():
        pk = spec["primary_key"]
        if pk is None:
            continue
        path = GRAPH_DIR / filename
        if not path.exists():
            continue
        df = read_csv(path)
        if pk in df.columns:
            node_keys[filename] = set(df[pk].apply(as_clean_str).tolist())

    relation_rules = [
        ("rel_micro_assoc.csv", "microorganism_id", "microorganisms.csv", "microorganism_id"),
        ("rel_micro_assoc.csv", "association_id", "associations.csv", "association_id"),

        ("rel_assoc_disease.csv", "association_id", "associations.csv", "association_id"),
        ("rel_assoc_disease.csv", "disease_id", "diseases.csv", "disease_id"),

        ("rel_pub_assoc.csv", "pubmed_id", "publications.csv", "pubmed_id"),
        ("rel_pub_assoc.csv", "association_id", "associations.csv", "association_id"),

        ("rel_assoc_pathway.csv", "association_id", "associations.csv", "association_id"),
        ("rel_assoc_pathway.csv", "pathway_id", "pathways.csv", "pathway_id"),

        ("rel_assoc_metabolite.csv", "association_id", "associations.csv", "association_id"),
        ("rel_assoc_metabolite.csv", "metabolite_id", "metabolites.csv", "metabolite_id"),

        ("rel_assoc_context.csv", "association_id", "associations.csv", "association_id"),
        ("rel_assoc_context.csv", "context_id", "contexts.csv", "context_id"),
    ]

    for rel_file, rel_col, node_file, node_pk in relation_rules:
        rel_path = GRAPH_DIR / rel_file
        node_path = GRAPH_DIR / node_file

        if not rel_path.exists() or not node_path.exists():
            print_warn(f"Skip integrity check for {rel_file}.{rel_col} -> {node_file}.{node_pk}")
            success = False
            continue

        rel_df = read_csv(rel_path)
        if rel_col not in rel_df.columns:
            print_error(f"{rel_file}: missing column '{rel_col}'")
            success = False
            continue

        valid_keys = node_keys.get(node_file, set())
        actual_keys = rel_df[rel_col].apply(as_clean_str)

        missing_refs = actual_keys[~actual_keys.isin(valid_keys)]
        missing_refs = missing_refs[missing_refs != ""]

        if len(missing_refs) > 0:
            print_error(
                f"{rel_file}: column '{rel_col}' has dangling references = {len(missing_refs)} "
                f"(target {node_file}.{node_pk})"
            )
            print(f"        sample bad refs: {missing_refs.head(5).tolist()}")
            success = False
        else:
            print_ok(f"{rel_file}: column '{rel_col}' references valid {node_file}.{node_pk}")

    return success


# =========================
# CSV 内部数量概览
# =========================
def summarize_csv_counts(csv_counts: dict):
    print_title("3. CSV ROW COUNT SUMMARY")
    for filename, count in csv_counts.items():
        print(f"{filename:<28} {count}")


# =========================
# Neo4j 检查
# =========================
def check_neo4j_counts(csv_counts: dict):
    print_title("4. CHECK NEO4J COUNTS")

    driver = None
    success = True

    try:
        driver = GraphDatabase.driver(
            NEO4J_URI,
            auth=(NEO4J_USER, NEO4J_PASSWORD)
        )

        with driver.session() as session:
            # 节点
            print("\n[Node Counts]")
            for filename, (label, query) in NODE_COUNT_QUERIES.items():
                csv_count = csv_counts.get(filename, None)
                neo_count = session.run(query).single()["c"]

                status = "OK" if csv_count == neo_count else "MISMATCH"
                print(f"{label:<20} CSV={csv_count:<6} Neo4j={neo_count:<6} {status}")

                if csv_count != neo_count:
                    success = False

            # 关系
            print("\n[Relationship Counts]")
            for filename, (rel_type, query) in REL_COUNT_QUERIES.items():
                csv_count = csv_counts.get(filename, None)
                neo_count = session.run(query).single()["c"]

                status = "OK" if csv_count == neo_count else "MISMATCH"
                print(f"{rel_type:<20} CSV={csv_count:<6} Neo4j={neo_count:<6} {status}")

                if csv_count != neo_count:
                    success = False

    except Exception as e:
        print_error(f"Neo4j check failed: {e}")
        success = False

    finally:
        if driver is not None:
            driver.close()

    return success


# =========================
# 抽样检查
# =========================
def sample_queries():
    print_title("5. SAMPLE CYPHER QUERIES")

    driver = None
    try:
        driver = GraphDatabase.driver(
            NEO4J_URI,
            auth=(NEO4J_USER, NEO4J_PASSWORD)
        )

        with driver.session() as session:
            q1 = """
            MATCH (m:Microorganism)-[:HAS_ASSOCIATION]->(a:Association)-[:WITH_DISEASE]->(d:Disease)
            RETURN m.name AS microorganism, a.ad_relation AS relation, d.name AS disease
            LIMIT 5
            """
            r1 = session.run(q1).data()
            print("[Sample associations]")
            for row in r1:
                print(row)

            q2 = """
            MATCH (p:Publication)-[:SUPPORTS]->(a:Association)
            RETURN p.pubmed_id AS pubmed_id, a.association_id AS association_id
            LIMIT 5
            """
            r2 = session.run(q2).data()
            print("\n[Sample publication supports]")
            for row in r2:
                print(row)

    except Exception as e:
        print_warn(f"Skip sample queries due to Neo4j issue: {e}")

    finally:
        if driver is not None:
            driver.close()


# =========================
# 主流程
# =========================
def main():
    print(f"[INFO] BASE_DIR   = {BASE_DIR}")
    print(f"[INFO] GRAPH_DIR  = {GRAPH_DIR}")
    print(f"[INFO] NEO4J_URI  = {NEO4J_URI}")

    csv_ok, csv_counts = check_csv_files()
    rel_ok = check_relationship_integrity()
    summarize_csv_counts(csv_counts)
    neo_ok = check_neo4j_counts(csv_counts)
    sample_queries()

    print_title("FINAL RESULT")
    if csv_ok and rel_ok and neo_ok:
        print("[PASS] CSV、关系引用、Neo4j 计数都通过检查。")
    else:
        print("[FAIL] 存在至少一项检查未通过，请根据上面的报错逐项修复。")


if __name__ == "__main__":
    main()
