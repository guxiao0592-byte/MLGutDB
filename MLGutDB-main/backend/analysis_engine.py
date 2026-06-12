from __future__ import annotations

import json
import math
import re
import time
from collections import Counter
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import networkx as nx
import numpy as np
import pandas as pd
from scipy.stats import fisher_exact
from sklearn.cluster import AgglomerativeClustering, DBSCAN, KMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.feature_selection import SelectKBest, f_classif, mutual_info_classif
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    calinski_harabasz_score,
    confusion_matrix,
    davies_bouldin_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
    silhouette_samples,
    silhouette_score,
)
from sklearn.mixture import GaussianMixture
from sklearn.model_selection import StratifiedShuffleSplit
from sklearn.neighbors import NearestNeighbors
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC


STRICT_CURATION_STATUSES = {"high_confidence", "moderate_confidence"}
STRICT_GUT_RELEVANCE = {"gut_related"}
EXPANDED_GUT_RELEVANCE = {"gut_related", "gut_related_but_low_resolution"}
SCOPE_DESCRIPTIONS = {
    "full": "数据库全量微生物条目（保留待人工复核的分类名称，但排除病毒/噬菌体及非标准群落泛称）",
    "strict": "严格核心集（高/中可信且明确肠道相关）",
    "expanded": "扩展核心集（含低分辨率肠道相关条目）",
}
RANDOM_STATE = 42

NUMERIC_FEATURES = [
    "mean_relevance_score_norm",
    "max_relevance_score_norm",
    "significant_ratio",
    "evidence_ratio",
    "direction_score",
]

CLASSIFICATION_NUMERIC_FEATURES = [
    "mean_relevance_score_norm",
    "max_relevance_score_norm",
    "significant_ratio",
    "evidence_ratio",
]

MECHANISM_TERMS: List[Tuple[str, Tuple[str, ...]]] = [
    ("SCFA metabolism", ("short-chain fatty acid", "short-chain fatty acids", "scfa", "scfas", "butyrate", "propionate", "acetate")),
    ("LPS / endotoxin signaling", ("lipopolysaccharide", "lipopolysaccharides", "lps", "endotoxin", "endotoxins")),
    ("Bile acid metabolism", ("bile acid", "bile acids", "bile salt", "bile salts")),
    ("Tryptophan / indole metabolism", ("tryptophan", "indole", "indoleacetic acid", "indolepropionic acid", "indole-3", "kynurenine", "imidazole propionate")),
    ("Lactate metabolism", ("lactate", "lactic acid", "乳酸")),
    ("Lipid metabolism", ("linoleic acid", "linoleic", "lipid", "lipids", "fatty acid", "fatty acids", "beta-oxidation", "β-oxidation", "cholesterol")),
    ("Amino-acid metabolism", ("amino acid", "amino acids", "phenylalanine", "tyrosine", "glutamate", "methionine", "branched-chain")),
    ("Vitamin / cofactor metabolism", ("vitamin", "vitamins", "folate", "riboflavin", "niacin", "cofactor")),
    ("Gut-brain axis", ("gut-brain axis", "brain-gut axis", "microbiota-gut-brain axis", "microbiome-gut-brain axis", "hpa axis", "vagus")),
    ("Intestinal barrier", ("gut barrier", "intestinal barrier", "epithelial barrier", "permeability", "tight junction", "leaky gut")),
    ("Blood-brain barrier", ("blood-brain barrier", "bbb")),
    ("Neuroinflammation", ("neuroinflammation", "pro-inflammatory", "inflammatory", "inflammation", "cytokine", "cytokines", "microglia", "inflammasome")),
    ("Immune signaling", ("immune", "ahr", "rage", "tlr", "nf-kb", "nf-κb", "nfκb", "t cell", "cd3", "immune response")),
    ("Amyloid pathology", ("amyloid", "aβ", "aβ40", "aβ42", "beta-amyloid", "amyloid-β", "plaque", "plaques", "csga", "biofilm")),
    ("Tau pathology", ("tau", "hyperphosphorylation", "phosphorylated tau", "tau phosphorylation")),
    ("Oxidative stress / Nrf2", ("oxidative stress", "ros", "reactive oxygen species", "nrf2", "keap-1", "keap1", "antioxidant", "redox")),
    ("Mitochondrial / energy metabolism", ("mitochondria", "mitochondrial", "respiration", "energy metabolism", "atp")),
    ("Neurotransmitter metabolism", ("neurotransmitter", "dopamine", "serotonin", "gaba", "acetylcholine", "glutamate")),
    ("Neurogenesis / synaptic function", ("neurogenesis", "synaptic", "bdnf", "cognitive", "memory", "neuronal")),
]

DISPLAY_LABELS = {
    "mean_relevance_score_norm": "Mean evidence score",
    "max_relevance_score_norm": "Max evidence score",
    "significant_ratio": "Significant evidence ratio",
    "evidence_ratio": "Experimental evidence ratio",
    "direction_score": "Direction score",
}


def _safe_json_loads(value: Any) -> Any:
    if value is None:
        return []
    if isinstance(value, (list, dict)):
        return value
    text = str(value).strip()
    if not text:
        return []
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return []


def _deduplicate(values: Iterable[str]) -> List[str]:
    seen = set()
    result = []
    for value in values:
        normalized = str(value).strip()
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        result.append(normalized)
    return result


def _normalize_text(value: Any) -> str:
    return str(value or "").strip().lower()


def _flatten_distribution_labels(value: Any) -> List[str]:
    parsed = _safe_json_loads(value)
    labels: List[str] = []
    if isinstance(parsed, list):
        for item in parsed:
            if isinstance(item, dict):
                label = item.get("label")
            else:
                label = item
            if label:
                labels.append(str(label).strip())
    return labels


def _condense_text(value: Any, max_length: int = 100) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    compact = re.sub(r"\s+", " ", text)
    if len(compact) <= max_length:
        return compact
    return compact[: max_length - 1].rstrip() + "…"


def _bucket_significance(significant_ratio: float) -> str:
    if significant_ratio >= 0.75:
        return "high"
    if significant_ratio >= 0.4:
        return "medium"
    if significant_ratio > 0:
        return "low"
    return "unknown"


def _bucket_evidence(evidence_ratio: float) -> str:
    if evidence_ratio >= 0.6:
        return "yes"
    if evidence_ratio > 0:
        return "unclear"
    return "no"


