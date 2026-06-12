from pathlib import Path
import os
from neo4j import GraphDatabase
import json
import argparse
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config_loader import load_env_file

load_env_file(override=True)


# =========================
# 基础配置
# =========================
BASE_DIR = PROJECT_ROOT.parent / "project_graph"

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "")


# =========================
# Neo4j 客户端
# =========================
class GraphQueryService:
    def __init__(self, uri: str, user: str, password: str):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        if self.driver:
            self.driver.close()

    def run_query(self, query: str, params: dict | None = None):
        with self.driver.session() as session:
            result = session.run(query, params or {})
            return [record.data() for record in result]

    # -------------------------
    # 1. 按名称模糊查询微生物
    # -------------------------
    def find_microorganisms(self, keyword: str, limit: int = 20):
        query = """
        MATCH (m:Microorganism)
        WHERE toLower(m.name) CONTAINS toLower($keyword)
           OR toLower(m.canonical_name) CONTAINS toLower($keyword)
           OR toLower(m.microorganism_id) CONTAINS toLower($keyword)
        RETURN m.microorganism_id AS microorganism_id,
               m.name AS name,
               m.canonical_name AS canonical_name,
               m.entity_type AS entity_type
        ORDER BY m.name
        LIMIT $limit
        """
        return self.run_query(query, {"keyword": keyword, "limit": limit})

    # -------------------------
    # 2. 查询某微生物的完整详情
    # -------------------------
    def get_microorganism_detail(self, microorganism_name: str):
        query = """
        MATCH (m:Microorganism)
        WHERE m.name = $name OR m.canonical_name = $name

        OPTIONAL MATCH (m)-[:HAS_ASSOCIATION]->(a:Association)-[:WITH_DISEASE]->(d:Disease)
        OPTIONAL MATCH (a)-[:INVOLVES_PATHWAY]->(p:Pathway)
        OPTIONAL MATCH (a)-[:INVOLVES_METABOLITE]->(met:Metabolite)
        OPTIONAL MATCH (ppr:Publication)-[:SUPPORTS]->(a)
        OPTIONAL MATCH (a)-[:OBSERVED_IN]->(ctx:ExperimentContext)

        RETURN
            m.microorganism_id AS microorganism_id,
            m.name AS microorganism_name,
            m.canonical_name AS canonical_name,

            a.association_id AS association_id,
            a.ad_relation AS ad_relation,
            a.relative_abundance_change AS relative_abundance_change,
            a.relevance_score AS relevance_score,
            a.experimental_evidence AS experimental_evidence,
            a.significance_level AS significance_level,
            a.fold_change AS fold_change,
            a.p_value AS p_value,
            a.created_at AS created_at,

            d.disease_id AS disease_id,
            d.name AS disease_name,

            p.pathway_id AS pathway_id,
            p.name AS pathway_name,

            met.metabolite_id AS metabolite_id,
            met.name AS metabolite_name,

            ppr.pubmed_id AS pubmed_id,
            ppr.doi AS doi,
            ppr.journal AS journal,
            ppr.pubmed_url AS pubmed_url,
            ppr.doi_url AS doi_url,
            ppr.paper_country AS paper_country,

            ctx.context_id AS context_id,
            ctx.sample_source_tag AS sample_source_tag,
            ctx.sample_country AS sample_country,
            ctx.country AS country
        ORDER BY a.relevance_score DESC
        """
        return self.run_query(query, {"name": microorganism_name})

    # -------------------------
    # 3. 聚合成结构化结果
    # -------------------------
    def get_microorganism_report(self, microorganism_name: str):
        rows = self.get_microorganism_detail(microorganism_name)

        if not rows:
            return {
                "found": False,
                "microorganism": microorganism_name,
                "message": "No matching microorganism found."
            }

        base = rows[0]
        report = {
            "found": True,
            "microorganism": {
                "microorganism_id": base.get("microorganism_id"),
                "name": base.get("microorganism_name"),
                "canonical_name": base.get("canonical_name"),
            },
            "diseases": [],
            "associations": [],
            "pathways": [],
            "metabolites": [],
            "publications": [],
            "contexts": []
        }

        disease_seen = set()
        assoc_seen = set()
        pathway_seen = set()
        metabolite_seen = set()
        publication_seen = set()
        context_seen = set()

        for r in rows:
            if r.get("disease_id") and r["disease_id"] not in disease_seen:
                report["diseases"].append({
                    "disease_id": r.get("disease_id"),
                    "disease_name": r.get("disease_name"),
                })
                disease_seen.add(r["disease_id"])

            if r.get("association_id") and r["association_id"] not in assoc_seen:
                report["associations"].append({
                    "association_id": r.get("association_id"),
                    "ad_relation": r.get("ad_relation"),
                    "relative_abundance_change": r.get("relative_abundance_change"),
                    "relevance_score": r.get("relevance_score"),
                    "experimental_evidence": r.get("experimental_evidence"),
                    "significance_level": r.get("significance_level"),
                    "fold_change": r.get("fold_change"),
                    "p_value": r.get("p_value"),
                    "created_at": r.get("created_at"),
                })
                assoc_seen.add(r["association_id"])

            if r.get("pathway_id") and r["pathway_id"] not in pathway_seen:
                report["pathways"].append({
                    "pathway_id": r.get("pathway_id"),
                    "pathway_name": r.get("pathway_name"),
                })
                pathway_seen.add(r["pathway_id"])

            if r.get("metabolite_id") and r["metabolite_id"] not in metabolite_seen:
                report["metabolites"].append({
                    "metabolite_id": r.get("metabolite_id"),
                    "metabolite_name": r.get("metabolite_name"),
                })
                metabolite_seen.add(r["metabolite_id"])

            if r.get("pubmed_id") and r["pubmed_id"] not in publication_seen:
                report["publications"].append({
                    "pubmed_id": r.get("pubmed_id"),
                    "doi": r.get("doi"),
                    "journal": r.get("journal"),
                    "pubmed_url": r.get("pubmed_url"),
                    "doi_url": r.get("doi_url"),
                    "paper_country": r.get("paper_country"),
                })
                publication_seen.add(r["pubmed_id"])

            if r.get("context_id") and r["context_id"] not in context_seen:
                report["contexts"].append({
                    "context_id": r.get("context_id"),
                    "sample_source_tag": r.get("sample_source_tag"),
                    "sample_country": r.get("sample_country"),
                    "country": r.get("country"),
                })
                context_seen.add(r["context_id"])

        return report

    # -------------------------
    # 4. 查高可信“促进AD”的微生物
    # -------------------------
    def get_top_promoting_microorganisms(self, limit: int = 20):
        query = """
        MATCH (m:Microorganism)-[:HAS_ASSOCIATION]->(a:Association)-[:WITH_DISEASE]->(:Disease)
        WHERE a.ad_relation = 'promotes'
          AND a.experimental_evidence IN ['direct', 'observational']
        RETURN
            m.microorganism_id AS microorganism_id,
            m.name AS microorganism_name,
            a.association_id AS association_id,
            a.ad_relation AS ad_relation,
            a.relative_abundance_change AS relative_abundance_change,
            a.relevance_score AS relevance_score,
            a.experimental_evidence AS experimental_evidence,
            a.significance_level AS significance_level
        ORDER BY a.relevance_score DESC
        LIMIT $limit
        """
        return self.run_query(query, {"limit": limit})

    # -------------------------
    # 5. 查某代谢物相关微生物
    # -------------------------
    def get_microorganisms_by_metabolite(self, metabolite_keyword: str, limit: int = 30):
        query = """
        MATCH (m:Microorganism)-[:HAS_ASSOCIATION]->(a:Association)-[:INVOLVES_METABOLITE]->(met:Metabolite)
        WHERE toLower(met.name) CONTAINS toLower($keyword)
        OPTIONAL MATCH (a)-[:WITH_DISEASE]->(d:Disease)
        RETURN
            met.name AS metabolite_name,
            m.name AS microorganism_name,
            a.ad_relation AS ad_relation,
            a.relative_abundance_change AS relative_abundance_change,
            a.relevance_score AS relevance_score,
            d.name AS disease_name
        ORDER BY a.relevance_score DESC
        LIMIT $limit
        """
        return self.run_query(query, {"keyword": metabolite_keyword, "limit": limit})

    # -------------------------
    # 6. 查某通路相关微生物
    # -------------------------
    def get_microorganisms_by_pathway(self, pathway_keyword: str, limit: int = 30):
        query = """
        MATCH (m:Microorganism)-[:HAS_ASSOCIATION]->(a:Association)-[:INVOLVES_PATHWAY]->(p:Pathway)
        WHERE toLower(p.name) CONTAINS toLower($keyword)
        OPTIONAL MATCH (a)-[:WITH_DISEASE]->(d:Disease)
        RETURN
            p.name AS pathway_name,
            m.name AS microorganism_name,
            a.ad_relation AS ad_relation,
            a.relative_abundance_change AS relative_abundance_change,
            a.relevance_score AS relevance_score,
            d.name AS disease_name
        ORDER BY a.relevance_score DESC
        LIMIT $limit
        """
        return self.run_query(query, {"keyword": pathway_keyword, "limit": limit})


