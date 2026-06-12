from typing import Any, Dict, List, Optional
from neo4j import GraphDatabase


class GraphService:
    def __init__(self, uri: str, user: str, password: str):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        if self.driver:
            self.driver.close()

    def run_query(self, query: str, params: Optional[dict] = None) -> List[Dict[str, Any]]:
        with self.driver.session() as session:
            result = session.run(query, params or {})
            return [record.data() for record in result]

    def ping(self) -> bool:
        rows = self.run_query("RETURN 1 AS ok")
        return bool(rows and rows[0].get("ok") == 1)

    # =========================================================
    # 1. 基础搜索
    # =========================================================
    def find_microorganisms(self, keyword: str, limit: int = 20) -> List[Dict[str, Any]]:
        query = """
        MATCH (m:Microorganism)
        WHERE toLower(coalesce(m.name, '')) CONTAINS toLower($keyword)
           OR toLower(coalesce(m.canonical_name, '')) CONTAINS toLower($keyword)
           OR toLower(coalesce(m.microorganism_id, '')) CONTAINS toLower($keyword)
        RETURN
            m.microorganism_id AS microorganism_id,
            m.name AS name,
            m.canonical_name AS canonical_name,
            m.entity_type AS entity_type
        ORDER BY m.name
        LIMIT $limit
        """
        return self.run_query(query, {"keyword": keyword, "limit": limit})

    def find_pathways(self, keyword: str, limit: int = 20) -> List[Dict[str, Any]]:
        query = """
        MATCH (p:Pathway)
        WHERE toLower(coalesce(p.name, '')) CONTAINS toLower($keyword)
           OR toLower(coalesce(p.pathway_id, '')) CONTAINS toLower($keyword)
        RETURN
            p.pathway_id AS pathway_id,
            p.name AS name
        ORDER BY p.name
        LIMIT $limit
        """
        return self.run_query(query, {"keyword": keyword, "limit": limit})

    def find_metabolites(self, keyword: str, limit: int = 20) -> List[Dict[str, Any]]:
        query = """
        MATCH (m:Metabolite)
        WHERE toLower(coalesce(m.name, '')) CONTAINS toLower($keyword)
           OR toLower(coalesce(m.metabolite_id, '')) CONTAINS toLower($keyword)
        RETURN
            m.metabolite_id AS metabolite_id,
            m.name AS name
        ORDER BY m.name
        LIMIT $limit
        """
        return self.run_query(query, {"keyword": keyword, "limit": limit})

    # =========================================================
    # 2. 微生物详情
    # =========================================================
    def get_microorganism_detail_rows(self, microorganism_name: str) -> List[Dict[str, Any]]:
        query = """
        MATCH (m:Microorganism)
        WHERE m.name = $name OR m.canonical_name = $name

        OPTIONAL MATCH (m)-[:HAS_ASSOCIATION]->(a:Association)-[:WITH_DISEASE]->(d:Disease)
        OPTIONAL MATCH (a)-[:INVOLVES_PATHWAY]->(p:Pathway)
        OPTIONAL MATCH (a)-[:INVOLVES_METABOLITE]->(met:Metabolite)
        OPTIONAL MATCH (pub:Publication)-[:SUPPORTS]->(a)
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

            pub.pubmed_id AS pubmed_id,
            pub.doi AS doi,
            pub.journal AS journal,
            pub.pubmed_url AS pubmed_url,
            pub.doi_url AS doi_url,
            pub.paper_country AS paper_country,

            ctx.context_id AS context_id,
            ctx.sample_source_tag AS sample_source_tag,
            ctx.sample_country AS sample_country,
            ctx.country AS country
        ORDER BY a.relevance_score DESC
        """
        return self.run_query(query, {"name": microorganism_name})

    def get_microorganism_report(self, microorganism_name: str) -> Dict[str, Any]:
        rows = self.get_microorganism_detail_rows(microorganism_name)
        if not rows:
            return {
                "found": False,
                "microorganism": microorganism_name,
                "message": "No matching microorganism found."
            }

        base = rows[0]
        report = {
            "found": True,
            "entity_type": "microorganism",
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

    # =========================================================
    # 3. 通路详情
    # =========================================================
    def get_pathway_detail_rows(self, pathway_name: str) -> List[Dict[str, Any]]:
        query = """
        MATCH (p:Pathway)
        WHERE p.name = $name

        OPTIONAL MATCH (a:Association)-[:INVOLVES_PATHWAY]->(p)
        OPTIONAL MATCH (m:Microorganism)-[:HAS_ASSOCIATION]->(a)
        OPTIONAL MATCH (a)-[:WITH_DISEASE]->(d:Disease)
        OPTIONAL MATCH (a)-[:INVOLVES_METABOLITE]->(met:Metabolite)
        OPTIONAL MATCH (pub:Publication)-[:SUPPORTS]->(a)
        OPTIONAL MATCH (a)-[:OBSERVED_IN]->(ctx:ExperimentContext)

        RETURN
            p.pathway_id AS pathway_id,
            p.name AS pathway_name,

            a.association_id AS association_id,
            a.ad_relation AS ad_relation,
            a.relative_abundance_change AS relative_abundance_change,
            a.relevance_score AS relevance_score,
            a.experimental_evidence AS experimental_evidence,
            a.significance_level AS significance_level,
            a.fold_change AS fold_change,
            a.p_value AS p_value,
            a.created_at AS created_at,

            m.microorganism_id AS microorganism_id,
            m.name AS microorganism_name,
            m.canonical_name AS canonical_name,

            d.disease_id AS disease_id,
            d.name AS disease_name,

            met.metabolite_id AS metabolite_id,
            met.name AS metabolite_name,

            pub.pubmed_id AS pubmed_id,
            pub.doi AS doi,
            pub.journal AS journal,
            pub.pubmed_url AS pubmed_url,
            pub.doi_url AS doi_url,
            pub.paper_country AS paper_country,

            ctx.context_id AS context_id,
            ctx.sample_source_tag AS sample_source_tag,
            ctx.sample_country AS sample_country,
            ctx.country AS country
        ORDER BY a.relevance_score DESC
        """
        return self.run_query(query, {"name": pathway_name})

    def get_pathway_report(self, pathway_name: str) -> Dict[str, Any]:
        rows = self.get_pathway_detail_rows(pathway_name)
        if not rows:
            return {
                "found": False,
                "pathway": pathway_name,
                "message": "No matching pathway found."
            }

        base = rows[0]
        report = {
            "found": True,
            "entity_type": "pathway",
            "pathway": {
                "pathway_id": base.get("pathway_id"),
                "name": base.get("pathway_name"),
            },
            "microorganisms": [],
            "diseases": [],
            "associations": [],
            "metabolites": [],
            "publications": [],
            "contexts": [],
        }

        micro_seen = set()
        disease_seen = set()
        assoc_seen = set()
        metabolite_seen = set()
        publication_seen = set()
        context_seen = set()

        for r in rows:
            if r.get("microorganism_id") and r["microorganism_id"] not in micro_seen:
                report["microorganisms"].append({
                    "microorganism_id": r.get("microorganism_id"),
                    "name": r.get("microorganism_name"),
                    "canonical_name": r.get("canonical_name"),
                })
                micro_seen.add(r["microorganism_id"])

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

    # =========================================================
    # 4. 代谢物详情
    # =========================================================
    def get_metabolite_detail_rows(self, metabolite_name: str) -> List[Dict[str, Any]]:
        query = """
        MATCH (met:Metabolite)
        WHERE met.name = $name

        OPTIONAL MATCH (a:Association)-[:INVOLVES_METABOLITE]->(met)
        OPTIONAL MATCH (m:Microorganism)-[:HAS_ASSOCIATION]->(a)
        OPTIONAL MATCH (a)-[:WITH_DISEASE]->(d:Disease)
        OPTIONAL MATCH (a)-[:INVOLVES_PATHWAY]->(p:Pathway)
        OPTIONAL MATCH (pub:Publication)-[:SUPPORTS]->(a)
        OPTIONAL MATCH (a)-[:OBSERVED_IN]->(ctx:ExperimentContext)

        RETURN
            met.metabolite_id AS metabolite_id,
            met.name AS metabolite_name,

            a.association_id AS association_id,
            a.ad_relation AS ad_relation,
            a.relative_abundance_change AS relative_abundance_change,
            a.relevance_score AS relevance_score,
            a.experimental_evidence AS experimental_evidence,
            a.significance_level AS significance_level,
            a.fold_change AS fold_change,
            a.p_value AS p_value,
            a.created_at AS created_at,

            m.microorganism_id AS microorganism_id,
            m.name AS microorganism_name,
            m.canonical_name AS canonical_name,

            d.disease_id AS disease_id,
            d.name AS disease_name,

            p.pathway_id AS pathway_id,
            p.name AS pathway_name,

            pub.pubmed_id AS pubmed_id,
            pub.doi AS doi,
            pub.journal AS journal,
            pub.pubmed_url AS pubmed_url,
            pub.doi_url AS doi_url,
            pub.paper_country AS paper_country,

            ctx.context_id AS context_id,
            ctx.sample_source_tag AS sample_source_tag,
            ctx.sample_country AS sample_country,
            ctx.country AS country
        ORDER BY a.relevance_score DESC
        """
        return self.run_query(query, {"name": metabolite_name})

    def get_metabolite_report(self, metabolite_name: str) -> Dict[str, Any]:
        rows = self.get_metabolite_detail_rows(metabolite_name)
        if not rows:
            return {
                "found": False,
                "metabolite": metabolite_name,
                "message": "No matching metabolite found."
            }

        base = rows[0]
        report = {
            "found": True,
            "entity_type": "metabolite",
            "metabolite": {
                "metabolite_id": base.get("metabolite_id"),
                "name": base.get("metabolite_name"),
            },
            "microorganisms": [],
            "diseases": [],
            "associations": [],
            "pathways": [],
            "publications": [],
            "contexts": [],
        }

        micro_seen = set()
        disease_seen = set()
        assoc_seen = set()
        pathway_seen = set()
        publication_seen = set()
        context_seen = set()

        for r in rows:
            if r.get("microorganism_id") and r["microorganism_id"] not in micro_seen:
                report["microorganisms"].append({
                    "microorganism_id": r.get("microorganism_id"),
                    "name": r.get("microorganism_name"),
                    "canonical_name": r.get("canonical_name"),
                })
                micro_seen.add(r["microorganism_id"])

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

    # =========================================================
    # 5. 排行与筛选
    # =========================================================
    def get_top_promoting_microorganisms(self, limit: int = 20) -> List[Dict[str, Any]]:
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

    def get_top_inhibiting_microorganisms(self, limit: int = 20) -> List[Dict[str, Any]]:
        query = """
        MATCH (m:Microorganism)-[:HAS_ASSOCIATION]->(a:Association)-[:WITH_DISEASE]->(:Disease)
        WHERE a.ad_relation = 'inhibits'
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

    # =========================================================
    # 6. 通路/代谢物反查微生物
    # =========================================================
    def get_microorganisms_by_metabolite(self, metabolite_keyword: str, limit: int = 30) -> List[Dict[str, Any]]:
        query = """
        MATCH (m:Microorganism)-[:HAS_ASSOCIATION]->(a:Association)-[:INVOLVES_METABOLITE]->(met:Metabolite)
        WHERE toLower(met.name) CONTAINS toLower($keyword)
        OPTIONAL MATCH (a)-[:WITH_DISEASE]->(d:Disease)
        RETURN
            met.name AS metabolite_name,
            m.name AS microorganism_name,
            m.microorganism_id AS microorganism_id,
            a.association_id AS association_id,
            a.ad_relation AS ad_relation,
            a.relative_abundance_change AS relative_abundance_change,
            a.relevance_score AS relevance_score,
            d.name AS disease_name
        ORDER BY a.relevance_score DESC
        LIMIT $limit
        """
        return self.run_query(query, {"keyword": metabolite_keyword, "limit": limit})

    def get_microorganisms_by_pathway(self, pathway_keyword: str, limit: int = 30) -> List[Dict[str, Any]]:
        query = """
        MATCH (m:Microorganism)-[:HAS_ASSOCIATION]->(a:Association)-[:INVOLVES_PATHWAY]->(p:Pathway)
        WHERE toLower(p.name) CONTAINS toLower($keyword)
        OPTIONAL MATCH (a)-[:WITH_DISEASE]->(d:Disease)
        RETURN
            p.name AS pathway_name,
            m.name AS microorganism_name,
            m.microorganism_id AS microorganism_id,
            a.association_id AS association_id,
            a.ad_relation AS ad_relation,
            a.relative_abundance_change AS relative_abundance_change,
            a.relevance_score AS relevance_score,
            d.name AS disease_name
        ORDER BY a.relevance_score DESC
        LIMIT $limit
        """
        return self.run_query(query, {"keyword": pathway_keyword, "limit": limit})

    # =========================================================
    # 7. 子图查询
    # =========================================================
    def get_microorganism_subgraph(self, microorganism_name: str, limit_per_type: int = 20) -> Dict[str, Any]:
        report = self.get_microorganism_report(microorganism_name)
        if not report.get("found"):
            return {
                "found": False,
                "entity": microorganism_name,
                "message": "No subgraph found."
            }

        nodes = []
        edges = []

        micro = report["microorganism"]
        micro_node_id = micro["microorganism_id"]

        nodes.append({
            "id": micro_node_id,
            "label": "Microorganism",
            "name": micro.get("name"),
        })

        for a in report.get("associations", [])[:limit_per_type]:
            aid = a["association_id"]
            nodes.append({
                "id": aid,
                "label": "Association",
                "name": a.get("association_id"),
                "properties": a,
            })
            edges.append({
                "source": micro_node_id,
                "target": aid,
                "type": "HAS_ASSOCIATION",
            })

        for d in report.get("diseases", [])[:limit_per_type]:
            did = d["disease_id"]
            nodes.append({
                "id": did,
                "label": "Disease",
                "name": d.get("disease_name"),
            })
            for a in report.get("associations", [])[:limit_per_type]:
                edges.append({
                    "source": a["association_id"],
                    "target": did,
                    "type": "WITH_DISEASE",
                })

        for p in report.get("pathways", [])[:limit_per_type]:
            pid = p["pathway_id"]
            nodes.append({
                "id": pid,
                "label": "Pathway",
                "name": p.get("pathway_name"),
            })
            for a in report.get("associations", [])[:limit_per_type]:
                edges.append({
                    "source": a["association_id"],
                    "target": pid,
                    "type": "INVOLVES_PATHWAY",
                })

        for m in report.get("metabolites", [])[:limit_per_type]:
            mid = m["metabolite_id"]
            nodes.append({
                "id": mid,
                "label": "Metabolite",
                "name": m.get("metabolite_name"),
            })
            for a in report.get("associations", [])[:limit_per_type]:
                edges.append({
                    "source": a["association_id"],
                    "target": mid,
                    "type": "INVOLVES_METABOLITE",
                })

        for pub in report.get("publications", [])[:limit_per_type]:
            pid = pub["pubmed_id"]
            nodes.append({
                "id": pid,
                "label": "Publication",
                "name": pub.get("pubmed_id"),
                "properties": pub,
            })
            for a in report.get("associations", [])[:limit_per_type]:
                edges.append({
                    "source": pid,
                    "target": a["association_id"],
                    "type": "SUPPORTS",
                })

        for ctx in report.get("contexts", [])[:limit_per_type]:
            cid = ctx["context_id"]
            nodes.append({
                "id": cid,
                "label": "ExperimentContext",
                "name": ctx.get("context_id"),
                "properties": ctx,
            })
            for a in report.get("associations", [])[:limit_per_type]:
                edges.append({
                    "source": a["association_id"],
                    "target": cid,
                    "type": "OBSERVED_IN",
                })

        # 去重
        node_seen = set()
        dedup_nodes = []
        for n in nodes:
            if n["id"] not in node_seen:
                node_seen.add(n["id"])
                dedup_nodes.append(n)

        edge_seen = set()
        dedup_edges = []
        for e in edges:
            k = (e["source"], e["target"], e["type"])
            if k not in edge_seen:
                edge_seen.add(k)
                dedup_edges.append(e)

        return {
            "found": True,
            "entity_type": "microorganism",
            "entity_name": microorganism_name,
            "nodes": dedup_nodes,
            "edges": dedup_edges,
        }

    # =========================================================
    # 8. 混合检索：给 RAG / API 用
    # =========================================================
    def resolve_entities(self, keyword: str, limit: int = 10) -> Dict[str, List[Dict[str, Any]]]:
        return {
            "microorganisms": self.find_microorganisms(keyword, limit),
            "pathways": self.find_pathways(keyword, limit),
            "metabolites": self.find_metabolites(keyword, limit),
        }

    def get_entity_report(self, entity_type: str, name: str) -> Dict[str, Any]:
        entity_type = (entity_type or "").lower()

        if entity_type == "microorganism":
            return self.get_microorganism_report(name)
        if entity_type == "pathway":
            return self.get_pathway_report(name)
        if entity_type == "metabolite":
            return self.get_metabolite_report(name)

        return {
            "found": False,
            "entity_type": entity_type,
            "name": name,
            "message": f"Unsupported entity_type: {entity_type}"
        }