def _direction_to_display(value: Any) -> str:
    mapping = {
        "increased_only": "increase",
        "decreased_only": "decrease",
        "mixed_direction": "mixed",
        "unclear": "unknown",
    }
    return mapping.get(str(value or "").strip(), "unknown")


def _direction_to_score(value: Any) -> float:
    mapping = {
        "increased_only": 1.0,
        "mixed_direction": 0.0,
        "unclear": 0.0,
        "decreased_only": -1.0,
    }
    return mapping.get(str(value or "").strip(), 0.0)


def _extract_mechanism_terms(texts: Sequence[str]) -> List[str]:
    blob = " ".join(_normalize_text(item) for item in texts if item)
    if not blob:
        return []

    matched = []
    for label, keywords in MECHANISM_TERMS:
        if any(keyword in blob for keyword in keywords):
            matched.append(label)
    return matched


def _build_mechanism_summary(terms: Sequence[str], fallback_text: str) -> str:
    if terms:
        return " / ".join(terms[:3])
    return _condense_text(fallback_text, 90) or "未提供标准化机制主题"


def _bh_adjust(p_values: Sequence[float]) -> List[float]:
    n = len(p_values)
    if n == 0:
        return []
    indexed = sorted(enumerate(p_values), key=lambda item: item[1])
    adjusted = [1.0] * n
    running = 1.0
    for rank, (original_index, p_value) in enumerate(reversed(indexed), start=1):
        position = n - rank + 1
        candidate = min(running, p_value * n / position)
        adjusted[original_index] = min(1.0, candidate)
        running = candidate
    return adjusted


def _jaccard_similarity(left: Sequence[str], right: Sequence[str]) -> float:
    left_set = set(left)
    right_set = set(right)
    if not left_set and not right_set:
        return 0.0
    return len(left_set & right_set) / len(left_set | right_set)


def _bounded_similarity(left: np.ndarray, right: np.ndarray) -> float:
    if left.size == 0 or right.size == 0:
        return 0.0
    distance = float(np.linalg.norm(left - right))
    max_distance = math.sqrt(left.size)
    if max_distance == 0:
        return 1.0
    return max(0.0, 1.0 - distance / max_distance)