# =========================
# 打印工具
# =========================
def pretty_print(data):
    print(json.dumps(data, ensure_ascii=False, indent=2))


# =========================
# CLI
# =========================
def main():
    parser = argparse.ArgumentParser(description="Query Alzheimer microbiome knowledge graph")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # find
    p_find = subparsers.add_parser("find", help="Fuzzy find microorganisms")
    p_find.add_argument("--keyword", required=True, help="microorganism keyword")
    p_find.add_argument("--limit", type=int, default=20)

    # detail
    p_detail = subparsers.add_parser("detail", help="Get microorganism detail report")
    p_detail.add_argument("--name", required=True, help="exact microorganism name")

    # top-promotes
    p_top = subparsers.add_parser("top-promotes", help="Top microorganisms promoting AD")
    p_top.add_argument("--limit", type=int, default=20)

    # metabolite
    p_met = subparsers.add_parser("metabolite", help="Find microorganisms by metabolite")
    p_met.add_argument("--keyword", required=True, help="metabolite keyword")
    p_met.add_argument("--limit", type=int, default=30)

    # pathway
    p_path = subparsers.add_parser("pathway", help="Find microorganisms by pathway")
    p_path.add_argument("--keyword", required=True, help="pathway keyword")
    p_path.add_argument("--limit", type=int, default=30)

    args = parser.parse_args()

    service = GraphQueryService(
        uri=NEO4J_URI,
        user=NEO4J_USER,
        password=NEO4J_PASSWORD
    )

    try:
        if args.command == "find":
            result = service.find_microorganisms(args.keyword, args.limit)
            pretty_print(result)

        elif args.command == "detail":
            result = service.get_microorganism_report(args.name)
            pretty_print(result)

        elif args.command == "top-promotes":
            result = service.get_top_promoting_microorganisms(args.limit)
            pretty_print(result)

        elif args.command == "metabolite":
            result = service.get_microorganisms_by_metabolite(args.keyword, args.limit)
            pretty_print(result)

        elif args.command == "pathway":
            result = service.get_microorganisms_by_pathway(args.keyword, args.limit)
            pretty_print(result)

    finally:
        service.close()


if __name__ == "__main__":
    main()
