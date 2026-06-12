from typing import Any, Dict, List


class AdviceEngine:
    """
    基于 graph_service.get_microorganism_report() 的结果做规则化分析，
    生成：
    - 总体结论
    - 证据强度
    - 冲突分析
    - 机制摘要
    - 研究建议
    """

    def _safe_float(self, x):
        if x is None:
            return None
        try:
            return float(x)
        except Exception:
            return None

    def _normalize_relation(self, x: str) -> str:
        if not x:
            return "unknown"
        x = str(x).strip().lower()
        if x in {"promote", "promotes"}:
            return "promotes"
        if x in {"inhibit", "inhibits"}:
            return "inhibits"
        if x in {"associate", "associated"}:
            return "associated"
        return x

    def _score_association(self, assoc: Dict[str, Any]) -> float:
        """
        给单条 association 打分，用于估算证据强弱。
        可后续替换成更复杂的证据模型。
        """
        score = 0.0

        relevance = self._safe_float(assoc.get("relevance_score"))
        if relevance is not None:
            score += min(relevance / 20.0, 5.0)

        sig = str(assoc.get("significance_level") or "").lower()
        if sig == "significant":
            score += 2.0
        elif sig == "not_significant":
            score -= 1.0

        evidence = str(assoc.get("experimental_evidence") or "").lower()
        if evidence == "direct":
            score += 3.0
        elif evidence == "observational":
            score += 1.5
        elif evidence == "indirect":
            score += 1.0
        elif evidence == "review_only":
            score += 0.5

        p_value = assoc.get("p_value")
        try:
            pv = float(p_value)
            if pv < 0.001:
                score += 2.0
            elif pv < 0.05:
                score += 1.0
        except Exception:
            pass

        return round(score, 2)

    def _evidence_strength_label(self, avg_score: float, assoc_count: int) -> str:
        if assoc_count == 0:
            return "insufficient"

        if avg_score >= 7:
            return "strong"
        if avg_score >= 4:
            return "moderate"
        return "weak"

    def _collect_context_flags(self, contexts: List[Dict[str, Any]]) -> Dict[str, bool]:
        sample_sources = {str(c.get("sample_source_tag") or "").lower() for c in contexts}
        return {
            "has_human": "human" in sample_sources,
            "has_mouse": "mouse" in sample_sources,
            "has_rat": "rat" in sample_sources,
            "only_animal": (
                len(sample_sources) > 0
                and "human" not in sample_sources
                and any(x in sample_sources for x in ["mouse", "rat"])
            ),
        }

    def _summarize_mechanisms(self, pathways: List[Dict[str, Any]], metabolites: List[Dict[str, Any]]) -> Dict[str, Any]:
        pathway_names = []
        seen_p = set()
        for p in pathways:
            name = p.get("pathway_name")
            if name and name not in seen_p:
                seen_p.add(name)
                pathway_names.append(name)

        metabolite_names = []
        seen_m = set()
        for m in metabolites:
            name = m.get("metabolite_name")
            if name and name not in seen_m:
                seen_m.add(name)
                metabolite_names.append(name)

        return {
            "top_pathways": pathway_names[:10],
            "top_metabolites": metabolite_names[:10],
        }

    def _relation_summary(self, associations: List[Dict[str, Any]]) -> Dict[str, Any]:
        promotes = 0
        inhibits = 0
        associated = 0
        unknown = 0

        for assoc in associations:
            r = self._normalize_relation(assoc.get("ad_relation"))
            if r == "promotes":
                promotes += 1
            elif r == "inhibits":
                inhibits += 1
            elif r == "associated":
                associated += 1
            else:
                unknown += 1

        total = len(associations)

        if total == 0:
            overall = "unknown"
        elif promotes > inhibits and promotes >= max(1, associated):
            overall = "likely_promotes"
        elif inhibits > promotes and inhibits >= max(1, associated):
            overall = "likely_inhibits"
        elif associated > 0 and promotes == inhibits:
            overall = "associated_but_direction_unclear"
        elif promotes == inhibits and promotes > 0:
            overall = "conflicting"
        else:
            overall = "unclear"

        return {
            "total_associations": total,
            "promotes_count": promotes,
            "inhibits_count": inhibits,
            "associated_count": associated,
            "unknown_count": unknown,
            "overall_relation": overall,
            "has_conflict": promotes > 0 and inhibits > 0,
        }

    def _generate_risk_notes(
        self,
        relation_info: Dict[str, Any],
        evidence_strength: str,
        context_flags: Dict[str, bool],
        publications: List[Dict[str, Any]],
    ) -> List[str]:
        notes = []

        if relation_info.get("has_conflict"):
            notes.append("存在相互冲突的文献方向，需按物种、实验模型、通路和样本来源分层解释。")

        if context_flags.get("only_animal"):
            notes.append("当前证据主要来自动物模型，向人体或临床场景外推时应谨慎。")

        if not context_flags.get("has_human") and evidence_strength in {"moderate", "weak"}:
            notes.append("缺少明确的人体证据支持，建议优先补充人群样本或临床相关验证。")

        if len(publications) <= 1:
            notes.append("当前支撑文献数量较少，结论稳定性有限，建议进行独立复现。")

        if evidence_strength == "weak":
            notes.append("整体证据强度偏弱，当前更适合形成研究假设，而不是直接用于强结论判断。")

        return notes

    def _generate_research_suggestions(
        self,
        relation_info: Dict[str, Any],
        mechanism_info: Dict[str, Any],
        context_flags: Dict[str, bool],
        evidence_strength: str,
    ) -> List[str]:
        suggestions = []

        if relation_info["overall_relation"] == "likely_promotes":
            suggestions.append("建议优先验证该微生物是否通过关键代谢通路促进 AD 相关表型。")
        elif relation_info["overall_relation"] == "likely_inhibits":
            suggestions.append("建议优先评估该微生物或其相关代谢物是否具有潜在保护作用。")
        elif relation_info["overall_relation"] in {"conflicting", "associated_but_direction_unclear", "unclear"}:
            suggestions.append("建议优先做分层分析，区分不同模型、不同样本来源及不同机制通路下的作用方向。")

        if mechanism_info["top_pathways"]:
            suggestions.append(
                "建议围绕以下重点通路开展机制验证：" +
                "、".join(mechanism_info["top_pathways"][:3]) + "。"
            )

        if mechanism_info["top_metabolites"]:
            suggestions.append(
                "建议优先检测以下候选代谢物的变化及其与 AD 表型的关联：" +
                "、".join(mechanism_info["top_metabolites"][:3]) + "。"
            )

        if context_flags.get("only_animal"):
            suggestions.append("建议增加人体样本、临床队列或体外人源系统，以评估结果的可迁移性。")

        if evidence_strength == "strong":
            suggestions.append("当前证据相对较强，可考虑进入更细化的因果验证或干预实验设计。")
        elif evidence_strength == "moderate":
            suggestions.append("当前证据为中等强度，适合做机制复现和扩展验证。")
        else:
            suggestions.append("当前证据偏弱，建议先补充重复实验和更多独立证据。")

        return suggestions

    def analyze_microorganism_report(self, report: Dict[str, Any]) -> Dict[str, Any]:
        if not report or not report.get("found"):
            return {
                "ok": False,
                "message": "No microorganism report found."
            }

        microorganism = report.get("microorganism", {})
        associations = report.get("associations", [])
        pathways = report.get("pathways", [])
        metabolites = report.get("metabolites", [])
        publications = report.get("publications", [])
        contexts = report.get("contexts", [])

        relation_info = self._relation_summary(associations)

        assoc_scores = [self._score_association(a) for a in associations]
        avg_score = round(sum(assoc_scores) / len(assoc_scores), 2) if assoc_scores else 0.0
        evidence_strength = self._evidence_strength_label(avg_score, len(associations))

        mechanism_info = self._summarize_mechanisms(pathways, metabolites)
        context_flags = self._collect_context_flags(contexts)

        risk_notes = self._generate_risk_notes(
            relation_info=relation_info,
            evidence_strength=evidence_strength,
            context_flags=context_flags,
            publications=publications,
        )

        research_suggestions = self._generate_research_suggestions(
            relation_info=relation_info,
            mechanism_info=mechanism_info,
            context_flags=context_flags,
            evidence_strength=evidence_strength,
        )

        overall_relation_map = {
            "likely_promotes": "更可能促进AD",
            "likely_inhibits": "更可能抑制或保护AD",
            "associated_but_direction_unclear": "与AD相关，但方向不明确",
            "conflicting": "存在冲突证据",
            "unclear": "当前方向不清晰",
            "unknown": "缺乏足够证据",
        }

        summary_text = (
            f"{microorganism.get('name', '该微生物')}目前"
            f"{overall_relation_map.get(relation_info['overall_relation'], '结论不明确')}；"
            f"证据强度为 {evidence_strength}；"
            f"主要机制线索包括通路 {', '.join(mechanism_info['top_pathways'][:3]) or '暂无明确通路'}，"
            f"代谢物 {', '.join(mechanism_info['top_metabolites'][:3]) or '暂无明确代谢物'}。"
        )

        return {
            "ok": True,
            "microorganism": microorganism,
            "summary": {
                "overall_relation": relation_info["overall_relation"],
                "overall_relation_zh": overall_relation_map.get(relation_info["overall_relation"], "结论不明确"),
                "evidence_strength": evidence_strength,
                "average_evidence_score": avg_score,
                "summary_text": summary_text,
            },
            "relation_breakdown": relation_info,
            "mechanism_summary": mechanism_info,
            "context_flags": context_flags,
            "risk_notes": risk_notes,
            "research_suggestions": research_suggestions,
            "raw_counts": {
                "association_count": len(associations),
                "publication_count": len(publications),
                "pathway_count": len(pathways),
                "metabolite_count": len(metabolites),
                "context_count": len(contexts),
            },
        }