def _feature_selector(feature_selection: str, n_features: int):
    if feature_selection == "top10":
        return SelectKBest(mutual_info_classif, k=min(10, n_features))
    if feature_selection == "top20":
        return SelectKBest(mutual_info_classif, k=min(20, n_features))
    if feature_selection == "correlated":
        return SelectKBest(f_classif, k=min(max(8, n_features // 2), n_features))
    return "passthrough"


def _build_classifier(model_name: str):
    if model_name == "random_forest":
        return "随机森林", RandomForestClassifier(
            n_estimators=500,
            min_samples_leaf=2,
            class_weight="balanced",
            random_state=RANDOM_STATE,
        )
    if model_name == "svm":
        return "支持向量机", SVC(
            kernel="rbf",
            C=1.0,
            class_weight="balanced",
            probability=True,
            random_state=RANDOM_STATE,
        )
    if model_name == "xgboost":
        return "梯度提升树", GradientBoostingClassifier(random_state=RANDOM_STATE)
    return "逻辑回归", LogisticRegression(
        solver="liblinear",
        class_weight="balanced",
        max_iter=2000,
        random_state=RANDOM_STATE,
    )


def load_profile_dataframe(conn, scope: str = "full") -> pd.DataFrame:
    query = """
    SELECT
        p.original_name,
        p.canonical_name,
        p.taxid,
        p.consensus_direction,
        p.mean_relevance_score,
        p.max_relevance_score,
        p.significant_ratio,
        p.evidence_ratio,
        p.country_count,
        p.journal_count,
        p.primary_pathway,
        p.primary_metabolite,
        p.pathway_distribution_json,
        p.metabolite_distribution_json,
        p.assembly_count,
        p.nuccore_16s_count,
        i.rank,
        i.lineage,
        i.curation_status,
        i.gut_relevance,
        i.source_record_count,
        i.source_pubmed_count,
        i.increase_count,
        i.decrease_count,
        i.significant_count,
        i.evidence_yes_count,
        i.review_note
    FROM curated_microorganism_profile AS p
    INNER JOIN curated_microorganism_index AS i
        ON i.original_name = p.original_name
    """
    df = pd.read_sql_query(query, conn)
    if df.empty:
        return df

    scope = str(scope or "full").strip().lower()
    if scope == "strict":
        df = df[
            df["curation_status"].isin(STRICT_CURATION_STATUSES)
            & df["gut_relevance"].isin(STRICT_GUT_RELEVANCE)
        ].copy()
    elif scope == "expanded":
        df = df[
            df["curation_status"].isin(STRICT_CURATION_STATUSES)
            & df["gut_relevance"].isin(EXPANDED_GUT_RELEVANCE)
        ].copy()
    else:
        scope = "full"
        df = df.copy()

    df = df[df["gut_relevance"] != "not_a_standard_taxon"].copy()

    name_is_viral = df["original_name"].fillna("").str.contains(r"\b(?:virus|phage|bacteriophage)\b", case=False, regex=True)
    canonical_is_viral = df["canonical_name"].fillna("").str.contains(r"\b(?:virus|phage|bacteriophage)\b", case=False, regex=True)
    lineage_is_viral = df["lineage"].fillna("").str.contains(r"\bviruses\b", case=False, regex=True)
    df = df[~(name_is_viral | canonical_is_viral | lineage_is_viral)].copy()

    numeric_columns = [
        "mean_relevance_score",
        "max_relevance_score",
        "significant_ratio",
        "evidence_ratio",
        "country_count",
        "journal_count",
        "assembly_count",
        "nuccore_16s_count",
        "source_record_count",
        "source_pubmed_count",
        "increase_count",
        "decrease_count",
        "significant_count",
        "evidence_yes_count",
    ]
    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce").fillna(0.0)

    pathway_labels = df["pathway_distribution_json"].apply(_flatten_distribution_labels)
    metabolite_labels = df["metabolite_distribution_json"].apply(_flatten_distribution_labels)
    df["mechanism_terms"] = [
        _extract_mechanism_terms(
            [
                primary_pathway,
                primary_metabolite,
                *pathway_dist,
                *metabolite_dist,
            ]
        )
        for primary_pathway, primary_metabolite, pathway_dist, metabolite_dist in zip(
            df["primary_pathway"],
            df["primary_metabolite"],
            pathway_labels,
            metabolite_labels,
        )
    ]
    df["mechanism_terms"] = df["mechanism_terms"].apply(_deduplicate)
    df["mechanism_summary"] = [
        _build_mechanism_summary(terms, primary_pathway)
        for terms, primary_pathway in zip(df["mechanism_terms"], df["primary_pathway"])
    ]
    df["relative_abundance_change"] = df["consensus_direction"].apply(_direction_to_display)
    df["direction_score"] = df["consensus_direction"].apply(_direction_to_score)
    df["significance_level"] = df["significant_ratio"].apply(_bucket_significance)
    df["experimental_evidence"] = df["evidence_ratio"].apply(_bucket_evidence)
    df["relevance_score_raw"] = df["mean_relevance_score"].astype(float)
    df["relevance_score"] = (df["mean_relevance_score"] / 10.0).round(2)
    df["mean_relevance_score_norm"] = (df["mean_relevance_score"] / 100.0).clip(0, 1)
    df["max_relevance_score_norm"] = (df["max_relevance_score"] / 100.0).clip(0, 1)
    df["evidence_score"] = (
        100.0
        * (
            0.45 * df["mean_relevance_score_norm"]
            + 0.30 * df["significant_ratio"].clip(0, 1)
            + 0.25 * df["evidence_ratio"].clip(0, 1)
        )
    ).round(2)
    df["microorganism_id"] = df.apply(
        lambda row: f"TaxID:{int(row['taxid'])}" if pd.notna(row["taxid"]) and str(row["taxid"]).strip() else (row["canonical_name"] or row["original_name"]),
        axis=1,
    )
    df["main_pathway"] = df["mechanism_summary"]
    df["main_metabolite"] = df["primary_metabolite"].apply(lambda value: _condense_text(value, 80) or "未提供")
    df["analysis_label"] = np.where(
        df["consensus_direction"] == "increased_only",
        1,
        np.where(df["consensus_direction"] == "decreased_only", 0, np.nan),
    )
    df = df.sort_values(["evidence_score", "source_record_count", "original_name"], ascending=[False, False, True]).reset_index(drop=True)
    return df


def list_profile_dataset(
    conn,
    page: int = 1,
    page_size: int = 20,
    microorganism: str = "",
    significance_level: str = "",
    scope: str = "full",
) -> Dict[str, Any]:
    df = load_profile_dataframe(conn, scope=scope)
    if microorganism:
        keyword = microorganism.strip().lower()
        df = df[df["original_name"].str.lower().str.contains(keyword, na=False)]
    if significance_level:
        df = df[df["significance_level"] == significance_level]

    total = int(len(df))
    if page_size and page_size > 0:
        start = max(page - 1, 0) * page_size
        df_page = df.iloc[start : start + page_size]
    else:
        df_page = df

    rows = []
    for index, row in df_page.iterrows():
        rows.append(
            {
                "id": int(index + 1),
                "microorganism": row["original_name"],
                "canonical_name": row["canonical_name"],
                "taxid": row["taxid"],
                "microorganism_id": row["microorganism_id"],
                "relative_abundance_change": row["relative_abundance_change"],
                "relevance_score": float(row["relevance_score"]),
                "relevance_score_raw": float(row["relevance_score_raw"]),
                "significance_level": row["significance_level"],
                "significant_ratio": float(row["significant_ratio"]),
                "main_pathway": row["main_pathway"],
                "main_metabolite": row["main_metabolite"],
                "experimental_evidence": row["experimental_evidence"],
                "evidence_ratio": float(row["evidence_ratio"]),
                "mechanism_terms": row["mechanism_terms"],
                "source_record_count": int(row["source_record_count"]),
                "source_pubmed_count": int(row["source_pubmed_count"]),
                "evidence_score": float(row["evidence_score"]),
            }
        )

    return {
        "rows": rows,
        "total": total,
        "scope": scope,
        "scope_description": SCOPE_DESCRIPTIONS.get(scope, SCOPE_DESCRIPTIONS["full"]),
    }


def _term_matrix(df: pd.DataFrame, min_support: int = 5) -> Tuple[List[str], pd.DataFrame]:
    counter = Counter()
    for terms in df["mechanism_terms"]:
        counter.update(set(terms))

    selected_terms = [term for term, count in sorted(counter.items()) if count >= min_support]
    if not selected_terms:
        return [], pd.DataFrame(index=df.index)

    matrix = pd.DataFrame(
        {
            term: [1.0 if term in set(terms) else 0.0 for terms in df["mechanism_terms"]]
            for term in selected_terms
        },
        index=df.index,
    )
    return selected_terms, matrix


def _feature_frame(df: pd.DataFrame, feature_type: str) -> Tuple[pd.DataFrame, List[str]]:
    term_names, term_matrix = _term_matrix(df, min_support=5)

    if feature_type == "pathway":
        if term_matrix.empty:
            feature_frame = df[["mean_relevance_score_norm", "significant_ratio", "evidence_ratio"]].copy()
            feature_names = list(feature_frame.columns)
        else:
            feature_frame = term_matrix.copy()
            feature_names = term_names
    elif feature_type == "significance":
        feature_frame = df[["significant_ratio", "evidence_ratio", "mean_relevance_score_norm", "max_relevance_score_norm"]].copy()
        feature_names = list(feature_frame.columns)
    elif feature_type == "relevance":
        feature_frame = df[NUMERIC_FEATURES].copy()
        feature_names = list(feature_frame.columns)
    else:
        feature_frame = pd.concat([df[NUMERIC_FEATURES].copy(), term_matrix], axis=1)
        feature_names = list(feature_frame.columns)

    return feature_frame.fillna(0.0), feature_names


def run_enrichment_analysis(
    conn,
    target_group: str = "increase",
    scope: str = "full",
    min_term_support: int = 5,
) -> Dict[str, Any]:
    df = load_profile_dataframe(conn, scope=scope)
    df = df[df["mechanism_terms"].map(bool)].copy()
    if df.empty:
        raise ValueError("当前分析范围缺少可用于富集分析的机制注释。")

    if target_group == "decrease":
        selected = df[df["relative_abundance_change"] == "decrease"].copy()
        comparison_label = "AD相关降低型"
    else:
        selected = df[df["relative_abundance_change"] == "increase"].copy()
        comparison_label = "AD相关升高型"

    background = df[~df.index.isin(selected.index)].copy()
    if selected.empty or background.empty:
        raise ValueError("目标分组或背景分组样本数不足，无法完成富集检验。")

    term_counts = Counter()
    for terms in df["mechanism_terms"]:
        term_counts.update(set(terms))

    terms_to_test = [term for term, count in sorted(term_counts.items()) if count >= min_term_support]
    results = []
    for term in terms_to_test:
        selected_with = int(selected["mechanism_terms"].apply(lambda values: term in values).sum())
        background_with = int(background["mechanism_terms"].apply(lambda values: term in values).sum())
        if selected_with == 0:
            continue
        selected_without = len(selected) - selected_with
        background_without = len(background) - background_with
        odds_ratio, p_value = fisher_exact(
            [[selected_with, selected_without], [background_with, background_without]],
            alternative="greater",
        )
        selected_ratio = selected_with / len(selected)
        background_ratio = background_with / len(background) if len(background) else 0.0
        enrichment_score = math.log2((selected_ratio + 1e-6) / (background_ratio + 1e-6))
        results.append(
            {
                "name": term,
                "microbeCount": selected_with,
                "microbes": selected.loc[
                    selected["mechanism_terms"].apply(lambda values: term in values), "original_name"
                ].tolist(),
                "enrichmentScore": enrichment_score,
                "pValue": float(p_value),
                "geneRatio": f"{selected_with}/{len(selected)}",
                "backgroundRatio": f"{background_with}/{len(background)}",
                "selectedRatio": selected_ratio,
                "backgroundRatioValue": background_ratio,
                "oddsRatio": None if math.isinf(odds_ratio) else float(odds_ratio),
            }
        )

    adjusted = _bh_adjust([item["pValue"] for item in results])
    for item, fdr in zip(results, adjusted):
        item["fdr"] = float(fdr)

    results.sort(key=lambda item: (item["fdr"], -item["enrichmentScore"], -item["microbeCount"]))
    return {
        "comparisonLabel": comparison_label,
        "stats": {
            "analyzedMicrobes": int(len(df)),
            "significantMicrobes": int(len(selected)),
            "pathwaysInvolved": int(len(terms_to_test)),
            "enrichedPathways": int(sum(1 for item in results if item["fdr"] < 0.1)),
        },
        "results": results,
        "scope": scope,
        "methodology": f"{SCOPE_DESCRIPTIONS.get(scope, SCOPE_DESCRIPTIONS['full'])}的机制主题富集，采用单侧 Fisher 精确检验并进行 Benjamini-Hochberg FDR 校正。",
    }


def _network_similarity(row_left: pd.Series, row_right: pd.Series, dimension: str) -> Tuple[float, str, List[str]]:
    pathway_similarity = _jaccard_similarity(row_left["mechanism_terms"], row_right["mechanism_terms"])
    abundance_similarity = 1.0 - (abs(row_left["direction_score"] - row_right["direction_score"]) / 2.0)
    evidence_similarity = _bounded_similarity(
        np.array(
            [
                row_left["significant_ratio"],
                row_left["evidence_ratio"],
                row_left["mean_relevance_score_norm"],
            ]
        ),
        np.array(
            [
                row_right["significant_ratio"],
                row_right["evidence_ratio"],
                row_right["mean_relevance_score_norm"],
            ]
        ),
    )
    shared_terms = sorted(set(row_left["mechanism_terms"]) & set(row_right["mechanism_terms"]))

    if dimension == "pathway":
        similarity = pathway_similarity
        basis = "共享机制主题" if shared_terms else "机制主题不足"
    elif dimension == "abundance":
        similarity = abundance_similarity
        basis = "丰度方向一致" if abundance_similarity >= 0.99 else "方向部分一致"
    elif dimension == "significance":
        similarity = evidence_similarity
        basis = "证据强度相近"
    else:
        metabolite_bonus = 1.0 if row_left["main_metabolite"] == row_right["main_metabolite"] and row_left["main_metabolite"] not in {"", "未提供"} else 0.0
        similarity = (0.45 * pathway_similarity) + (0.20 * abundance_similarity) + (0.25 * evidence_similarity) + (0.10 * metabolite_bonus)
        basis = "综合关联"

    return float(max(0.0, min(1.0, similarity))), basis, shared_terms


def _network_similarity_from_record(
    left: Dict[str, Any],
    right: Dict[str, Any],
    dimension: str,
) -> Tuple[float, str, List[str]]:
    shared_term_set = left["mechanism_term_set"] & right["mechanism_term_set"]
    union_term_set = left["mechanism_term_set"] | right["mechanism_term_set"]
    pathway_similarity = (len(shared_term_set) / len(union_term_set)) if union_term_set else 0.0
    abundance_similarity = 1.0 - (abs(left["direction_score"] - right["direction_score"]) / 2.0)
    evidence_similarity = _bounded_similarity(left["evidence_vector"], right["evidence_vector"])
    shared_terms = sorted(shared_term_set)

    if dimension == "pathway":
        similarity = pathway_similarity
        basis = "共享机制主题" if shared_terms else "机制主题不足"
    elif dimension == "abundance":
        similarity = abundance_similarity
        basis = "丰度方向一致" if abundance_similarity >= 0.99 else "方向部分一致"
    elif dimension == "significance":
        similarity = evidence_similarity
        basis = "证据强度相近"
    else:
        metabolite_bonus = 1.0 if left["main_metabolite"] == right["main_metabolite"] and left["main_metabolite"] not in {"", "未提供"} else 0.0
        similarity = (0.45 * pathway_similarity) + (0.20 * abundance_similarity) + (0.25 * evidence_similarity) + (0.10 * metabolite_bonus)
        basis = "综合关联"

    return float(max(0.0, min(1.0, similarity))), basis, shared_terms


def run_network_analysis(
    conn,
    dimension: str = "pathway",
    threshold: float = 0.5,
    scope: str = "full",
) -> Dict[str, Any]:
    df = load_profile_dataframe(conn, scope=scope)
    if df.empty:
        raise ValueError("当前分析范围为空，无法进行网络分析。")

    df = df.copy()
    records = []
    for row in df.itertuples(index=False):
        records.append(
            {
                "name": row.original_name,
                "canonical_name": row.canonical_name,
                "taxid": row.taxid,
                "evidence_score": float(row.evidence_score),
                "relative_abundance_change": row.relative_abundance_change,
                "significance_level": row.significance_level,
                "main_pathway": row.main_pathway,
                "main_metabolite": row.main_metabolite,
                "experimental_evidence": row.experimental_evidence,
                "mechanism_terms": list(row.mechanism_terms),
                "mechanism_term_set": set(row.mechanism_terms),
                "direction_score": float(row.direction_score),
                "evidence_vector": np.array(
                    [
                        float(row.significant_ratio),
                        float(row.evidence_ratio),
                        float(row.mean_relevance_score_norm),
                    ],
                    dtype=float,
                ),
            }
        )

    nodes = []
    graph = nx.Graph()
    for record in records:
        node = {
            "name": record["name"],
            "value": record["evidence_score"],
            "relative_abundance_change": record["relative_abundance_change"],
            "significance_level": record["significance_level"],
            "main_pathway": record["main_pathway"],
            "canonical_name": record["canonical_name"],
            "taxid": record["taxid"],
        }
        nodes.append(node)
        graph.add_node(record["name"], score=record["evidence_score"], change=record["relative_abundance_change"])

    edges = []
    for left_index, left in enumerate(records):
        for right in records[left_index + 1 :]:
            similarity, basis, shared_terms = _network_similarity_from_record(left, right, dimension)
            if similarity < threshold:
                continue
            description = (
                f"共享机制主题：{'、'.join(shared_terms[:3])}"
                if shared_terms
                else f"{basis}，证据相似度 {similarity:.2f}"
            )
            edge = {
                "source": left["name"],
                "target": right["name"],
                "value": float(similarity),
                "basis": basis,
                "description": description,
            }
            edges.append(edge)
            graph.add_edge(left["name"], right["name"], weight=float(similarity), basis=basis)

    degree_map = dict(graph.degree())
    weighted_degree_map = dict(graph.degree(weight="weight"))
    for node in nodes:
        node["connections"] = int(degree_map.get(node["name"], 0))
        node["weightedConnections"] = round(float(weighted_degree_map.get(node["name"], 0.0)), 3)

    if graph.number_of_edges() > 0:
        communities = list(nx.algorithms.community.greedy_modularity_communities(graph, weight="weight"))
    else:
        communities = [{node["name"]} for node in nodes]

    record_lookup = {record["name"]: record for record in records}
    functional_modules = []
    for community_index, community in enumerate(communities, start=1):
        member_records = [record_lookup[name] for name in community if name in record_lookup]
        term_counter = Counter(term for member in member_records for term in member["mechanism_terms"])
        top_terms = [term for term, _ in term_counter.most_common(2)]
        change_counts = Counter(member["relative_abundance_change"] for member in member_records)
        main_change = max(change_counts.items(), key=lambda item: item[1])[0] if change_counts else "unknown"
        avg_connections = float(np.mean([degree_map.get(name, 0) for name in community])) if community else 0.0
        avg_score = float(np.mean([member["evidence_score"] for member in member_records])) if member_records else 0.0
        functional_modules.append(
            {
                "name": " / ".join(top_terms) if top_terms else f"模块 {community_index}",
                "nodes": sorted(community),
                "avgConnections": f"{avg_connections:.1f}",
                "avgScore": f"{avg_score:.1f}",
                "mainChange": "increased" if main_change == "increase" else ("decreased" if main_change == "decrease" else "mixed"),
                "size": len(community),
            }
        )

    max_edges = len(nodes) * (len(nodes) - 1) / 2
    top_nodes = sorted(
        (
            {
                "name": node["name"],
                "connections": node["connections"],
                "score": round(node["value"], 2),
            }
            for node in nodes
        ),
        key=lambda item: (-item["connections"], -item["score"], item["name"]),
    )[:10]
    sorted_edges = sorted(edges, key=lambda item: (-item["value"], item["source"], item["target"]))
    strong_connections = [
        {
            "source": item["source"],
            "target": item["target"],
            "value": item["value"],
            "basis": item["basis"],
            "description": item["description"],
        }
        for item in sorted_edges[:15]
    ]
    for item in strong_connections:
        item["strength"] = round(item["value"] * 5, 2)

    visualization_edge_limit = max(1500, min(3000, len(nodes) * 4))
    visualization_edges = [
        {
            "source": item["source"],
            "target": item["target"],
            "value": round(float(item["value"]), 4),
            "basis": item["basis"],
        }
        for item in sorted_edges[:visualization_edge_limit]
    ]

    network_stats = [
        {"name": "nodes", "label": "节点数量", "value": len(nodes), "icon": "el-icon-s-promotion", "color": "linear-gradient(135deg, #667eea, #764ba2)"},
        {"name": "edges", "label": "连接数量", "value": len(edges), "icon": "el-icon-link", "color": "linear-gradient(135deg, #f093fb, #f5576c)"},
        {"name": "density", "label": "网络密度", "value": f"{(len(edges) / max_edges):.3f}" if max_edges else "0.000", "icon": "el-icon-data-analysis", "color": "linear-gradient(135deg, #4facfe, #00f2fe)"},
        {"name": "avgConnections", "label": "平均连接数", "value": f"{(2 * len(edges) / len(nodes)):.1f}" if nodes else "0.0", "icon": "el-icon-connection", "color": "linear-gradient(135deg, #43e97b, #38f9d7)"},
    ]

    return {
        "nodes": nodes,
        "edges": visualization_edges,
        "networkStats": network_stats,
        "strongConnections": strong_connections,
        "functionalModules": functional_modules,
        "topNodes": top_nodes,
        "scope": scope,
        "methodology": f"基于{SCOPE_DESCRIPTIONS.get(scope, SCOPE_DESCRIPTIONS['full'])}的机制主题 Jaccard 相似度、方向一致性与证据强度构建加权网络；功能模块使用 greedy modularity community detection 提取。",
    }


def _prepare_clustering_input(df: pd.DataFrame, feature_type: str) -> Tuple[np.ndarray, List[str], pd.DataFrame]:
    feature_frame, feature_names = _feature_frame(df, feature_type)
    imputer = SimpleImputer(strategy="constant", fill_value=0.0)
    scaler = StandardScaler()
    x = scaler.fit_transform(imputer.fit_transform(feature_frame))
    return x, feature_names, feature_frame


def _choose_dbscan_labels(x: np.ndarray) -> np.ndarray:
    if len(x) < 5:
        return DBSCAN(eps=1.0, min_samples=2).fit_predict(x)

    neighbors = min(5, len(x) - 1)
    nn = NearestNeighbors(n_neighbors=neighbors)
    nn.fit(x)
    distances, _ = nn.kneighbors(x)
    base_eps = float(np.median(distances[:, -1]))
    if base_eps <= 0:
        base_eps = 1.0
    min_samples = max(3, int(round(math.log2(len(x)))))

    candidate_labels = None
    candidate_score = -np.inf
    for multiplier in (0.8, 1.0, 1.2, 1.4, 1.6, 2.0):
        labels = DBSCAN(eps=base_eps * multiplier, min_samples=min_samples).fit_predict(x)
        valid_mask = labels != -1
        valid_labels = np.unique(labels[valid_mask])
        if valid_mask.sum() < 3 or len(valid_labels) < 2:
            if candidate_labels is None:
                candidate_labels = labels
            continue
        score = silhouette_score(x[valid_mask], labels[valid_mask])
        if score > candidate_score:
            candidate_labels = labels
            candidate_score = score

    if candidate_labels is None:
        candidate_labels = DBSCAN(eps=base_eps, min_samples=min_samples).fit_predict(x)
    return candidate_labels


def _cluster_model_labels(method: str, x: np.ndarray, n_clusters: int) -> np.ndarray:
    safe_clusters = max(2, min(n_clusters, max(2, len(x) - 1)))
    if method == "hierarchical":
        return AgglomerativeClustering(n_clusters=safe_clusters, linkage="ward").fit_predict(x)
    if method == "gmm":
        model = GaussianMixture(n_components=safe_clusters, covariance_type="full", random_state=RANDOM_STATE, n_init=10)
        model.fit(x)
        return model.predict(x)
    if method == "dbscan":
        return _choose_dbscan_labels(x)
    return KMeans(n_clusters=safe_clusters, n_init=50, random_state=RANDOM_STATE).fit_predict(x)


def _format_feature_label(name: str) -> str:
    return DISPLAY_LABELS.get(name, name)


def run_clustering_analysis(
    conn,
    method: str = "kmeans",
    n_clusters: int = 3,
    feature_type: str = "relevance",
    selected_names: Optional[Sequence[str]] = None,
    scope: str = "full",
) -> Dict[str, Any]:
    df = load_profile_dataframe(conn, scope=scope)
    if selected_names:
        selected_set = {str(name).strip() for name in selected_names if str(name).strip()}
        df = df[df["original_name"].isin(selected_set)].copy()

    if len(df) < 2:
        raise ValueError("聚类分析至少需要 2 个可用微生物。")

    x, feature_names, raw_feature_frame = _prepare_clustering_input(df, feature_type)
    labels = _cluster_model_labels(method, x, n_clusters)

    remapped_labels = labels.copy()
    if np.any(labels == -1):
        non_noise = [label for label in sorted(set(labels.tolist())) if label != -1]
        label_mapping = {label: index + 1 for index, label in enumerate(non_noise)}
        noise_label = len(non_noise) + 1
        remapped_labels = np.array([label_mapping.get(label, noise_label) for label in labels], dtype=int)
    else:
        unique_labels = sorted(set(labels.tolist()))
        label_mapping = {label: index + 1 for index, label in enumerate(unique_labels)}
        remapped_labels = np.array([label_mapping[label] for label in labels], dtype=int)

    valid_mask = labels != -1
    valid_cluster_labels = labels[valid_mask] if valid_mask.any() else labels
    unique_valid_labels = np.unique(valid_cluster_labels)

    if valid_mask.sum() >= 3 and len(unique_valid_labels) >= 2:
        silhouette_global = float(silhouette_score(x[valid_mask], valid_cluster_labels))
        silhouette_local = np.zeros(len(df))
        silhouette_local[valid_mask] = silhouette_samples(x[valid_mask], valid_cluster_labels)
        calinski = float(calinski_harabasz_score(x[valid_mask], valid_cluster_labels))
        davies = float(davies_bouldin_score(x[valid_mask], valid_cluster_labels))
    else:
        silhouette_global = 0.0
        silhouette_local = np.zeros(len(df))
        calinski = 0.0
        davies = 0.0

    pca = PCA(n_components=2, random_state=RANDOM_STATE)
    coordinates = pca.fit_transform(x) if x.shape[1] >= 2 else np.column_stack([x[:, 0], np.zeros(len(x))])

    clustered_microorganisms = []
    for (_, row), cluster_label, point in zip(df.iterrows(), remapped_labels, coordinates):
        clustered_microorganisms.append(
            {
                "id": row["original_name"],
                "microorganism": row["original_name"],
                "microorganism_id": row["microorganism_id"],
                "cluster": int(cluster_label),
                "relevance_score": float(row["relevance_score"]),
                "significance_level": row["significance_level"],
                "relative_abundance_change": row["relative_abundance_change"],
                "main_pathway": row["main_pathway"],
                "main_metabolite": row["main_metabolite"],
                "experimental_evidence": row["experimental_evidence"],
                "canonical_name": row["canonical_name"],
                "taxid": row["taxid"],
                "point": [float(point[0]), float(point[1])],
            }
        )

    cluster_characteristics = []
    for cluster_label in sorted(set(remapped_labels.tolist())):
        members = df[remapped_labels == cluster_label].copy()
        direction_counts = members["relative_abundance_change"].value_counts().to_dict()
        dominant_direction = max(direction_counts.items(), key=lambda item: item[1])[0] if direction_counts else "unknown"
        mechanism_counter = Counter(term for terms in members["mechanism_terms"] for term in terms)
        top_terms = [term for term, _ in mechanism_counter.most_common(2)]
        avg_score = float(members["mean_relevance_score"].mean()) if not members.empty else 0.0
        avg_significance = float(members["significant_ratio"].mean()) if not members.empty else 0.0
        evidence_ratio = float(members["evidence_ratio"].mean()) if not members.empty else 0.0
        evidence_level = "高证据" if avg_score >= 75 and avg_significance >= 0.6 else ("中等证据" if avg_score >= 60 else "探索性")
        dominant_feature = " / ".join(top_terms) if top_terms else ("丰度增加" if dominant_direction == "increase" else ("丰度减少" if dominant_direction == "decrease" else "方向混合"))
        feature_description = (
            f"主要机制主题：{'、'.join(top_terms)}；平均显著性比例 {avg_significance:.2f}"
            if top_terms
            else f"该亚型以 {dominant_direction} 方向为主，实验依据比例 {evidence_ratio:.2f}"
        )
        cluster_characteristics.append(
            {
                "cluster": int(cluster_label),
                "size": int(len(members)),
                "dominantFeature": dominant_feature,
                "featureDescription": feature_description,
                "riskLevel": evidence_level,
                "avgScore": f"{avg_score / 10.0:.2f}",
                "experimentalRatio": f"{evidence_ratio:.2f}",
                "mainPathways": " / ".join(top_terms) if top_terms else "未提供",
                "microorganisms": members["original_name"].tolist()[:5],
            }
        )

    feature_correlations = []
    if valid_mask.sum() >= 3 and len(unique_valid_labels) >= 2 and raw_feature_frame.shape[1] > 0:
        scores, p_values = f_classif(raw_feature_frame.iloc[valid_mask].values, valid_cluster_labels)
        finite_scores = np.nan_to_num(scores, nan=0.0, posinf=0.0, neginf=0.0)
        max_score = float(finite_scores.max()) if len(finite_scores) else 0.0
        for feature_name, score_value, p_value in sorted(
            zip(raw_feature_frame.columns, finite_scores, p_values),
            key=lambda item: item[1],
            reverse=True,
        )[:8]:
            feature_correlations.append(
                {
                    "feature": _format_feature_label(feature_name),
                    "type": "机制特征" if feature_name not in DISPLAY_LABELS else "数值特征",
                    "strength": float(score_value / max_score) if max_score > 0 else 0.0,
                    "description": f"ANOVA F={score_value:.2f}, p={p_value:.3g}",
                }
            )

    cluster_points = []
    for (_, row), cluster_label, point, silhouette_value in zip(df.iterrows(), remapped_labels, coordinates, silhouette_local):
        cluster_points.append(
            {
                "name": row["original_name"],
                "value": [float(point[0]), float(point[1])],
                "cluster": int(cluster_label),
                "relevance": float(row["relevance_score"]),
                "significance": row["significance_level"],
                "silhouette": float(silhouette_value),
            }
        )

    return {
        "rows": clustered_microorganisms,
        "results": {
            "silhouetteScore": silhouette_global,
            "calinskiScore": calinski,
            "daviesScore": davies,
            "clusterCount": int(len(sorted(set(remapped_labels.tolist())))),
            "featureCount": int(raw_feature_frame.shape[1]),
        },
        "clusterCharacteristics": cluster_characteristics,
        "featureCorrelations": feature_correlations,
        "visualizationData": {
            "dimensions": "pca",
            "clusterPoints": cluster_points,
            "silhouetteValues": [float(value) for value in silhouette_local.tolist()],
        },
        "scope": scope,
        "methodology": f"{SCOPE_DESCRIPTIONS.get(scope, SCOPE_DESCRIPTIONS['full'])}采用标准化特征矩阵聚类，质量指标包括 silhouette、Calinski-Harabasz 和 Davies-Bouldin 指数；二维可视化使用 PCA。",
    }


def _classification_feature_frame(df: pd.DataFrame) -> Tuple[pd.DataFrame, List[str]]:
    term_names, term_matrix = _term_matrix(df, min_support=5)
    feature_frame = pd.concat([df[CLASSIFICATION_NUMERIC_FEATURES].copy(), term_matrix], axis=1).fillna(0.0)
    return feature_frame, list(feature_frame.columns)


def _classification_pipeline(model_name: str, feature_selection: str, n_features: int) -> Pipeline:
    _, estimator = _build_classifier(model_name)
    return Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="constant", fill_value=0.0)),
            ("scaler", StandardScaler()),
            ("selector", _feature_selector(feature_selection, n_features)),
            ("model", estimator),
        ]
    )


