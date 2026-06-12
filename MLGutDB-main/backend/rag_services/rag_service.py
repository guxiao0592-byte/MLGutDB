import os
import re
from typing import Any, Dict, List, Tuple

import requests

from .graph_service import GraphService
from .advice_engine import AdviceEngine


class RagService:
    def __init__(self, graph_service: GraphService):
        self.graph_service = graph_service
        self.advice_engine = AdviceEngine()

        # OpenAI-compatible endpoint
        self.llm_base_url = os.getenv("LLM_BASE_URL", "").rstrip("/")
        self.llm_api_key = os.getenv("LLM_API_KEY", "")
        self.llm_model = os.getenv("LLM_MODEL")

    # =========================================================
    # 1. 问题预处理
    # =========================================================
    def normalize_question(self, question: str) -> str:
        return (question or "").strip()

    def extract_candidate_keywords(self, question: str) -> List[str]:
        """
        初版关键词抽取：
        - 英文连续片段
        - 原问题整体
        - 去重保序
        """
        question = self.normalize_question(question)
        if not question:
            return []

        keywords: List[str] = []

        english_chunks = re.findall(r"[A-Za-z0-9\-\(\) ]{3,}", question)
        for chunk in english_chunks:
            k = chunk.strip()
            if k:
                keywords.append(k)

        # 补入原始问题
        keywords.append(question)

        seen = set()
        result = []
        for k in keywords:
            lk = k.lower()
            if lk not in seen:
                seen.add(lk)
                result.append(k)

        return result

    # =========================================================
    # 2. 多实体解析
    # =========================================================
    def resolve_entities_from_question(self, question: str, per_type_limit: int = 5) -> Dict[str, List[Dict[str, Any]]]:
        keywords = self.extract_candidate_keywords(question)

        micro_hits: List[Dict[str, Any]] = []
        pathway_hits: List[Dict[str, Any]] = []
        metabolite_hits: List[Dict[str, Any]] = []

        for kw in keywords:
            try:
                resolved = self.graph_service.resolve_entities(kw, limit=per_type_limit)
                micro_hits.extend(resolved.get("microorganisms", []))
                pathway_hits.extend(resolved.get("pathways", []))
                metabolite_hits.extend(resolved.get("metabolites", []))
            except Exception:
                continue

        return {
            "microorganisms": self._dedup_by_key(micro_hits, "microorganism_id", limit=per_type_limit),
            "pathways": self._dedup_by_key(pathway_hits, "pathway_id", limit=per_type_limit),
            "metabolites": self._dedup_by_key(metabolite_hits, "metabolite_id", limit=per_type_limit),
        }

    def _dedup_by_key(self, rows: List[Dict[str, Any]], key: str, limit: int) -> List[Dict[str, Any]]:
        seen = set()
        result = []
        for row in rows:
            k = row.get(key)
            if not k:
                continue
            if k in seen:
                continue
            seen.add(k)
            result.append(row)
            if len(result) >= limit:
                break
        return result

    # =========================================================
    # 3. 召回策略
    # =========================================================
    def _score_question_type(self, question: str) -> Dict[str, int]:
        q = question.lower()

        scores = {
            "microorganism": 0,
            "pathway": 0,
            "metabolite": 0,
        }

        pathway_markers = [
            "pathway", "通路", "机制", "signal", "signaling",
            "ferroptosis", "lipid metabolism", "炎症", "代谢通路"
        ]
        metabolite_markers = [
            "metabolite", "代谢物", "lpc", "scfa", "butyrate",
            "脂质", "胆汁酸"
        ]
        micro_markers = [
            "microorganism", "microbe", "bacteria", "菌", "菌群", "微生物",
            "bacteroides", "clostridium"
        ]

        for marker in pathway_markers:
            if marker in q:
                scores["pathway"] += 2

        for marker in metabolite_markers:
            if marker in q:
                scores["metabolite"] += 2

        for marker in micro_markers:
            if marker in q:
                scores["microorganism"] += 2

        # 默认偏向微生物，因为当前图谱核心围绕 microorganism association
        scores["microorganism"] += 1

        return scores

    def select_entity_targets(self, question: str, resolved: Dict[str, List[Dict[str, Any]]]) -> List[Tuple[str, str]]:
        """
        输出 [(entity_type, entity_name), ...]
        entity_type in {microorganism, pathway, metabolite}
        """
        scores = self._score_question_type(question)

        targets: List[Tuple[str, str]] = []

        # 根据问题倾向选主实体类型，但也保留少量其他实体
        type_order = sorted(scores.keys(), key=lambda x: scores[x], reverse=True)

        for entity_type in type_order:
            rows = resolved.get(entity_type + "s", []) if entity_type != "pathway" else resolved.get("pathways", [])
            if entity_type == "microorganism":
                rows = resolved.get("microorganisms", [])
                name_key = "name"
            elif entity_type == "pathway":
                rows = resolved.get("pathways", [])
                name_key = "name"
            else:
                rows = resolved.get("metabolites", [])
                name_key = "name"

            max_take = 2 if entity_type == type_order[0] else 1
            for row in rows[:max_take]:
                name = row.get(name_key)
                if name:
                    targets.append((entity_type, name))

        # 去重
        seen = set()
        dedup_targets = []
        for t in targets:
            if t not in seen:
                seen.add(t)
                dedup_targets.append(t)

        return dedup_targets[:4]

    # =========================================================
    # 4. 图谱上下文检索
    # =========================================================
    def retrieve_graph_context(self, question: str) -> Dict[str, Any]:
        resolved = self.resolve_entities_from_question(question, per_type_limit=5)
        targets = self.select_entity_targets(question, resolved)

        if not targets:
            return {
                "question": question,
                "resolved_entities": resolved,
                "selected_targets": [],
                "reports": [],
                "advice_results": [],
                "context_text": "No matched graph entities found."
            }

        reports: List[Dict[str, Any]] = []
        advice_results: List[Dict[str, Any]] = []

        for entity_type, name in targets:
            try:
                report = self.graph_service.get_entity_report(entity_type=entity_type, name=name)
                if report.get("found"):
                    reports.append(report)

                    # 目前 advice_engine 主要针对 microorganism report
                    if entity_type == "microorganism":
                        advice = self.advice_engine.analyze_microorganism_report(report)
                        if advice.get("ok"):
                            advice_results.append(advice)
            except Exception:
                continue

        context_text = self.build_context_text(
            question=question,
            reports=reports,
            advice_results=advice_results,
        )

        return {
            "question": question,
            "resolved_entities": resolved,
            "selected_targets": [{"entity_type": et, "name": name} for et, name in targets],
            "reports": reports,
            "advice_results": advice_results,
            "context_text": context_text,
        }

    # =========================================================
    # 5. 上下文整理
    # =========================================================
    def build_context_text(
        self,
        question: str,
        reports: List[Dict[str, Any]],
        advice_results: List[Dict[str, Any]],
    ) -> str:
        lines: List[str] = []
        lines.append("You are given structured biomedical graph evidence about microorganisms, pathways, metabolites, publications, experiment context, and Alzheimer's disease.")
        lines.append("Use only the evidence below. If evidence is insufficient, say so clearly.")
        lines.append("")
        lines.append(f"User question: {question}")
        lines.append("")
        lines.append("Graph evidence:")

        if not reports:
            lines.append("- No graph evidence found.")
            return "\n".join(lines)

        for idx, report in enumerate(reports, start=1):
            entity_type = report.get("entity_type", "unknown")

            lines.append(f"\nEntity Report #{idx}")
            lines.append(f"- Entity Type: {entity_type}")

            if entity_type == "microorganism":
                micro = report.get("microorganism", {})
                lines.append(f"- Microorganism ID: {micro.get('microorganism_id', '')}")
                lines.append(f"- Microorganism Name: {micro.get('name', '')}")
                lines.append(f"- Canonical Name: {micro.get('canonical_name', '')}")

                diseases = report.get("diseases", [])
                if diseases:
                    lines.append("- Diseases:")
                    for d in diseases:
                        lines.append(f"  - {d.get('disease_name', '')} ({d.get('disease_id', '')})")

                assocs = report.get("associations", [])
                if assocs:
                    lines.append("- Associations:")
                    for a in assocs[:10]:
                        lines.append(
                            "  - "
                            f"association_id={a.get('association_id', '')}; "
                            f"ad_relation={a.get('ad_relation', '')}; "
                            f"relative_abundance_change={a.get('relative_abundance_change', '')}; "
                            f"relevance_score={a.get('relevance_score', '')}; "
                            f"experimental_evidence={a.get('experimental_evidence', '')}; "
                            f"significance_level={a.get('significance_level', '')}; "
                            f"fold_change={a.get('fold_change', '')}; "
                            f"p_value={a.get('p_value', '')}; "
                            f"created_at={a.get('created_at', '')}"
                        )

                pathways = report.get("pathways", [])
                if pathways:
                    lines.append("- Pathways:")
                    for p in pathways[:20]:
                        lines.append(f"  - {p.get('pathway_name', '')} ({p.get('pathway_id', '')})")

                metabolites = report.get("metabolites", [])
                if metabolites:
                    lines.append("- Metabolites:")
                    for m in metabolites[:20]:
                        lines.append(f"  - {m.get('metabolite_name', '')} ({m.get('metabolite_id', '')})")

                publications = report.get("publications", [])
                if publications:
                    lines.append("- Publications:")
                    for p in publications[:20]:
                        lines.append(
                            "  - "
                            f"pubmed_id={p.get('pubmed_id', '')}; "
                            f"doi={p.get('doi', '')}; "
                            f"journal={p.get('journal', '')}; "
                            f"paper_country={p.get('paper_country', '')}; "
                            f"pubmed_url={p.get('pubmed_url', '')}; "
                            f"doi_url={p.get('doi_url', '')}"
                        )

                contexts = report.get("contexts", [])
                if contexts:
                    lines.append("- Experiment Contexts:")
                    for c in contexts[:20]:
                        lines.append(
                            "  - "
                            f"sample_source_tag={c.get('sample_source_tag', '')}; "
                            f"sample_country={c.get('sample_country', '')}; "
                            f"country={c.get('country', '')}; "
                            f"context_id={c.get('context_id', '')}"
                        )

            elif entity_type == "pathway":
                pathway = report.get("pathway", {})
                lines.append(f"- Pathway ID: {pathway.get('pathway_id', '')}")
                lines.append(f"- Pathway Name: {pathway.get('name', '')}")

                microorganisms = report.get("microorganisms", [])
                if microorganisms:
                    lines.append("- Related Microorganisms:")
                    for m in microorganisms[:20]:
                        lines.append(
                            f"  - {m.get('name', '')} "
                            f"({m.get('microorganism_id', '')})"
                        )

                diseases = report.get("diseases", [])
                if diseases:
                    lines.append("- Diseases:")
                    for d in diseases:
                        lines.append(f"  - {d.get('disease_name', '')} ({d.get('disease_id', '')})")

                assocs = report.get("associations", [])
                if assocs:
                    lines.append("- Associations:")
                    for a in assocs[:10]:
                        lines.append(
                            "  - "
                            f"association_id={a.get('association_id', '')}; "
                            f"ad_relation={a.get('ad_relation', '')}; "
                            f"relative_abundance_change={a.get('relative_abundance_change', '')}; "
                            f"relevance_score={a.get('relevance_score', '')}; "
                            f"experimental_evidence={a.get('experimental_evidence', '')}; "
                            f"significance_level={a.get('significance_level', '')}"
                        )

                metabolites = report.get("metabolites", [])
                if metabolites:
                    lines.append("- Related Metabolites:")
                    for m in metabolites[:20]:
                        lines.append(f"  - {m.get('metabolite_name', '')} ({m.get('metabolite_id', '')})")

                publications = report.get("publications", [])
                if publications:
                    lines.append("- Publications:")
                    for p in publications[:20]:
                        lines.append(
                            "  - "
                            f"pubmed_id={p.get('pubmed_id', '')}; "
                            f"doi={p.get('doi', '')}; "
                            f"journal={p.get('journal', '')}; "
                            f"paper_country={p.get('paper_country', '')}"
                        )

            elif entity_type == "metabolite":
                metabolite = report.get("metabolite", {})
                lines.append(f"- Metabolite ID: {metabolite.get('metabolite_id', '')}")
                lines.append(f"- Metabolite Name: {metabolite.get('name', '')}")

                microorganisms = report.get("microorganisms", [])
                if microorganisms:
                    lines.append("- Related Microorganisms:")
                    for m in microorganisms[:20]:
                        lines.append(
                            f"  - {m.get('name', '')} "
                            f"({m.get('microorganism_id', '')})"
                        )

                diseases = report.get("diseases", [])
                if diseases:
                    lines.append("- Diseases:")
                    for d in diseases:
                        lines.append(f"  - {d.get('disease_name', '')} ({d.get('disease_id', '')})")

                assocs = report.get("associations", [])
                if assocs:
                    lines.append("- Associations:")
                    for a in assocs[:10]:
                        lines.append(
                            "  - "
                            f"association_id={a.get('association_id', '')}; "
                            f"ad_relation={a.get('ad_relation', '')}; "
                            f"relative_abundance_change={a.get('relative_abundance_change', '')}; "
                            f"relevance_score={a.get('relevance_score', '')}; "
                            f"experimental_evidence={a.get('experimental_evidence', '')}; "
                            f"significance_level={a.get('significance_level', '')}"
                        )

                pathways = report.get("pathways", [])
                if pathways:
                    lines.append("- Related Pathways:")
                    for p in pathways[:20]:
                        lines.append(f"  - {p.get('pathway_name', '')} ({p.get('pathway_id', '')})")

                publications = report.get("publications", [])
                if publications:
                    lines.append("- Publications:")
                    for p in publications[:20]:
                        lines.append(
                            "  - "
                            f"pubmed_id={p.get('pubmed_id', '')}; "
                            f"doi={p.get('doi', '')}; "
                            f"journal={p.get('journal', '')}; "
                            f"paper_country={p.get('paper_country', '')}"
                        )

        if advice_results:
            lines.append("")
            lines.append("Preliminary structured advice:")
            for advice in advice_results:
                summary = advice.get("summary", {})
                mech = advice.get("mechanism_summary", {})
                lines.append(
                    f"- {advice.get('microorganism', {}).get('name', '')}: "
                    f"{summary.get('overall_relation_zh', '')}; "
                    f"evidence_strength={summary.get('evidence_strength', '')}; "
                    f"pathways={', '.join(mech.get('top_pathways', [])[:3])}; "
                    f"metabolites={', '.join(mech.get('top_metabolites', [])[:3])}"
                )

        lines.append("")
        lines.append("Instructions for answer:")
        lines.append("1. Answer in Chinese.")
        lines.append("2. First give a concise conclusion.")
        lines.append("3. Then explain mechanisms, pathways, metabolites, and evidence.")
        lines.append("4. Distinguish clearly between strong evidence and weak evidence.")
        lines.append("5. Mention limitations if evidence is only from animal models or observational findings.")
        lines.append("6. Do not invent publications or mechanisms not present above.")
        lines.append("7. If the question involves multiple entities, explain their relationships in a structured way.")
        lines.append("8. At the end, provide a short '可用于后续RAG结构化摘要' section.")

        return "\n".join(lines)

    # =========================================================
    # 6. Prompt 构造
    # =========================================================
    def build_messages(self, question: str, context_text: str) -> List[Dict[str, str]]:
        system_prompt = (
            "你是一个面向生物医学研究人员的知识图谱增强问答助手。"
            "你必须严格基于提供的图谱证据回答，不要编造额外文献、机制或结论。"
            "如果证据不足，要明确说证据不足。"
            "回答时优先给出：结论、机制解释、证据来源、局限性、后续研究建议。"
        )

        user_prompt = f"""
下面是从知识图谱中检索到的上下文，请基于这些信息回答问题。

{context_text}

问题：
{question}
""".strip()

        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

    # =========================================================
    # 7. LLM 调用
    # =========================================================
    def llm_available(self) -> bool:
        model_ok = self.llm_model is not None and self.llm_model.strip() != ""
        return bool(self.llm_base_url and self.llm_api_key and model_ok)

    def call_llm(self, messages: List[Dict[str, str]]) -> str:
        if not self.llm_available():
            raise RuntimeError("LLM is not configured. Please set LLM_BASE_URL, LLM_API_KEY, and LLM_MODEL.")

        url = f"{self.llm_base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.llm_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.llm_model,
            "messages": messages,
            "stream": False  # 强制关闭流，避免 Kimi API 400
        }

        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=120)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]
        except requests.exceptions.HTTPError as e:
            # 打印真实错误信息，方便调试
            print(f"\n❌ LLM API 错误: {e}")
            print(f"❌ 返回内容: {resp.text}")
            raise

    # =========================================================
    # 8. 对外主接口
    # =========================================================
    def answer_question(self, question: str, use_llm: bool = True) -> Dict[str, Any]:
        question = self.normalize_question(question)
        if not question:
            return {
                "ok": False,
                "message": "Question is empty."
            }

        graph_context = self.retrieve_graph_context(question)
        context_text = graph_context["context_text"]
        messages = self.build_messages(question=question, context_text=context_text)

        result = {
            "ok": True,
            "question": question,
            "resolved_entities": graph_context.get("resolved_entities", {}),
            "selected_targets": graph_context.get("selected_targets", []),
            "reports": graph_context.get("reports", []),
            "advice_results": graph_context.get("advice_results", []),
            "context_text": context_text,
            "messages": messages,
            "answer": None,
            "llm_used": False,
            "llm_error": None,
        }

        if use_llm and self.llm_available():
            try:
                answer = self.call_llm(messages)
                result["answer"] = answer
                result["llm_used"] = True
            except Exception as e:
                result["llm_error"] = str(e)
                result["answer"] = self.build_fallback_answer(
                    question=question,
                    resolved_entities=graph_context.get("resolved_entities", {}),
                    selected_targets=graph_context.get("selected_targets", []),
                    advice_results=graph_context.get("advice_results", []),
                    reports=graph_context.get("reports", []),
                )
        else:
            result["answer"] = self.build_fallback_answer(
                question=question,
                resolved_entities=graph_context.get("resolved_entities", {}),
                selected_targets=graph_context.get("selected_targets", []),
                advice_results=graph_context.get("advice_results", []),
                reports=graph_context.get("reports", []),
            )

        return result

    def build_fallback_answer(
        self,
        question: str,
        resolved_entities: Dict[str, List[Dict[str, Any]]],
        selected_targets: List[Dict[str, Any]],
        advice_results: List[Dict[str, Any]],
        reports: List[Dict[str, Any]],
    ) -> str:
        lines: List[str] = []
        lines.append(f"问题：{question}")

        if selected_targets:
            target_text = "；".join(
                f"{item.get('entity_type', 'entity')}: {item.get('name', '')}"
                for item in selected_targets
                if item.get("name")
            )
            if target_text:
                lines.append(f"已匹配图谱实体：{target_text}")

        summary_lines: List[str] = []
        for advice in advice_results:
            summary = advice.get("summary", {})
            summary_text = summary.get("summary_text")
            if summary_text:
                summary_lines.append(summary_text)

        if summary_lines:
            lines.append("基于当前图谱证据的结论：")
            lines.extend(f"{idx}. {text}" for idx, text in enumerate(summary_lines, start=1))
        elif reports:
            lines.append(f"已检索到 {len(reports)} 份相关图谱报告，但当前未生成微生物级建议摘要。")
        else:
            lines.append("当前没有检索到足够的图谱证据来回答这个问题。")

        matched_count = (
            len(resolved_entities.get("microorganisms", []))
            + len(resolved_entities.get("pathways", []))
            + len(resolved_entities.get("metabolites", []))
        )
        lines.append(f"图谱命中实体数：{matched_count}")
        lines.append("说明：当前为图谱检索结果自动摘要，未调用外部大模型。")
        return "\n".join(lines)

    # =========================================================
    # 9. 给 API 用的轻量返回
    # =========================================================
    def answer_question_compact(self, question: str, use_llm: bool = True) -> Dict[str, Any]:
        full = self.answer_question(question=question, use_llm=use_llm)
        return {
            "ok": full.get("ok", False),
            "question": full.get("question"),
            "llm_used": full.get("llm_used", False),
            "llm_error": full.get("llm_error"),
            "resolved_entities": full.get("resolved_entities", {}),
            "selected_targets": full.get("selected_targets", []),
            "advice_results": full.get("advice_results", []),
            "answer": full.get("answer"),
            "context_preview": full.get("context_text", "")[:5000],
        }