def _mean_roc_curve(y_true: np.ndarray, y_score: np.ndarray) -> List[List[float]]:
    fpr, tpr, _ = roc_curve(y_true, y_score)
    return [[float(x), float(y)] for x, y in zip(fpr, tpr)]


def train_signature_classifier(
    conn,
    model_name: str = "random_forest",
    feature_selection: str = "top10",
    test_size: float = 0.2,
    scope: str = "full",
) -> Dict[str, Any]:
    df = load_profile_dataframe(conn, scope=scope)
    labeled = df[df["analysis_label"].notna()].copy()
    unlabeled_count = int(df["analysis_label"].isna().sum())
    if labeled.empty or labeled["analysis_label"].nunique() < 2:
        raise ValueError("当前分析范围缺少可用于监督分类的升高型/降低型微生物。")

    x_frame, feature_names = _classification_feature_frame(labeled)
    x = x_frame.values
    y = labeled["analysis_label"].astype(int).values
    model_display_name, _ = _build_classifier(model_name)

    splitter = StratifiedShuffleSplit(
        n_splits=15,
        test_size=min(max(float(test_size), 0.1), 0.5),
        random_state=RANDOM_STATE,
    )

    y_true_all = []
    y_score_all = []
    y_pred_all = []
    split_metrics = []
    confusion_matrices = []
    start_time = time.perf_counter()
    for train_index, test_index in splitter.split(x, y):
        pipeline = _classification_pipeline(model_name, feature_selection, len(feature_names))
        pipeline.fit(x[train_index], y[train_index])
        split_scores = pipeline.predict_proba(x[test_index])[:, 1]
        split_predictions = (split_scores >= 0.5).astype(int)
        y_true_split = y[test_index]

        y_true_all.extend(y_true_split.tolist())
        y_score_all.extend(split_scores.tolist())
        y_pred_all.extend(split_predictions.tolist())
        split_metrics.append(
            {
                "accuracy": accuracy_score(y_true_split, split_predictions),
                "auc": roc_auc_score(y_true_split, split_scores),
                "precision": precision_score(y_true_split, split_predictions, zero_division=0),
                "recall": recall_score(y_true_split, split_predictions, zero_division=0),
                "f1": f1_score(y_true_split, split_predictions, zero_division=0),
            }
        )
        confusion_matrices.append(confusion_matrix(y_true_split, split_predictions, labels=[1, 0]))

    training_time = time.perf_counter() - start_time
    y_true_array = np.asarray(y_true_all, dtype=int)
    y_score_array = np.asarray(y_score_all, dtype=float)
    y_pred_array = np.asarray(y_pred_all, dtype=int)

    mean_confusion = np.mean(np.asarray(confusion_matrices), axis=0)
    final_pipeline = _classification_pipeline(model_name, feature_selection, len(feature_names))
    final_pipeline.fit(x, y)
    importance = permutation_importance(
        final_pipeline,
        x,
        y,
        n_repeats=20,
        random_state=RANDOM_STATE,
        scoring="roc_auc",
    )
    class_means = {
        1: x_frame[y == 1].mean(axis=0),
        0: x_frame[y == 0].mean(axis=0),
    }
    top_features = []
    for column_name, importance_value in sorted(
        zip(x_frame.columns, importance.importances_mean),
        key=lambda item: item[1],
        reverse=True,
    )[:8]:
        trend = "increase" if class_means[1][column_name] >= class_means[0][column_name] else "decrease"
        top_features.append(
            {
                "microorganism": _format_feature_label(column_name),
                "microorganism_id": "机制特征" if column_name not in DISPLAY_LABELS else "数值特征",
                "importance": float(max(0.0, importance_value)),
                "trend": trend,
                "relevance_score": float(max(0.0, importance_value) * 10.0),
                "score": float(min(10.0, max(0.0, importance_value) * 10.0)),
            }
        )

    return {
        "metrics": {
            "accuracy": float(accuracy_score(y_true_array, y_pred_array)),
            "auc": float(roc_auc_score(y_true_array, y_score_array)),
            "precision": float(precision_score(y_true_array, y_pred_array, zero_division=0)),
            "recall": float(recall_score(y_true_array, y_pred_array, zero_division=0)),
            "f1": float(f1_score(y_true_array, y_pred_array, zero_division=0)),
            "trainingSamples": int(len(y)),
            "featureCount": int(x_frame.shape[1]),
            "trainingTime": round(training_time, 2),
            "confusionMatrix": {
                "tp": int(round(mean_confusion[0, 0])),
                "fn": int(round(mean_confusion[0, 1])),
                "fp": int(round(mean_confusion[1, 0])),
                "tn": int(round(mean_confusion[1, 1])),
            },
            "validationStrategy": "15次分层重复留出验证",
        },
        "rocCurve": _mean_roc_curve(y_true_array, y_score_array),
        "topFeatures": top_features,
        "distribution": {
            "categories": ["AD相关升高型", "AD相关降低型", "混合/不确定"],
            "values": [
                int((y == 1).sum()),
                int((y == 0).sum()),
                unlabeled_count,
            ],
        },
        "model": {
            "name": model_name,
            "displayName": model_display_name,
            "featureSelection": feature_selection,
        },
        "methodology": f"{SCOPE_DESCRIPTIONS.get(scope, SCOPE_DESCRIPTIONS['full'])}按 consensus_direction 构建升高型/降低型监督分类任务，采用分层重复留出验证与 permutation importance 解释特征。",
        "scope": scope,
        "warning": "该模型用于阿尔茨海默病相关微生物方向性研究，不是患者层面的临床诊断器。",
    }


def predict_signature_score(
    conn,
    selected_features: Sequence[Dict[str, Any]],
    model_name: str = "random_forest",
    feature_selection: str = "top10",
    scope: str = "full",
) -> Dict[str, Any]:
    if not selected_features:
        raise ValueError("请至少选择一个微生物特征。")

    df = load_profile_dataframe(conn, scope=scope)
    labeled = df[df["analysis_label"].notna()].copy()
    if labeled.empty:
        raise ValueError("当前分析范围缺少可用于训练风险签名模型的数据。")

    x_frame, feature_names = _classification_feature_frame(df)
    labeled_x_frame = x_frame.loc[labeled.index]
    pipeline = _classification_pipeline(model_name, feature_selection, len(feature_names))
    pipeline.fit(labeled_x_frame.values, labeled["analysis_label"].astype(int).values)

    lookup = {str(row["original_name"]).strip().lower(): index for index, row in df.iterrows()}
    canonical_lookup = {
        str(row["canonical_name"]).strip().lower(): index
        for index, row in df.iterrows()
        if str(row["canonical_name"]).strip()
    }

    matched_rows = []
    unresolved = []
    for item in selected_features:
        query_name = str(item.get("microorganism") or item.get("name") or "").strip()
        if not query_name:
            continue
        lookup_key = query_name.lower()
        row_index = lookup.get(lookup_key, canonical_lookup.get(lookup_key))
        if row_index is None:
            unresolved.append(query_name)
            continue
        abundance = float(item.get("abundance", 1.0) or 1.0)
        row = df.loc[row_index]
        probability = float(pipeline.predict_proba(x_frame.loc[[row_index]].values)[0, 1])
        matched_rows.append(
            {
                "microorganism": row["original_name"],
                "canonical_name": row["canonical_name"],
                "taxid": row["taxid"],
                "weight": abundance,
                "probability": probability,
                "relative_abundance_change": row["relative_abundance_change"],
                "mechanism_terms": row["mechanism_terms"],
            }
        )

    if not matched_rows:
        raise ValueError("所选微生物未能匹配到当前数据库分析范围，请检查名称是否规范。")

    weights = np.asarray([max(item["weight"], 0.0) for item in matched_rows], dtype=float)
    if float(weights.sum()) <= 0:
        weights = np.ones(len(matched_rows), dtype=float)
    probabilities = np.asarray([item["probability"] for item in matched_rows], dtype=float)
    weighted_probability = float(np.average(probabilities, weights=weights))
    separation = float(np.average(np.abs(probabilities - 0.5) * 2.0, weights=weights))
    confidence = min(0.99, max(0.5, 0.55 + 0.4 * separation))

    if weighted_probability >= 0.66:
        label = "AD升高型特征占优"
        risk_level = "high-risk"
    elif weighted_probability <= 0.34:
        label = "AD降低型特征占优"
        risk_level = "low-risk"
    else:
        label = "方向混合 / 证据不确定"
        risk_level = "medium-risk"

    top_contributors = sorted(
        matched_rows,
        key=lambda item: abs(item["probability"] - 0.5) * item["weight"],
        reverse=True,
    )[:5]

    return {
        "probability": weighted_probability,
        "label": label,
        "confidence": confidence,
        "riskLevel": risk_level,
        "matchedFeatures": matched_rows,
        "topContributors": top_contributors,
        "unresolved": unresolved,
        "warning": "该结果表示文献证据驱动的阿尔茨海默病相关微生物风险签名方向，不代表临床诊断结论。",
    }
