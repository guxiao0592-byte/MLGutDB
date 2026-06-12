import csv
import hashlib
import json
import math
import os
import re
import sqlite3
import time
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

import pandas as pd
import requests
from requests import RequestException


BASE_DIR = Path(__file__).resolve().parent
REFERENCE_DIR = BASE_DIR / "reference_data"
DEFAULT_QPS_CACHE = BASE_DIR / "data" / "efsa_qps_ps23.xlsx"
SOURCE_TABLE_NAME = "microorganism_alzheimer"
INTEGRATION_BUILD_VERSION = "2026-03-17-auto-refresh-v1"
DATABASE_STATE_CACHE: Dict[str, tuple[Any, Any]] = {}
EFSA_QPS_URL = (
    "https://zenodo.org/records/18329226/files/"
    "Appendix%20E%20Updated%20list%20of%20QPS%20recommended%20biological%20agents_PS%2023.xlsx?download=1"
)

GENERIC_NAME_PATTERNS = [
    r"\bmicrobiota\b",
    r"\bmicrobiome\b",
    r"\bbacteria\b",
    r"\bflora\b",
    r"\bprobiotics?\b",
    r"\bcommunity\b",
    r"\bdiversity\b",
    r"\bgenera\b",
    r"\bspecies\b",
    r"\bfeatures?\b",
    r"\bmetabolites?\b",
    r"\bshort-chain\b",
    r"\bpathway\b",
    r"\bmetabolism\b",
    r"\bamyloid\b",
    r"\bneuroinflammation\b",
    r"\bgo\b",
    r"\bko\b",
    r"\badas\b",
    r"\bscfa\b",
]
GENERIC_NAME_RE = re.compile("|".join(GENERIC_NAME_PATTERNS), re.IGNORECASE)
NON_GUT_TEXT_RE = re.compile(
    r"\boral\b|\bperiodontal\b|\bsaliva\b|\bmouth\b|\bgingival\b|\btooth\b|\bdental\b",
    re.IGNORECASE,
)
NON_TAXONIC_RE = re.compile(r"^\d+\s+(genera|species|order|phylum|features?)$", re.IGNORECASE)
STRAIN_TOKEN_RE = re.compile(
    r"\b(?:CAG:\d+|DSM\s*\d+|ATCC\s*\d+|JCM\s*\d+|M-?\d+\w*|N\d+\w*|BBi\d+|BLa\d+|YLGB-\d+|CNCM\s*I-?\d+)\b",
    re.IGNORECASE,
)
SP_RE = re.compile(r"\bspp?\.?$", re.IGNORECASE)
MICROORGANISM_ID_RE = re.compile(r"^(?P<rank>[A-Za-z_]+):(?P<taxid>\d+)$")
NON_GUT_TAXA = {
    "porphyromonas gingivalis",
    "aggregatibacter actinomycetemcomitans",
    "actinomyces naeslundii",
}

SOURCE_METADATA = {
    "NCBI_TAXONOMY": {
        "source_name": "NCBI Taxonomy",
        "source_version": "live",
        "source_url": "https://www.ncbi.nlm.nih.gov/taxonomy",
        "source_publication_date": "",
        "regulatory_category": "taxonomy_reference",
    },
    "NCBI_ASSEMBLY": {
        "source_name": "NCBI Assembly",
        "source_version": "live",
        "source_url": "https://www.ncbi.nlm.nih.gov/assembly/",
        "source_publication_date": "",
        "regulatory_category": "sequence_database",
    },
    "NCBI_NUCCORE": {
        "source_name": "NCBI Nucleotide",
        "source_version": "live",
        "source_url": "https://www.ncbi.nlm.nih.gov/nuccore/",
        "source_publication_date": "",
        "regulatory_category": "sequence_database",
    },
    "EFSA_QPS_2025": {
        "source_name": "EFSA QPS PS23 list",
        "source_version": "PS23",
        "source_url": "https://zenodo.org/records/18329226",
        "source_publication_date": "2026-01-22",
        "regulatory_category": "safety_assessment_reference",
    },
    "NHC_FOOD_2022": {
        "source_name": "国家卫生健康委可用于食品的菌种名单",
        "source_version": "2022年第4号更新",
        "source_url": "https://www.nhc.gov.cn/sps/c100087/202208/9e1dfdedbc0143879284dae3f9367478.shtml",
        "source_publication_date": "2022-08-18",
        "regulatory_category": "national_food_use_list",
    },
    "NHC_INFANT_2022": {
        "source_name": "国家卫生健康委可用于婴幼儿食品的菌种名单",
        "source_version": "2022年第4号更新",
        "source_url": "https://www.nhc.gov.cn/sps/c100087/202208/9e1dfdedbc0143879284dae3f9367478.shtml",
        "source_publication_date": "2022-08-18",
        "regulatory_category": "national_infant_food_list",
    },
    "NHC_FOOD_2025": {
        "source_name": "国家卫生健康委新增可用于食品菌种公告",
        "source_version": "2025年第4号",
        "source_url": "https://www.nhc.gov.cn/sps/c100087/202507/f7de435b03e049d3a5b3acd8f6eabd72.shtml",
        "source_publication_date": "2025-07-11",
        "regulatory_category": "national_food_use_list",
    },
    "NHC_FOOD_2023": {
        "source_name": "国家卫生健康委新增可用于食品菌种公告",
        "source_version": "2023年新食品原料公告",
        "source_url": "https://www.nhc.gov.cn/sps/c100087/202310/40fd38da40104cb29c162c8049adc0ae.shtml",
        "source_publication_date": "2023-10-07",
        "regulatory_category": "national_food_use_list",
    },
}

MECHANISM_FEATURE_RULES = {
    "immune_inflammation": [
        "inflamm", "cytokine", "immune", "microglia", "nf-kb", "tnf", "il-", "treg", "th17",
        "anti-inflammatory", "pro-inflammatory",
    ],
    "gut_barrier": [
        "gut barrier", "intestinal barrier", "tight junction", "permeability", "mucus", "mucin",
        "leaky gut", "epithelial",
    ],
    "short_chain_fatty_acid": [
        "short-chain fatty acid", "short chain fatty acid", "scfa", "butyrate", "propionate", "acetate",
    ],
    "tryptophan_indole": [
        "tryptophan", "indole", "kynuren", "serotonin", "5-hydroxyindole",
    ],
    "bile_acid": [
        "bile acid", "deoxycholic", "chenodeoxycholic", "ursodeoxy", "taurocholic", "cholate",
    ],
    "lipid_metabolism": [
        "lipid", "linoleic", "fatty acid", "cholesterol", "ceramide", "phospholipid",
    ],
    "glucose_energy": [
        "glucose", "insulin", "energy", "mitochond", "beta-oxidation", "metabolic",
    ],
    "amyloid_tau_pathology": [
        "amyloid", "aβ", "beta-amyloid", "tau", "plaque", "neurofibrillary",
    ],
    "oxidative_stress": [
        "oxidative", "reactive oxygen", "ros", "antioxidant", "ferroptosis",
    ],
    "neuroactive_signaling": [
        "gaba", "dopamine", "acetylcholine", "neurotransmitter", "synaptic", "bdnf", "vagus",
    ],
    "endotoxin_lps": [
        "lipopolysaccharide", "lps", "endotoxin", "gram-negative",
    ],
}


def get_db_connection(database_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(database_path, timeout=30, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA busy_timeout=30000;")
    return conn


def ensure_integrated_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS curated_microorganism_index (
            original_name TEXT PRIMARY KEY,
            normalized_name TEXT NOT NULL,
            canonical_name TEXT,
            canonical_name_lower TEXT,
            taxid INTEGER,
            rank TEXT,
            lineage TEXT,
            lineage_json TEXT,
            synonyms_json TEXT,
            match_status TEXT NOT NULL,
            matched_query TEXT,
            curation_category TEXT NOT NULL,
            curation_status TEXT NOT NULL,
            gut_relevance TEXT NOT NULL,
            issue_flags_json TEXT NOT NULL,
            source_record_count INTEGER NOT NULL DEFAULT 0,
            source_pubmed_count INTEGER NOT NULL DEFAULT 0,
            increase_count INTEGER NOT NULL DEFAULT 0,
            decrease_count INTEGER NOT NULL DEFAULT 0,
            significant_count INTEGER NOT NULL DEFAULT 0,
            evidence_yes_count INTEGER NOT NULL DEFAULT 0,
            assembly_count INTEGER,
            nuccore_16s_count INTEGER,
            example_pubmed_ids TEXT,
            review_note TEXT,
            last_synced_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_curated_taxid ON curated_microorganism_index(taxid);
        CREATE INDEX IF NOT EXISTS idx_curated_status ON curated_microorganism_index(curation_status);
        CREATE INDEX IF NOT EXISTS idx_curated_rank ON curated_microorganism_index(rank);
        CREATE INDEX IF NOT EXISTS idx_curated_canonical_lower ON curated_microorganism_index(canonical_name_lower);

        CREATE TABLE IF NOT EXISTS curated_reference_catalog (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_key TEXT NOT NULL,
            source_name TEXT NOT NULL,
            source_version TEXT NOT NULL,
            source_url TEXT NOT NULL,
            source_publication_date TEXT,
            regulatory_category TEXT NOT NULL,
            application_scope TEXT NOT NULL,
            official_name TEXT NOT NULL,
            normalized_name TEXT NOT NULL,
            canonical_name TEXT,
            canonical_name_lower TEXT,
            taxid INTEGER,
            rank TEXT,
            qualification TEXT,
            notes TEXT,
            last_synced_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_reference_taxid ON curated_reference_catalog(taxid);
        CREATE INDEX IF NOT EXISTS idx_reference_scope ON curated_reference_catalog(application_scope);
        CREATE INDEX IF NOT EXISTS idx_reference_canonical_lower ON curated_reference_catalog(canonical_name_lower);

        CREATE TABLE IF NOT EXISTS curated_food_intersection (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            original_name TEXT NOT NULL,
            canonical_name TEXT,
            taxid INTEGER,
            source_key TEXT NOT NULL,
            source_name TEXT NOT NULL,
            source_version TEXT NOT NULL,
            source_url TEXT NOT NULL,
            regulatory_category TEXT NOT NULL,
            application_scope TEXT NOT NULL,
            official_name TEXT NOT NULL,
            official_taxid INTEGER,
            match_level TEXT NOT NULL,
            qualification TEXT,
            last_synced_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_food_intersection_name ON curated_food_intersection(original_name);
        CREATE INDEX IF NOT EXISTS idx_food_intersection_taxid ON curated_food_intersection(taxid);

        CREATE TABLE IF NOT EXISTS curated_external_database_profile (
            original_name TEXT PRIMARY KEY,
            canonical_name TEXT,
            taxid INTEGER,
            rank TEXT,
            ncbi_taxonomy_url TEXT NOT NULL,
            assembly_count INTEGER,
            representative_assemblies_json TEXT NOT NULL,
            nuccore_total_count INTEGER,
            nuccore_16s_count INTEGER,
            representative_16s_sequences_json TEXT NOT NULL,
            biosample_count INTEGER,
            representative_biosamples_json TEXT NOT NULL,
            bioproject_count INTEGER,
            representative_bioprojects_json TEXT NOT NULL,
            source_databases_json TEXT NOT NULL,
            last_synced_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_external_profile_taxid ON curated_external_database_profile(taxid);

        CREATE TABLE IF NOT EXISTS curated_microorganism_profile (
            original_name TEXT PRIMARY KEY,
            canonical_name TEXT,
            taxid INTEGER,
            rank TEXT,
            strain_signature TEXT,
            consensus_direction TEXT NOT NULL,
            mean_relevance_score REAL,
            max_relevance_score REAL,
            significant_ratio REAL,
            evidence_ratio REAL,
            country_count INTEGER NOT NULL DEFAULT 0,
            journal_count INTEGER NOT NULL DEFAULT 0,
            primary_pathway TEXT,
            primary_metabolite TEXT,
            country_distribution_json TEXT NOT NULL,
            journal_distribution_json TEXT NOT NULL,
            pathway_distribution_json TEXT NOT NULL,
            metabolite_distribution_json TEXT NOT NULL,
            food_sources_json TEXT NOT NULL,
            pubmed_ids_json TEXT NOT NULL,
            record_ids_json TEXT NOT NULL,
            direct_food_use_hits INTEGER NOT NULL DEFAULT 0,
            infant_food_use_hits INTEGER NOT NULL DEFAULT 0,
            qps_reference_hits INTEGER NOT NULL DEFAULT 0,
            production_only_hits INTEGER NOT NULL DEFAULT 0,
            assembly_count INTEGER,
            nuccore_16s_count INTEGER,
            last_synced_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_profile_taxid ON curated_microorganism_profile(taxid);
        CREATE INDEX IF NOT EXISTS idx_profile_consensus ON curated_microorganism_profile(consensus_direction);

        CREATE TABLE IF NOT EXISTS curated_build_metadata (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        """
    )
    conn.commit()


def table_exists(conn: sqlite3.Connection, table_name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table_name,),
    ).fetchone()
    return row is not None


def get_build_metadata_map(conn: sqlite3.Connection) -> Dict[str, str]:
    if not table_exists(conn, "curated_build_metadata"):
        return {}
    return {
        row["key"]: row["value"]
        for row in conn.execute("SELECT key, value FROM curated_build_metadata").fetchall()
    }


def _quote_identifier(identifier: str) -> str:
    return '"' + str(identifier).replace('"', '""') + '"'


def _normalize_snapshot_value(value: Any) -> Any:
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, (bytes, bytearray)):
        return value.hex()
    return value


def get_database_file_state(conn: sqlite3.Connection) -> Dict[str, Any]:
    database_rows = conn.execute("PRAGMA database_list").fetchall()
    main_file = next((row["file"] for row in database_rows if row["name"] == "main"), "")
    if not main_file or not os.path.exists(main_file):
        return {"path": main_file, "mtime_ns": None, "size": None}
    stat_result = os.stat(main_file)
    return {
        "path": main_file,
        "mtime_ns": stat_result.st_mtime_ns,
        "size": stat_result.st_size,
    }


def compute_source_snapshot(
    conn: sqlite3.Connection,
    table_name: str = SOURCE_TABLE_NAME,
) -> Dict[str, Any]:
    if not table_exists(conn, table_name):
        raise ValueError(f"源数据表不存在: {table_name}")

    pragma_rows = conn.execute(f"PRAGMA table_info({_quote_identifier(table_name)})").fetchall()
    column_names = [row["name"] for row in pragma_rows]
    schema_payload = [
        {
            "cid": row["cid"],
            "name": row["name"],
            "type": row["type"],
            "notnull": row["notnull"],
            "default": row["dflt_value"],
            "pk": row["pk"],
        }
        for row in pragma_rows
    ]
    schema_signature = hashlib.sha256(
        json.dumps(schema_payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")
    ).hexdigest()

    order_column = "id" if "id" in column_names else "rowid"
    select_clause = ", ".join(_quote_identifier(column_name) for column_name in column_names)
    if order_column == "rowid":
        row_query = f"SELECT {select_clause} FROM {_quote_identifier(table_name)} ORDER BY rowid ASC"
    else:
        row_query = (
            f"SELECT {select_clause} FROM {_quote_identifier(table_name)} "
            f"ORDER BY {_quote_identifier(order_column)} ASC"
        )

    row_count = 0
    hasher = hashlib.sha256()
    for row in conn.execute(row_query):
        payload = {
            column_name: _normalize_snapshot_value(row[column_name])
            for column_name in column_names
        }
        hasher.update(
            json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=False, default=str).encode("utf-8")
        )
        hasher.update(b"\n")
        row_count += 1

    distinct_microorganisms = 0
    if "microorganism" in column_names:
        row = conn.execute(
            f"SELECT COUNT(DISTINCT {_quote_identifier('microorganism')}) AS c "
            f"FROM {_quote_identifier(table_name)}"
        ).fetchone()
        distinct_microorganisms = int(row["c"] or 0)

    return {
        "table_name": table_name,
        "row_count": row_count,
        "distinct_microorganisms": distinct_microorganisms,
        "schema_signature": schema_signature,
        "data_fingerprint": hasher.hexdigest(),
        "columns": column_names,
    }


def mark_integrated_content_stale(conn: sqlite3.Connection, reason: str) -> None:
    ensure_integrated_schema(conn)
    now_iso = datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
    update_build_metadata(
        conn,
        {
            "refresh_state": "dirty",
            "refresh_reason": reason,
            "refresh_requested_at": now_iso,
        },
        now_iso,
    )


def normalize_microorganism_name(name: str) -> str:
    name = (name or "").strip()
    name = re.sub(r"\s+", " ", name)
    name = name.replace("（", "(").replace("）", ")")
    return name


def lower_name(name: Optional[str]) -> str:
    return normalize_microorganism_name(name or "").lower()


def generate_lookup_candidates(name: str) -> List[str]:
    cleaned = normalize_microorganism_name(name)
    if not cleaned:
        return []

    candidates = [cleaned]
    bare = re.sub(r"[()]", "", cleaned)
    if bare != cleaned:
        candidates.append(bare)

    stripped = STRAIN_TOKEN_RE.sub("", cleaned)
    stripped = re.sub(r"\s+", " ", stripped).strip(" -_/")
    if stripped and stripped not in candidates:
        candidates.append(stripped)

    if SP_RE.search(cleaned) or re.search(r"\bsp\.\b", cleaned, re.IGNORECASE):
        genus = cleaned.split()[0]
        if genus and genus not in candidates:
            candidates.append(genus)

    parts = cleaned.split()
    if len(parts) >= 3 and parts[2].lower() != "subsp.":
        species_candidate = " ".join(parts[:2])
        if species_candidate not in candidates:
            candidates.append(species_candidate)
    if len(parts) >= 4 and parts[2].lower() == "subsp.":
        subspecies_candidate = " ".join(parts[:4])
        if subspecies_candidate not in candidates:
            candidates.append(subspecies_candidate)

    unique_candidates: List[str] = []
    seen = set()
    for candidate in candidates:
        key = lower_name(candidate)
        if key and key not in seen:
            unique_candidates.append(candidate)
            seen.add(key)
    return unique_candidates


def looks_non_taxonomic(name: str) -> bool:
    normalized = normalize_microorganism_name(name)
    lowered = normalized.lower()
    if not lowered:
        return True
    if NON_TAXONIC_RE.match(lowered):
        return True
    if GENERIC_NAME_RE.search(lowered):
        return True
    if re.match(r"^[\d\W_]+$", lowered):
        return True
    if re.search(r"\b(amyloid|lipopolysaccharide|lps|ferroptosis|cognitive|pathology|gpr\d+)\b", lowered):
        return True
    return False


def parse_microorganism_id_hint(raw_value: Optional[str]) -> Optional[Dict[str, Any]]:
    normalized = normalize_microorganism_name(raw_value or "")
    match = MICROORGANISM_ID_RE.match(normalized)
    if not match:
        return None
    return {
        "declared_rank": match.group("rank").lower(),
        "taxid": int(match.group("taxid")),
        "raw_value": normalized,
    }


def classify_record_name_match(record: Dict[str, Any], candidate: str) -> Optional[str]:
    candidate_key = lower_name(candidate)
    if not candidate_key:
        return None
    if candidate_key == lower_name(record.get("scientific_name")):
        return "scientific_name_exact"
    for synonym in record.get("synonyms", []):
        if candidate_key == lower_name(synonym):
            return "synonym_exact"
    return None


def extract_strain_signature(name: Optional[str]) -> tuple[str, ...]:
    normalized = normalize_microorganism_name(name or "")
    matched_tokens = {
        re.sub(r"\s+", "", token).lower()
        for token in STRAIN_TOKEN_RE.findall(normalized)
        if token
    }
    if matched_tokens:
        return tuple(sorted(matched_tokens))

    parts = normalized.split()
    if len(parts) <= 2:
        return ()

    core_length = 2
    if len(parts) >= 4 and parts[2].lower() in {"subsp.", "ssp.", "subsp"}:
        core_length = 4
    elif len(parts) >= 4 and parts[1].lower() == "sp.":
        core_length = 2

    residual_parts = parts[core_length:]
    if residual_parts and residual_parts[0].lower() == "strain":
        residual_parts = residual_parts[1:]
    residual = " ".join(residual_parts).strip()
    if not residual or not any(char.isdigit() for char in residual):
        return ()
    return (re.sub(r"[\s()]+", "", residual).lower(),)


def food_intersection_priority(row: sqlite3.Row) -> tuple[int, int, str]:
    canonical_match = int(lower_name(row["official_name"]) == lower_name(row["canonical_name"]))
    return (
        canonical_match,
        -len(normalize_microorganism_name(row["official_name"])),
        lower_name(row["official_name"]),
    )


def serialize_distribution(counter: Counter[str], limit: int = 10) -> List[Dict[str, Any]]:
    items = [
        {"label": label, "count": count}
        for label, count in sorted(counter.items(), key=lambda item: (-item[1], item[0]))
        if label
    ]
    return items[:limit]


def determine_consensus_direction(increase_count: int, decrease_count: int) -> str:
    if increase_count > 0 and decrease_count == 0:
        return "increased_only"
    if decrease_count > 0 and increase_count == 0:
        return "decreased_only"
    if increase_count > 0 and decrease_count > 0:
        return "mixed_direction"
    return "unclear"


def parse_json_field(value: Optional[str]) -> Any:
    return json.loads(value or "[]")


def parse_biosample_sampledata(sampledata: str) -> Dict[str, str]:
    if not sampledata:
        return {}
    try:
        root = ET.fromstring(sampledata)
    except ET.ParseError:
        return {}

    parsed: Dict[str, str] = {}
    for attribute in root.findall(".//Attribute"):
        key = attribute.attrib.get("harmonized_name") or attribute.attrib.get("attribute_name") or ""
        value = normalize_microorganism_name(attribute.text or "")
        if key and value and key not in parsed:
            parsed[key] = value
    return parsed


def parse_ncbi_subsource(subtype: str, subname: str) -> Dict[str, str]:
    keys = [part.strip().lower() for part in (subtype or "").split("|")]
    values = [normalize_microorganism_name(part) for part in (subname or "").split("|")]
    parsed: Dict[str, str] = {}
    for key, value in zip(keys, values):
        if key and value and key not in parsed:
            parsed[key] = value
    return parsed


class NcbiTaxonomyClient:
    def __init__(self, api_key: Optional[str] = None, email: Optional[str] = None, min_interval: Optional[float] = None):
        self.session = requests.Session()
        self.session.trust_env = False
        self.api_key = api_key or os.environ.get("NCBI_API_KEY")
        self.email = email or os.environ.get("NCBI_EMAIL", "mlgutdb@example.com")
        self.base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
        if min_interval is None:
            min_interval = 0.12 if self.api_key else 0.34
        self.min_interval = min_interval
        self.last_request_at = 0.0
        self.search_cache: Dict[tuple[str, str], Optional[int]] = {}
        self.search_result_cache: Dict[tuple[str, str, int], Dict[str, Any]] = {}
        self.taxonomy_cache: Dict[int, Optional[Dict[str, Any]]] = {}
        self.count_cache: Dict[tuple[str, str], int] = {}
        self.summary_cache: Dict[tuple[str, str], Dict[str, Any]] = {}

    def _throttle(self) -> None:
        elapsed = time.time() - self.last_request_at
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)

    def _request(self, endpoint: str, params: Dict[str, Any]) -> requests.Response:
        payload = dict(params)
        payload["tool"] = "MLGutDB"
        payload["email"] = self.email
        if self.api_key:
            payload["api_key"] = self.api_key
        last_error: Optional[Exception] = None
        for attempt in range(2):
            try:
                self._throttle()
                response = self.session.get(f"{self.base_url}/{endpoint}", params=payload, timeout=15)
                self.last_request_at = time.time()
                response.raise_for_status()
                return response
            except RequestException as exc:
                last_error = exc
                self.last_request_at = time.time()
                time.sleep(0.8 * (attempt + 1))
        raise last_error  # type: ignore[misc]

    def _esearch_count(self, db: str, term: str) -> int:
        cache_key = (db, term)
        if cache_key in self.count_cache:
            return self.count_cache[cache_key]
        response = self._request(
            "esearch.fcgi",
            {"db": db, "term": term, "retmode": "json", "retmax": 0},
        )
        count = int(response.json()["esearchresult"]["count"])
        self.count_cache[cache_key] = count
        return count

    def _esearch_records(self, db: str, term: str, retmax: int = 5) -> Dict[str, Any]:
        cache_key = (db, term, retmax)
        if cache_key in self.search_result_cache:
            return deepcopy(self.search_result_cache[cache_key])
        response = self._request(
            "esearch.fcgi",
            {"db": db, "term": term, "retmode": "json", "retmax": retmax},
        )
        result = response.json().get("esearchresult", {})
        records = {
            "count": int(result.get("count") or 0),
            "ids": [str(item) for item in result.get("idlist", [])],
        }
        self.search_result_cache[cache_key] = records
        return deepcopy(records)

    def _esummary_records(self, db: str, ids: List[str]) -> List[Dict[str, Any]]:
        if not ids:
            return []
        cache_key = (db, ",".join(ids))
        if cache_key in self.summary_cache:
            cached = self.summary_cache[cache_key]
            return [deepcopy(cached[uid]) for uid in cached.get("uids", []) if uid in cached]

        response = self._request(
            "esummary.fcgi",
            {"db": db, "id": ",".join(ids), "retmode": "json"},
        )
        result = response.json().get("result", {})
        uids = [str(uid) for uid in result.get("uids", [])]
        cache_payload = {"uids": uids}
        for uid in uids:
            cache_payload[uid] = result.get(uid, {})
        self.summary_cache[cache_key] = cache_payload
        return [deepcopy(result.get(uid, {})) for uid in uids]

    def lookup_taxon(self, name: str, preferred_taxid: Optional[int] = None) -> Optional[Dict[str, Any]]:
        candidates = generate_lookup_candidates(name)
        if preferred_taxid:
            record = self.fetch_taxonomy_record(preferred_taxid)
            if record:
                for candidate in candidates:
                    match_type = classify_record_name_match(record, candidate)
                    if not match_type:
                        continue
                    preferred_record = deepcopy(record)
                    preferred_record["match_status"] = (
                        "preferred_taxid_exact" if match_type == "scientific_name_exact" else "preferred_taxid_synonym"
                    )
                    preferred_record["matched_query"] = candidate
                    return preferred_record

        for candidate in candidates:
            search_modes = [("SCIN", "exact_scientific_name"), ("All Names", "exact_or_synonym_name")]
            for field, status in search_modes:
                taxid = self._search_taxid(candidate, field)
                if not taxid:
                    continue
                record = self.fetch_taxonomy_record(taxid)
                if not record:
                    continue
                match_type = classify_record_name_match(record, candidate)
                if not match_type:
                    continue
                matched_record = deepcopy(record)
                matched_record["match_status"] = status if match_type == "scientific_name_exact" else "exact_synonym_name"
                matched_record["matched_query"] = candidate
                return matched_record
        return None

    def _search_taxid(self, name: str, field: str) -> Optional[int]:
        cache_key = (field, name)
        if cache_key in self.search_cache:
            return self.search_cache[cache_key]
        response = self._request(
            "esearch.fcgi",
            {"db": "taxonomy", "term": f"{name}[{field}]", "retmode": "json", "retmax": 1},
        )
        id_list = response.json().get("esearchresult", {}).get("idlist", [])
        if not id_list:
            self.search_cache[cache_key] = None
            return None
        taxid = int(id_list[0])
        self.search_cache[cache_key] = taxid
        return taxid

    def fetch_taxonomy_record(self, taxid: int) -> Optional[Dict[str, Any]]:
        if taxid in self.taxonomy_cache:
            cached = self.taxonomy_cache[taxid]
            return deepcopy(cached) if cached else None
        response = self._request(
            "efetch.fcgi",
            {"db": "taxonomy", "id": taxid, "retmode": "xml"},
        )
        root = ET.fromstring(response.text)
        taxon = root.find("Taxon")
        if taxon is None:
            self.taxonomy_cache[taxid] = None
            return None

        lineage_ex = []
        lineage_node = taxon.find("LineageEx")
        if lineage_node is not None:
            for item in lineage_node.findall("Taxon"):
                lineage_ex.append(
                    {
                        "taxid": int(item.findtext("TaxId", default="0") or "0"),
                        "name": item.findtext("ScientificName", default="") or "",
                        "rank": item.findtext("Rank", default="") or "",
                    }
                )

        synonyms = []
        other_names = taxon.find("OtherNames")
        if other_names is not None:
            for node_name in ["Synonym", "EquivalentName", "GenbankSynonym", "Includes", "Name"]:
                for item in other_names.findall(node_name):
                    value = (item.text or "").strip()
                    if value:
                        synonyms.append(value)

        record = {
            "taxid": int(taxon.findtext("TaxId", default="0") or "0"),
            "scientific_name": taxon.findtext("ScientificName", default="") or "",
            "rank": taxon.findtext("Rank", default="") or "",
            "lineage": taxon.findtext("Lineage", default="") or "",
            "lineage_ex": lineage_ex,
            "synonyms": sorted(set(synonyms)),
        }
        self.taxonomy_cache[taxid] = record
        return deepcopy(record)

    def fetch_sequence_summary(self, taxid: int) -> Dict[str, int]:
        assembly_count = self._esearch_count("assembly", f"txid{taxid}[Organism:exp]")
        nuccore_16s_count = self._esearch_count(
            "nuccore",
            f"txid{taxid}[Organism:exp] AND 16S[All Fields]",
        )
        return {
            "assembly_count": assembly_count,
            "nuccore_16s_count": nuccore_16s_count,
        }

    def fetch_external_database_profile(self, taxid: int) -> Dict[str, Any]:
        assembly_search = self._esearch_records("assembly", f"txid{taxid}[Organism:exp]", retmax=5)
        nuccore_search = self._esearch_records("nuccore", f"txid{taxid}[Organism:exp]", retmax=0)
        nuccore_16s_search = self._esearch_records(
            "nuccore",
            f"txid{taxid}[Organism:exp] AND 16S[All Fields]",
            retmax=5,
        )
        biosample_search = self._esearch_records("biosample", f"txid{taxid}[Organism:exp]", retmax=5)
        bioproject_search = self._esearch_records("bioproject", f"txid{taxid}[Organism:exp]", retmax=5)

        representative_assemblies = []
        for row in self._esummary_records("assembly", assembly_search["ids"]):
            representative_assemblies.append(
                {
                    "assembly_accession": row.get("assemblyaccession", ""),
                    "assembly_name": row.get("assemblyname", ""),
                    "assembly_status": row.get("assemblystatus", ""),
                    "submitter": row.get("submitterorganization", ""),
                    "submission_date": row.get("submissiondate", ""),
                    "biosample_accession": row.get("biosampleaccn", ""),
                    "bioproject_accessions": [
                        item.get("bioprojectaccn", "")
                        for item in row.get("gb_bioprojects", []) + row.get("rs_bioprojects", [])
                        if item.get("bioprojectaccn")
                    ],
                }
            )

        representative_16s_sequences = []
        for row in self._esummary_records("nuccore", nuccore_16s_search["ids"]):
            subsource = parse_ncbi_subsource(row.get("subtype", ""), row.get("subname", ""))
            representative_16s_sequences.append(
                {
                    "accession_version": row.get("accessionversion", ""),
                    "title": row.get("title", ""),
                    "sequence_length": int(row.get("slen") or 0),
                    "strain": row.get("strain", ""),
                    "host": subsource.get("host", ""),
                    "country": subsource.get("country", ""),
                    "isolation_source": subsource.get("isolation_source", ""),
                    "biosample_accession": row.get("biosample", ""),
                    "bioproject_id": row.get("projectid", ""),
                    "updated_date": row.get("updatedate", ""),
                }
            )

        representative_biosamples = []
        for row in self._esummary_records("biosample", biosample_search["ids"]):
            attributes = parse_biosample_sampledata(row.get("sampledata", ""))
            representative_biosamples.append(
                {
                    "accession": row.get("accession", ""),
                    "title": row.get("title", ""),
                    "organism": row.get("organism", ""),
                    "owner": row.get("organization", ""),
                    "host": attributes.get("host", ""),
                    "isolation_source": attributes.get("isolation_source", ""),
                    "geo_loc_name": attributes.get("geo_loc_name", ""),
                    "collection_date": attributes.get("collection_date", ""),
                    "strain": attributes.get("strain", ""),
                    "sample_type": attributes.get("sample_type", ""),
                }
            )

        representative_bioprojects = []
        for row in self._esummary_records("bioproject", bioproject_search["ids"]):
            representative_bioprojects.append(
                {
                    "project_accession": row.get("project_acc", ""),
                    "title": row.get("project_title", ""),
                    "project_data_type": row.get("project_data_type", ""),
                    "target_material": row.get("project_target_material", ""),
                    "target_capture": row.get("project_target_capture", ""),
                    "relevance_medical": row.get("relevance_medical", ""),
                    "registration_date": row.get("registration_date", ""),
                    "submitter_organization": row.get("submitter_organization", ""),
                }
            )

        return {
            "assembly_count": assembly_search["count"],
            "representative_assemblies": representative_assemblies,
            "nuccore_total_count": nuccore_search["count"],
            "nuccore_16s_count": nuccore_16s_search["count"],
            "representative_16s_sequences": representative_16s_sequences,
            "biosample_count": biosample_search["count"],
            "representative_biosamples": representative_biosamples,
            "bioproject_count": bioproject_search["count"],
            "representative_bioprojects": representative_bioprojects,
            "source_databases": ["NCBI Taxonomy", "NCBI Assembly", "NCBI Nucleotide", "NCBI BioSample", "NCBI BioProject"],
        }


def load_china_regulatory_catalog() -> List[Dict[str, str]]:
    catalog_path = REFERENCE_DIR / "china_food_regulatory_catalog.csv"
    with catalog_path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def download_qps_workbook(target_path: Path = DEFAULT_QPS_CACHE, force: bool = False) -> Path:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    if target_path.exists() and not force:
        return target_path
    session = requests.Session()
    session.trust_env = False
    response = session.get(EFSA_QPS_URL, timeout=120)
    response.raise_for_status()
    target_path.write_bytes(response.content)
    return target_path


def load_efsa_qps_catalog(workbook_path: Optional[Path] = None) -> List[Dict[str, str]]:
    workbook_path = download_qps_workbook(workbook_path or DEFAULT_QPS_CACHE)
    raw_df = pd.read_excel(workbook_path, header=None)
    header_idx = None
    for idx, row in raw_df.iterrows():
        if "Microbiological Group" in row.astype(str).tolist():
            header_idx = idx
            break
    if header_idx is None:
        raise ValueError("无法识别 EFSA QPS 工作簿的表头")

    df = pd.read_excel(workbook_path, header=header_idx)
    rename_map = {col: str(col).replace("\n", " ").strip() for col in df.columns}
    df = df.rename(columns=rename_map)
    synonym_column = next((col for col in df.columns if str(col).startswith("Synonyms")), "")
    records = []
    for _, row in df.iterrows():
        genus = normalize_microorganism_name(str(row.get("Genus", "") or ""))
        species = normalize_microorganism_name(str(row.get("Species", "") or ""))
        if not genus:
            continue
        if not species or species.lower() == "nan":
            official_name = genus
        elif lower_name(species).startswith(lower_name(genus) + " "):
            official_name = species
        else:
            official_name = f"{genus} {species}"
        if official_name.lower() == "genus species":
            continue
        qualification_parts = [
            normalize_microorganism_name(str(row.get("Qualification 1", "") or "")),
            normalize_microorganism_name(str(row.get("Qualification 2", "") or "")),
            normalize_microorganism_name(str(row.get("Qualification 3", "") or "")),
        ]
        qualification = " | ".join(part for part in qualification_parts if part and part.lower() != "nan")
        application_scope = "production_purpose_only" if "production purposes only" in qualification.lower() else "qps_safety_reference"
        records.append(
            {
                "source_key": "EFSA_QPS_2025",
                "application_scope": application_scope,
                "official_name": official_name,
                "qualification": qualification,
                "notes": normalize_microorganism_name(str(row.get(synonym_column, "") or "").replace("nan", "")),
            }
        )
    return records


def fetch_name_statistics(conn: sqlite3.Connection) -> Dict[str, Dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT
            microorganism AS original_name,
            COUNT(*) AS source_record_count,
            COUNT(DISTINCT pubmed_id) AS source_pubmed_count,
            SUM(CASE WHEN LOWER(COALESCE(relative_abundance_change, '')) = 'increased' THEN 1 ELSE 0 END) AS increase_count,
            SUM(CASE WHEN LOWER(COALESCE(relative_abundance_change, '')) = 'decreased' THEN 1 ELSE 0 END) AS decrease_count,
            SUM(CASE WHEN LOWER(COALESCE(significance_level, '')) = 'significant' THEN 1 ELSE 0 END) AS significant_count,
            SUM(CASE WHEN LOWER(COALESCE(experimental_evidence, '')) = 'yes' THEN 1 ELSE 0 END) AS evidence_yes_count,
            GROUP_CONCAT(DISTINCT pubmed_id) AS example_pubmed_ids,
            GROUP_CONCAT(DISTINCT LOWER(COALESCE(main_pathway, ''))) AS pathway_blob,
            GROUP_CONCAT(DISTINCT LOWER(COALESCE(main_metabolite, ''))) AS metabolite_blob
        FROM microorganism_alzheimer
        GROUP BY microorganism
        """
    ).fetchall()
    stats_by_name = {row["original_name"]: dict(row) for row in rows}
    hint_rows = conn.execute(
        """
        SELECT
            microorganism AS original_name,
            microorganism_id,
            COUNT(*) AS support_count
        FROM microorganism_alzheimer
        WHERE microorganism_id IS NOT NULL
          AND TRIM(microorganism_id) != ''
          AND microorganism_id NOT LIKE 'unknown:%'
        GROUP BY microorganism, microorganism_id
        ORDER BY microorganism ASC, support_count DESC, microorganism_id ASC
        """
    ).fetchall()
    for row in hint_rows:
        stats = stats_by_name.get(row["original_name"])
        if not stats or stats.get("preferred_taxid"):
            continue
        parsed = parse_microorganism_id_hint(row["microorganism_id"])
        if not parsed:
            continue
        stats["preferred_microorganism_id"] = parsed["raw_value"]
        stats["preferred_taxid"] = parsed["taxid"]
        stats["preferred_declared_rank"] = parsed["declared_rank"]
        stats["preferred_id_support_count"] = int(row["support_count"] or 0)
    return stats_by_name


def classify_curation(
    original_name: str,
    stats: Dict[str, Any],
    taxonomy: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    normalized_name = normalize_microorganism_name(original_name)
    lowered = lower_name(normalized_name)
    issue_flags: List[str] = []

    pathway_blob = f"{stats.get('pathway_blob', '')} || {stats.get('metabolite_blob', '')}"
    if looks_non_taxonomic(normalized_name):
        issue_flags.append("non_taxonomic_or_generic_name")
    if NON_GUT_TEXT_RE.search(pathway_blob) or lowered in NON_GUT_TAXA:
        issue_flags.append("possible_non_gut_origin")

    if taxonomy is None:
        if "non_taxonomic_or_generic_name" in issue_flags:
            curation_category = "community_or_non_taxonomic"
            curation_status = "excluded_from_rigorous_core"
            gut_relevance = "not_a_standard_taxon"
        else:
            curation_category = "unmapped_taxon"
            curation_status = "needs_manual_review"
            gut_relevance = "uncertain"
        return {
            "curation_category": curation_category,
            "curation_status": curation_status,
            "gut_relevance": gut_relevance,
            "issue_flags": sorted(set(issue_flags)) or ["requires_manual_taxonomy_review"],
            "review_note": "未能在 NCBI Taxonomy 中稳定映射，建议人工核对原文中的分类命名。",
        }

    rank = (taxonomy.get("rank") or "").lower()
    if rank in {"species", "subspecies"}:
        curation_category = "species_or_below"
    elif rank == "genus":
        curation_category = "genus"
        issue_flags.append("genus_level_resolution")
    else:
        curation_category = "higher_taxon"
        issue_flags.append("higher_than_genus_resolution")

    if "possible_non_gut_origin" in issue_flags:
        gut_relevance = "possible_non_gut_origin"
    elif curation_category == "community_or_non_taxonomic":
        gut_relevance = "not_a_standard_taxon"
    elif curation_category == "higher_taxon":
        gut_relevance = "gut_related_but_low_resolution"
    else:
        gut_relevance = "gut_related"

    if curation_category == "species_or_below" and "possible_non_gut_origin" not in issue_flags:
        curation_status = "high_confidence"
        review_note = "物种级别或以下，已映射到 NCBI Taxonomy，可用于严格交叉检索。"
    elif curation_category == "genus" and "possible_non_gut_origin" not in issue_flags:
        curation_status = "moderate_confidence"
        review_note = "属级别结果适合综述展示，但不建议直接外推到具体食品可用菌株。"
    else:
        curation_status = "needs_manual_review"
        review_note = "该条目存在分辨率不足或肠道来源不明确的问题，建议人工复核。"

    return {
        "curation_category": curation_category,
        "curation_status": curation_status,
        "gut_relevance": gut_relevance,
        "issue_flags": sorted(set(issue_flags)),
        "review_note": review_note,
    }


def insert_reference_catalog(
    conn: sqlite3.Connection,
    ncbi_client: NcbiTaxonomyClient,
    catalog_entries: Iterable[Dict[str, str]],
    now_iso: str,
) -> None:
    for entry in catalog_entries:
        meta = SOURCE_METADATA[entry["source_key"]]
        official_name = normalize_microorganism_name(entry["official_name"])
        taxonomy = None
        notes = normalize_microorganism_name(entry.get("notes", ""))
        if not looks_non_taxonomic(official_name):
            try:
                taxonomy = ncbi_client.lookup_taxon(official_name)
            except Exception as exc:
                notes = normalize_microorganism_name(f"{notes} NCBI 映射失败：{exc}".strip())
        canonical_name = taxonomy["scientific_name"] if taxonomy else official_name
        conn.execute(
            """
            INSERT INTO curated_reference_catalog (
                source_key, source_name, source_version, source_url, source_publication_date,
                regulatory_category, application_scope, official_name, normalized_name,
                canonical_name, canonical_name_lower, taxid, rank, qualification, notes, last_synced_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry["source_key"],
                meta["source_name"],
                meta["source_version"],
                meta["source_url"],
                meta["source_publication_date"],
                meta["regulatory_category"],
                entry["application_scope"],
                official_name,
                lower_name(official_name),
                canonical_name,
                lower_name(canonical_name),
                int(taxonomy["taxid"]) if taxonomy else None,
                taxonomy["rank"] if taxonomy else "",
                normalize_microorganism_name(entry.get("qualification", "")),
                notes,
                now_iso,
            ),
        )


def build_food_intersections(conn: sqlite3.Connection, now_iso: str) -> None:
    rows = conn.execute(
        """
        SELECT
            idx.original_name,
            idx.canonical_name,
            idx.taxid,
            ref.source_key,
            ref.source_name,
            ref.source_version,
            ref.source_url,
            ref.regulatory_category,
            ref.application_scope,
            ref.official_name,
            ref.taxid AS official_taxid,
            ref.qualification
        FROM curated_microorganism_index AS idx
        JOIN curated_reference_catalog AS ref
          ON idx.taxid IS NOT NULL
         AND ref.taxid IS NOT NULL
         AND idx.taxid = ref.taxid
        WHERE idx.curation_status IN ('high_confidence', 'moderate_confidence')
        """
    ).fetchall()

    selected_rows: Dict[tuple[Any, ...], sqlite3.Row] = {}
    for row in rows:
        original_signature = extract_strain_signature(row["original_name"])
        official_signature = extract_strain_signature(row["official_name"])
        if official_signature:
            if original_signature != official_signature:
                continue
            match_level = "taxid_and_strain_signature"
        elif original_signature:
            # Species-level or genus-level permissions cannot be promoted to a specific strain.
            continue
        else:
            match_level = "exact_taxid"

        dedupe_key = (
            row["original_name"],
            row["source_key"],
            row["application_scope"],
            row["taxid"],
            match_level,
            "|".join(official_signature),
        )
        existing = selected_rows.get(dedupe_key)
        if existing is None or food_intersection_priority(row) > food_intersection_priority(existing):
            selected_rows[dedupe_key] = row

    for row in selected_rows.values():
        official_signature = extract_strain_signature(row["official_name"])
        match_level = "taxid_and_strain_signature" if official_signature else "exact_taxid"
        conn.execute(
            """
            INSERT INTO curated_food_intersection (
                original_name, canonical_name, taxid, source_key, source_name, source_version,
                source_url, regulatory_category, application_scope, official_name,
                official_taxid, match_level, qualification, last_synced_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                row["original_name"],
                row["canonical_name"],
                row["taxid"],
                row["source_key"],
                row["source_name"],
                row["source_version"],
                row["source_url"],
                row["regulatory_category"],
                row["application_scope"],
                row["official_name"],
                row["official_taxid"],
                match_level,
                row["qualification"],
                now_iso,
            ),
        )


def build_microorganism_profiles(conn: sqlite3.Connection, now_iso: str) -> None:
    rows = conn.execute(
        """
        SELECT
            id,
            microorganism AS original_name,
            pubmed_id,
            journal,
            COALESCE(NULLIF(sample_country, ''), NULLIF(country, ''), NULLIF(paper_country, '')) AS reported_country,
            relevance_score,
            main_pathway,
            main_metabolite,
            experimental_evidence
        FROM microorganism_alzheimer
        ORDER BY microorganism ASC, relevance_score DESC, id ASC
        """
    ).fetchall()

    raw_profiles: Dict[str, Dict[str, Any]] = {}
    for row in rows:
        original_name = row["original_name"]
        profile = raw_profiles.setdefault(
            original_name,
            {
                "record_ids": [],
                "pubmed_ids": [],
                "pubmed_seen": set(),
                "country_counter": Counter(),
                "journal_counter": Counter(),
                "pathway_counter": Counter(),
                "metabolite_counter": Counter(),
                "score_sum": 0.0,
                "score_count": 0,
                "max_relevance_score": None,
            },
        )
        profile["record_ids"].append(int(row["id"]))
        pubmed_id = normalize_microorganism_name(row["pubmed_id"] or "")
        if pubmed_id and pubmed_id not in profile["pubmed_seen"]:
            profile["pubmed_ids"].append(pubmed_id)
            profile["pubmed_seen"].add(pubmed_id)

        reported_country = normalize_microorganism_name(row["reported_country"] or "")
        if reported_country:
            profile["country_counter"][reported_country] += 1

        journal = normalize_microorganism_name(row["journal"] or "")
        if journal:
            profile["journal_counter"][journal] += 1

        pathway = normalize_microorganism_name(row["main_pathway"] or "")
        if pathway:
            profile["pathway_counter"][pathway] += 1

        metabolite = normalize_microorganism_name(row["main_metabolite"] or "")
        if metabolite:
            profile["metabolite_counter"][metabolite] += 1

        if row["relevance_score"] is not None:
            score = float(row["relevance_score"])
            profile["score_sum"] += score
            profile["score_count"] += 1
            if profile["max_relevance_score"] is None or score > profile["max_relevance_score"]:
                profile["max_relevance_score"] = score

    food_hits: Dict[str, Counter[str]] = defaultdict(Counter)
    food_sources: Dict[str, List[str]] = defaultdict(list)
    for row in conn.execute(
        """
        SELECT original_name, application_scope, source_name
        FROM curated_food_intersection
        ORDER BY original_name, source_name
        """
    ).fetchall():
        food_hits[row["original_name"]][row["application_scope"]] += 1
        source_name = row["source_name"]
        if source_name not in food_sources[row["original_name"]]:
            food_sources[row["original_name"]].append(source_name)

    index_rows = {
        row["original_name"]: dict(row)
        for row in conn.execute(
            """
            SELECT
                original_name, canonical_name, taxid, rank,
                source_record_count, significant_count, evidence_yes_count,
                increase_count, decrease_count, assembly_count, nuccore_16s_count
            FROM curated_microorganism_index
            """
        ).fetchall()
    }

    for original_name, index_row in index_rows.items():
        raw_profile = raw_profiles.get(original_name, {})
        source_record_count = int(index_row.get("source_record_count") or 0)
        significant_count = int(index_row.get("significant_count") or 0)
        evidence_yes_count = int(index_row.get("evidence_yes_count") or 0)
        food_counter = food_hits.get(original_name, Counter())
        pathway_distribution = serialize_distribution(raw_profile.get("pathway_counter", Counter()), limit=8)
        metabolite_distribution = serialize_distribution(raw_profile.get("metabolite_counter", Counter()), limit=8)
        country_distribution = serialize_distribution(raw_profile.get("country_counter", Counter()), limit=10)
        journal_distribution = serialize_distribution(raw_profile.get("journal_counter", Counter()), limit=10)
        score_count = int(raw_profile.get("score_count") or 0)
        mean_relevance_score = (
            raw_profile["score_sum"] / score_count
            if score_count
            else None
        )
        strain_signature = "|".join(extract_strain_signature(original_name))

        conn.execute(
            """
            INSERT INTO curated_microorganism_profile (
                original_name, canonical_name, taxid, rank, strain_signature,
                consensus_direction, mean_relevance_score, max_relevance_score,
                significant_ratio, evidence_ratio, country_count, journal_count,
                primary_pathway, primary_metabolite, country_distribution_json,
                journal_distribution_json, pathway_distribution_json, metabolite_distribution_json,
                food_sources_json, pubmed_ids_json, record_ids_json,
                direct_food_use_hits, infant_food_use_hits, qps_reference_hits,
                production_only_hits, assembly_count, nuccore_16s_count, last_synced_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                original_name,
                index_row.get("canonical_name"),
                index_row.get("taxid"),
                index_row.get("rank", ""),
                strain_signature,
                determine_consensus_direction(
                    int(index_row.get("increase_count") or 0),
                    int(index_row.get("decrease_count") or 0),
                ),
                mean_relevance_score,
                raw_profile.get("max_relevance_score"),
                (significant_count / source_record_count) if source_record_count else None,
                (evidence_yes_count / source_record_count) if source_record_count else None,
                len(country_distribution),
                len(journal_distribution),
                pathway_distribution[0]["label"] if pathway_distribution else "",
                metabolite_distribution[0]["label"] if metabolite_distribution else "",
                json.dumps(country_distribution, ensure_ascii=False),
                json.dumps(journal_distribution, ensure_ascii=False),
                json.dumps(pathway_distribution, ensure_ascii=False),
                json.dumps(metabolite_distribution, ensure_ascii=False),
                json.dumps(food_sources.get(original_name, []), ensure_ascii=False),
                json.dumps(raw_profile.get("pubmed_ids", []), ensure_ascii=False),
                json.dumps(raw_profile.get("record_ids", []), ensure_ascii=False),
                int(food_counter.get("direct_food_use", 0)),
                int(food_counter.get("infant_food_use", 0)),
                int(food_counter.get("qps_safety_reference", 0)),
                int(food_counter.get("production_purpose_only", 0)),
                index_row.get("assembly_count"),
                index_row.get("nuccore_16s_count"),
                now_iso,
            ),
        )


def refresh_microorganism_profiles(conn: sqlite3.Connection) -> None:
    now_iso = datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
    conn.execute("DELETE FROM curated_microorganism_profile")
    build_microorganism_profiles(conn, now_iso)
    conn.commit()


def update_build_metadata(conn: sqlite3.Connection, metadata: Dict[str, str], now_iso: str) -> None:
    for key, value in metadata.items():
        conn.execute(
            """
            INSERT INTO curated_build_metadata (key, value, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
            """,
            (key, value, now_iso),
        )


def taxonomy_from_cached_index_row(row: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not row:
        return None
    if row.get("taxid") is None and not row.get("canonical_name"):
        return None
    return {
        "scientific_name": row.get("canonical_name"),
        "taxid": row.get("taxid"),
        "rank": row.get("rank") or "",
        "lineage": row.get("lineage") or "",
        "lineage_ex": json.loads(row.get("lineage_json") or "[]"),
        "synonyms": json.loads(row.get("synonyms_json") or "[]"),
        "match_status": row.get("match_status") or "not_mapped",
        "matched_query": row.get("matched_query") or "",
    }


def should_refresh_taxonomy_lookup(
    cached_row: Optional[Dict[str, Any]],
    stats: Dict[str, Any],
) -> bool:
    if not cached_row:
        return True
    preferred_taxid = stats.get("preferred_taxid")
    cached_taxid = cached_row.get("taxid")
    if preferred_taxid and cached_taxid and int(preferred_taxid) != int(cached_taxid):
        return True
    if preferred_taxid and not cached_taxid:
        return True
    return False


def restore_cached_external_profiles(
    conn: sqlite3.Connection,
    cached_rows: Dict[str, Dict[str, Any]],
) -> int:
    if not cached_rows:
        return 0

    rows = conn.execute(
        """
        SELECT original_name, canonical_name, taxid, rank
        FROM curated_microorganism_index
        WHERE taxid IS NOT NULL
          AND LOWER(rank) IN ('species', 'subspecies', 'genus')
        """
    ).fetchall()
    restored = 0
    for row in rows:
        cached_row = cached_rows.get(row["original_name"])
        if not cached_row:
            continue
        if int(cached_row.get("taxid") or 0) != int(row["taxid"] or 0):
            continue
        if lower_name(cached_row.get("canonical_name")) != lower_name(row["canonical_name"]):
            continue
        conn.execute(
            """
            INSERT INTO curated_external_database_profile (
                original_name, canonical_name, taxid, rank, ncbi_taxonomy_url,
                assembly_count, representative_assemblies_json, nuccore_total_count,
                nuccore_16s_count, representative_16s_sequences_json, biosample_count,
                representative_biosamples_json, bioproject_count, representative_bioprojects_json,
                source_databases_json, last_synced_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                cached_row.get("original_name"),
                cached_row.get("canonical_name"),
                cached_row.get("taxid"),
                cached_row.get("rank"),
                cached_row.get("ncbi_taxonomy_url"),
                cached_row.get("assembly_count"),
                cached_row.get("representative_assemblies_json") or "[]",
                cached_row.get("nuccore_total_count"),
                cached_row.get("nuccore_16s_count"),
                cached_row.get("representative_16s_sequences_json") or "[]",
                cached_row.get("biosample_count"),
                cached_row.get("representative_biosamples_json") or "[]",
                cached_row.get("bioproject_count"),
                cached_row.get("representative_bioprojects_json") or "[]",
                cached_row.get("source_databases_json") or "[]",
                cached_row.get("last_synced_at") or "",
            ),
        )
        restored += 1

    conn.commit()
    return restored


def build_analysis_preview(conn: sqlite3.Connection) -> Dict[str, Any]:
    try:
        from analysis_engine import run_clustering_analysis, train_signature_classifier
    except ImportError:
        from .analysis_engine import run_clustering_analysis, train_signature_classifier

    preview: Dict[str, Any] = {
        "generated_at": datetime.utcnow().replace(microsecond=0).isoformat() + "Z",
        "classification": {"status": "pending"},
        "clustering": {"status": "pending"},
    }

    try:
        classification = train_signature_classifier(
            conn,
            model_name="random_forest",
            feature_selection="top10",
            test_size=0.2,
            scope="full",
        )
        metrics = classification.get("metrics", {})
        preview["classification"] = {
            "status": "ready",
            "model": classification.get("model", {}),
            "metrics": {
                "accuracy": metrics.get("accuracy"),
                "auc": metrics.get("auc"),
                "precision": metrics.get("precision"),
                "recall": metrics.get("recall"),
                "f1": metrics.get("f1"),
                "trainingSamples": metrics.get("trainingSamples"),
                "featureCount": metrics.get("featureCount"),
                "trainingTime": metrics.get("trainingTime"),
            },
            "warning": classification.get("warning", ""),
        }
    except Exception as exc:
        preview["classification"] = {
            "status": "error",
            "error": str(exc),
        }

    try:
        clustering = run_clustering_analysis(
            conn,
            method="kmeans",
            n_clusters=3,
            feature_type="relevance",
            scope="full",
        )
        results = clustering.get("results", {})
        preview["clustering"] = {
            "status": "ready",
            "method": "kmeans",
            "feature_type": "relevance",
            "results": {
                "silhouetteScore": results.get("silhouetteScore"),
                "calinskiScore": results.get("calinskiScore"),
                "daviesScore": results.get("daviesScore"),
                "clusterCount": results.get("clusterCount"),
                "featureCount": results.get("featureCount"),
            },
        }
    except Exception as exc:
        preview["clustering"] = {
            "status": "error",
            "error": str(exc),
        }

    return preview


def _rebuild_integrated_database_with_connection(
    conn: sqlite3.Connection,
    *,
    force_download_qps: bool = False,
    source_snapshot: Optional[Dict[str, Any]] = None,
    rebuild_reason: str = "manual",
    prefetch_external_profiles: bool = True,
) -> Dict[str, Any]:
    ensure_integrated_schema(conn)
    now_iso = datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
    source_snapshot = source_snapshot or compute_source_snapshot(conn)
    existing_index_cache = {
        row["original_name"]: dict(row)
        for row in conn.execute("SELECT * FROM curated_microorganism_index").fetchall()
    }
    existing_external_cache = {
        row["original_name"]: dict(row)
        for row in conn.execute("SELECT * FROM curated_external_database_profile").fetchall()
    }

    conn.execute("DELETE FROM curated_microorganism_index")
    conn.execute("DELETE FROM curated_reference_catalog")
    conn.execute("DELETE FROM curated_food_intersection")
    conn.execute("DELETE FROM curated_external_database_profile")
    conn.execute("DELETE FROM curated_microorganism_profile")
    conn.commit()

    stats_by_name = fetch_name_statistics(conn)
    ncbi_client = NcbiTaxonomyClient()
    processed_count = 0

    total_names = len(stats_by_name)
    for index, original_name in enumerate(sorted(stats_by_name), start=1):
        stats = stats_by_name[original_name]
        normalized_name = normalize_microorganism_name(original_name)
        taxonomy = None
        lookup_error = None
        cached_index_row = existing_index_cache.get(original_name)
        cached_taxonomy = taxonomy_from_cached_index_row(cached_index_row)
        if not looks_non_taxonomic(normalized_name) and should_refresh_taxonomy_lookup(cached_index_row, stats):
            try:
                taxonomy = ncbi_client.lookup_taxon(
                    normalized_name,
                    preferred_taxid=stats.get("preferred_taxid"),
                )
            except Exception as exc:
                lookup_error = str(exc)
                taxonomy = cached_taxonomy
        else:
            taxonomy = cached_taxonomy
        sequence_summary = {
            "assembly_count": cached_index_row.get("assembly_count") if cached_index_row else None,
            "nuccore_16s_count": cached_index_row.get("nuccore_16s_count") if cached_index_row else None,
        }

        curation = classify_curation(original_name, stats, taxonomy)
        if lookup_error:
            curation["issue_flags"] = sorted(set(curation["issue_flags"] + ["ncbi_lookup_failed"]))
            curation["review_note"] = f"{curation['review_note']} NCBI 查询失败：{lookup_error}"
        canonical_name = taxonomy["scientific_name"] if taxonomy else None
        conn.execute(
            """
            INSERT INTO curated_microorganism_index (
                original_name, normalized_name, canonical_name, canonical_name_lower,
                taxid, rank, lineage, lineage_json, synonyms_json, match_status,
                matched_query, curation_category, curation_status, gut_relevance,
                issue_flags_json, source_record_count, source_pubmed_count, increase_count,
                decrease_count, significant_count, evidence_yes_count, assembly_count,
                nuccore_16s_count, example_pubmed_ids, review_note, last_synced_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                original_name,
                normalized_name,
                canonical_name,
                lower_name(canonical_name),
                int(taxonomy["taxid"]) if taxonomy else None,
                taxonomy["rank"] if taxonomy else "",
                taxonomy["lineage"] if taxonomy else "",
                json.dumps(taxonomy["lineage_ex"], ensure_ascii=False) if taxonomy else "[]",
                json.dumps(taxonomy["synonyms"], ensure_ascii=False) if taxonomy else "[]",
                taxonomy.get("match_status") if taxonomy else "not_mapped",
                taxonomy.get("matched_query") if taxonomy else "",
                curation["curation_category"],
                curation["curation_status"],
                curation["gut_relevance"],
                json.dumps(curation["issue_flags"], ensure_ascii=False),
                int(stats["source_record_count"]),
                int(stats["source_pubmed_count"]),
                int(stats["increase_count"] or 0),
                int(stats["decrease_count"] or 0),
                int(stats["significant_count"] or 0),
                int(stats["evidence_yes_count"] or 0),
                sequence_summary["assembly_count"],
                sequence_summary["nuccore_16s_count"],
                stats.get("example_pubmed_ids", ""),
                curation["review_note"],
                now_iso,
            ),
        )
        processed_count += 1
        if index % 25 == 0 or index == total_names:
            conn.commit()
            print(f"[integration] indexed {index}/{total_names} names", flush=True)

    if force_download_qps:
        download_qps_workbook(force=True)

    insert_reference_catalog(conn, ncbi_client, load_efsa_qps_catalog(), now_iso)
    conn.commit()
    insert_reference_catalog(conn, ncbi_client, load_china_regulatory_catalog(), now_iso)
    conn.commit()
    build_food_intersections(conn, now_iso)
    conn.execute("DELETE FROM curated_microorganism_profile")
    build_microorganism_profiles(conn, now_iso)
    restore_cached_external_profiles(conn, existing_external_cache)
    if prefetch_external_profiles:
        prefetch_external_database_profiles(conn, ncbi_client, now_iso)

    issue_counter: Counter[str] = Counter()
    for row in conn.execute("SELECT issue_flags_json FROM curated_microorganism_index").fetchall():
        for issue in json.loads(row["issue_flags_json"]):
            issue_counter[issue] += 1

    analysis_preview = build_analysis_preview(conn)
    update_build_metadata(
        conn,
        {
            "last_built_at": now_iso,
            "distinct_original_names": str(processed_count),
            "efsa_qps_source_url": SOURCE_METADATA["EFSA_QPS_2025"]["source_url"],
            "china_food_source_url": SOURCE_METADATA["NHC_FOOD_2022"]["source_url"],
            "top_issue_counts": json.dumps(issue_counter.most_common(10), ensure_ascii=False),
            "integration_build_version": INTEGRATION_BUILD_VERSION,
            "source_table_name": source_snapshot["table_name"],
            "source_schema_signature": source_snapshot["schema_signature"],
            "source_data_fingerprint": source_snapshot["data_fingerprint"],
            "source_row_count": str(source_snapshot["row_count"]),
            "source_distinct_microorganisms": str(source_snapshot["distinct_microorganisms"]),
            "refresh_state": "ready",
            "refresh_reason": rebuild_reason,
            "last_refresh_error": "",
            "external_profile_prefetch_mode": "full" if prefetch_external_profiles else "on_demand",
            "analysis_preview_json": json.dumps(analysis_preview, ensure_ascii=False),
        },
        now_iso,
    )

    conn.commit()
    database_state = get_database_file_state(conn)
    update_build_metadata(
        conn,
        {
            "database_file_path": database_state.get("path") or "",
            "database_file_mtime_ns": "" if database_state.get("mtime_ns") is None else str(database_state["mtime_ns"]),
            "database_file_size": "" if database_state.get("size") is None else str(database_state["size"]),
        },
        now_iso,
    )
    conn.commit()
    latest_database_state = get_database_file_state(conn)
    cache_key = latest_database_state.get("path") or source_snapshot["table_name"]
    DATABASE_STATE_CACHE[cache_key] = (
        latest_database_state.get("mtime_ns"),
        latest_database_state.get("size"),
    )
    return get_curation_summary(conn)


def rebuild_integrated_database(
    database_path: str,
    *,
    force_download_qps: bool = False,
) -> Dict[str, Any]:
    conn = get_db_connection(database_path)
    try:
        return _rebuild_integrated_database_with_connection(
            conn,
            force_download_qps=force_download_qps,
            rebuild_reason="manual_rebuild",
            prefetch_external_profiles=True,
        )
    finally:
        conn.close()


def ensure_integrated_content_current(
    conn: sqlite3.Connection,
    *,
    force: bool = False,
    force_download_qps: bool = False,
) -> Dict[str, Any]:
    ensure_integrated_schema(conn)
    metadata = get_build_metadata_map(conn)
    database_state = get_database_file_state(conn)
    cache_key = database_state.get("path") or SOURCE_TABLE_NAME
    cached_state = DATABASE_STATE_CACHE.get(cache_key)

    index_rows = conn.execute("SELECT COUNT(*) AS c FROM curated_microorganism_index").fetchone()["c"]
    profile_rows = conn.execute("SELECT COUNT(*) AS c FROM curated_microorganism_profile").fetchone()["c"]
    stale_reasons: List[str] = []

    fast_path_ready = (
        not force
        and cached_state == (database_state.get("mtime_ns"), database_state.get("size"))
        and metadata.get("refresh_state") != "dirty"
        and metadata.get("integration_build_version") == INTEGRATION_BUILD_VERSION
        and int(index_rows or 0) > 0
        and int(profile_rows or 0) > 0
    )
    if fast_path_ready:
        return {
            "rebuilt": False,
            "reason": "up_to_date_fast_path",
            "source_snapshot": None,
        }

    source_snapshot = compute_source_snapshot(conn)

    if force:
        stale_reasons.append("forced_refresh")
    if metadata.get("integration_build_version") != INTEGRATION_BUILD_VERSION:
        stale_reasons.append("integration_version_changed")
    if metadata.get("source_schema_signature") != source_snapshot["schema_signature"]:
        stale_reasons.append("source_schema_changed")
    if metadata.get("source_data_fingerprint") != source_snapshot["data_fingerprint"]:
        stale_reasons.append("source_data_changed")
    if metadata.get("refresh_state") == "dirty":
        stale_reasons.append(metadata.get("refresh_reason") or "marked_dirty")
    if source_snapshot["row_count"] > 0 and (int(index_rows or 0) == 0 or int(profile_rows or 0) == 0):
        stale_reasons.append("derived_tables_missing")
    if source_snapshot["row_count"] == 0 and metadata.get("source_row_count") not in {None, "", "0"}:
        stale_reasons.append("source_table_emptied")

    if not stale_reasons:
        DATABASE_STATE_CACHE[cache_key] = (
            database_state.get("mtime_ns"),
            database_state.get("size"),
        )
        return {
            "rebuilt": False,
            "reason": "up_to_date",
            "source_snapshot": source_snapshot,
        }

    try:
        summary = _rebuild_integrated_database_with_connection(
            conn,
            force_download_qps=force_download_qps,
            source_snapshot=source_snapshot,
            rebuild_reason=";".join(stale_reasons),
            prefetch_external_profiles=False,
        )
    except Exception as exc:
        now_iso = datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
        update_build_metadata(
            conn,
            {
                "refresh_state": "dirty",
                "refresh_reason": ";".join(stale_reasons),
                "last_refresh_error": str(exc),
                "refresh_requested_at": now_iso,
            },
            now_iso,
        )
        conn.commit()
        if int(index_rows or 0) > 0 and int(profile_rows or 0) > 0:
            return {
                "rebuilt": False,
                "reason": "refresh_failed_using_cached_data",
                "source_snapshot": source_snapshot,
                "error": str(exc),
            }
        raise
    return {
        "rebuilt": True,
        "reason": ";".join(stale_reasons),
        "source_snapshot": source_snapshot,
        "summary": summary,
    }


def get_curation_summary(conn: sqlite3.Connection) -> Dict[str, Any]:
    summary_row = conn.execute(
        """
        SELECT
            (SELECT COUNT(*) FROM microorganism_alzheimer) AS total_records,
            (SELECT COUNT(DISTINCT microorganism) FROM microorganism_alzheimer) AS distinct_original_names,
            (SELECT COUNT(*) FROM curated_microorganism_index WHERE taxid IS NOT NULL) AS mapped_names,
            (SELECT COUNT(*) FROM curated_external_database_profile) AS external_profile_rows,
            (SELECT COUNT(*) FROM curated_microorganism_profile) AS profile_rows,
            (SELECT COUNT(*) FROM curated_microorganism_index WHERE curation_status = 'high_confidence') AS high_confidence_names,
            (SELECT COUNT(*) FROM curated_microorganism_index WHERE curation_status = 'moderate_confidence') AS moderate_confidence_names,
            (SELECT COUNT(*) FROM curated_microorganism_index WHERE curation_status = 'needs_manual_review') AS needs_manual_review_names,
            (SELECT COUNT(*) FROM curated_microorganism_index WHERE curation_status = 'excluded_from_rigorous_core') AS excluded_names,
            (SELECT COUNT(*) FROM curated_food_intersection) AS strict_food_intersection_rows,
            (SELECT COUNT(DISTINCT original_name) FROM curated_food_intersection) AS strict_food_intersection_names
        """
    ).fetchone()

    issue_rows = conn.execute(
        "SELECT original_name, issue_flags_json FROM curated_microorganism_index"
    ).fetchall()
    issue_counter: Counter[str] = Counter()
    issue_examples: Dict[str, List[str]] = {}
    for row in issue_rows:
        issues = json.loads(row["issue_flags_json"])
        for issue in issues:
            issue_counter[issue] += 1
            issue_examples.setdefault(issue, [])
            if len(issue_examples[issue]) < 5:
                issue_examples[issue].append(row["original_name"])

    build_metadata = get_build_metadata_map(conn)
    analysis_preview = {}
    if build_metadata.get("analysis_preview_json"):
        try:
            analysis_preview = json.loads(build_metadata["analysis_preview_json"])
        except json.JSONDecodeError:
            analysis_preview = {}

    sources = [dict(row) for row in conn.execute(
        """
        SELECT DISTINCT source_name, source_version, source_url, source_publication_date, regulatory_category
        FROM curated_reference_catalog
        ORDER BY source_name
        """
    ).fetchall()]

    try:
        derived_source_row_count = int(build_metadata.get("source_row_count", summary_row["total_records"] or 0) or 0)
    except (TypeError, ValueError):
        derived_source_row_count = int(summary_row["total_records"] or 0)

    return {
        **dict(summary_row),
        "issue_counts": dict(issue_counter.most_common()),
        "issue_examples": issue_examples,
        "sources": sources,
        "build_metadata": build_metadata,
        "analysis_preview": analysis_preview,
        "derived_refresh": {
            "state": build_metadata.get("refresh_state", "unknown"),
            "reason": build_metadata.get("refresh_reason", ""),
            "requested_at": build_metadata.get("refresh_requested_at", ""),
            "last_error": build_metadata.get("last_refresh_error", ""),
            "integration_build_version": build_metadata.get("integration_build_version", ""),
            "source_table_name": build_metadata.get("source_table_name", SOURCE_TABLE_NAME),
            "source_row_count": derived_source_row_count,
            "external_profile_prefetch_mode": build_metadata.get("external_profile_prefetch_mode", ""),
        },
    }


def list_curated_microorganisms(
    conn: sqlite3.Connection,
    *,
    query: str = "",
    curation_status: str = "",
    gut_relevance: str = "",
    mapped_only: bool = False,
    food_use_only: bool = False,
    page: int = 1,
    page_size: int = 20,
) -> Dict[str, Any]:
    params: List[Any] = []
    where = ["1=1"]
    if query:
        where.append(
            "(idx.original_name LIKE ? OR idx.canonical_name LIKE ? OR CAST(idx.taxid AS TEXT) LIKE ?)"
        )
        wildcard = f"%{query}%"
        params.extend([wildcard, wildcard, wildcard])
    if curation_status:
        where.append("idx.curation_status = ?")
        params.append(curation_status)
    if gut_relevance:
        where.append("idx.gut_relevance = ?")
        params.append(gut_relevance)
    if mapped_only:
        where.append("idx.taxid IS NOT NULL")
    if food_use_only:
        where.append(
            "EXISTS (SELECT 1 FROM curated_food_intersection fi WHERE fi.original_name = idx.original_name)"
        )

    base_query = f"""
        FROM curated_microorganism_index AS idx
        WHERE {' AND '.join(where)}
    """
    total = conn.execute(f"SELECT COUNT(*) AS total {base_query}", params).fetchone()["total"]

    if page_size <= 0:
        limit_sql = ""
        paging_params: List[Any] = []
    else:
        limit_sql = " LIMIT ? OFFSET ?"
        paging_params = [page_size, (page - 1) * page_size]

    rows = conn.execute(
        f"""
        SELECT
            idx.*,
            COALESCE((
                SELECT GROUP_CONCAT(DISTINCT fi.source_name)
                FROM curated_food_intersection fi
                WHERE fi.original_name = idx.original_name
            ), '') AS food_sources
        {base_query}
        ORDER BY idx.source_record_count DESC, idx.original_name ASC
        {limit_sql}
        """,
        params + paging_params,
    ).fetchall()

    data = []
    for row in rows:
        item = dict(row)
        item["issue_flags"] = json.loads(item.pop("issue_flags_json", "[]"))
        item["synonyms"] = json.loads(item.pop("synonyms_json", "[]"))
        item["lineage_ex"] = json.loads(item.pop("lineage_json", "[]"))
        item["food_sources"] = [part for part in item.get("food_sources", "").split(",") if part]
        data.append(item)

    return {
        "data": data,
        "pagination": {
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": 1 if page_size <= 0 else (total + page_size - 1) // page_size,
        },
    }


def get_record_enrichment(conn: sqlite3.Connection, record_id: int) -> Optional[Dict[str, Any]]:
    record = conn.execute(
        """
        SELECT *
        FROM microorganism_alzheimer
        WHERE id = ?
        """,
        (record_id,),
    ).fetchone()
    if record is None:
        return None

    profile_bundle = get_microorganism_profile(conn, record["microorganism"])

    return {
        "record": dict(record),
        **profile_bundle,
    }


def get_microorganism_profile(conn: sqlite3.Connection, original_name: str) -> Dict[str, Any]:
    index_row = conn.execute(
        """
        SELECT *
        FROM curated_microorganism_index
        WHERE original_name = ?
        """,
        (original_name,),
    ).fetchone()
    profile_row = conn.execute(
        """
        SELECT *
        FROM curated_microorganism_profile
        WHERE original_name = ?
        """,
        (original_name,),
    ).fetchone()
    external_row = conn.execute(
        """
        SELECT *
        FROM curated_external_database_profile
        WHERE original_name = ?
        """,
        (original_name,),
    ).fetchone()
    food_rows = conn.execute(
        """
        SELECT *
        FROM curated_food_intersection
        WHERE original_name = ?
        ORDER BY source_name, official_name
        """,
        (original_name,),
    ).fetchall()
    supporting_rows = conn.execute(
        """
        SELECT
            id, pubmed_id, journal, doi_url, country, sample_country, paper_country,
            relative_abundance_change, significance_level, experimental_evidence,
            relevance_score, main_pathway, main_metabolite
        FROM microorganism_alzheimer
        WHERE microorganism = ?
        ORDER BY relevance_score DESC, id ASC
        LIMIT 20
        """,
        (original_name,),
    ).fetchall()

    index_dict = dict(index_row) if index_row else None
    if index_dict:
        index_dict["issue_flags"] = parse_json_field(index_dict.pop("issue_flags_json", "[]"))
        index_dict["synonyms"] = parse_json_field(index_dict.pop("synonyms_json", "[]"))
        index_dict["lineage_ex"] = parse_json_field(index_dict.pop("lineage_json", "[]"))

    profile_dict = dict(profile_row) if profile_row else None
    if profile_dict:
        for field in [
            "country_distribution_json",
            "journal_distribution_json",
            "pathway_distribution_json",
            "metabolite_distribution_json",
            "food_sources_json",
            "pubmed_ids_json",
            "record_ids_json",
        ]:
            profile_dict[field.replace("_json", "")] = parse_json_field(profile_dict.pop(field, "[]"))

    external_dict = dict(external_row) if external_row else None
    if external_dict:
        for field in [
            "representative_assemblies_json",
            "representative_16s_sequences_json",
            "representative_biosamples_json",
            "representative_bioprojects_json",
            "source_databases_json",
        ]:
            external_dict[field.replace("_json", "")] = parse_json_field(external_dict.pop(field, "[]"))

    return {
        "index": index_dict,
        "profile": profile_dict,
        "external_profile": external_dict,
        "food_intersections": [dict(row) for row in food_rows],
        "supporting_records": [dict(row) for row in supporting_rows],
    }


def list_food_intersections(
    conn: sqlite3.Connection,
    *,
    query: str = "",
    source_key: str = "",
    application_scope: str = "",
    curation_status: str = "",
    page: int = 1,
    page_size: int = 20,
) -> Dict[str, Any]:
    params: List[Any] = []
    where = ["1=1"]
    if query:
        wildcard = f"%{query}%"
        where.append(
            "(fi.original_name LIKE ? OR fi.canonical_name LIKE ? OR fi.official_name LIKE ?)"
        )
        params.extend([wildcard, wildcard, wildcard])
    if source_key:
        where.append("fi.source_key = ?")
        params.append(source_key)
    if application_scope:
        where.append("fi.application_scope = ?")
        params.append(application_scope)
    if curation_status:
        where.append("idx.curation_status = ?")
        params.append(curation_status)

    base_query = f"""
        FROM curated_food_intersection fi
        JOIN curated_microorganism_index idx
          ON idx.original_name = fi.original_name
        WHERE {' AND '.join(where)}
    """
    total = conn.execute(f"SELECT COUNT(*) AS total {base_query}", params).fetchone()["total"]

    if page_size <= 0:
        limit_sql = ""
        paging_params: List[Any] = []
    else:
        limit_sql = " LIMIT ? OFFSET ?"
        paging_params = [page_size, (page - 1) * page_size]

    rows = conn.execute(
        f"""
        SELECT
            fi.*,
            idx.curation_status,
            idx.gut_relevance,
            idx.rank,
            idx.source_record_count,
            idx.source_pubmed_count,
            idx.increase_count,
            idx.decrease_count,
            idx.significant_count,
            idx.evidence_yes_count
        {base_query}
        ORDER BY idx.source_record_count DESC, fi.source_name ASC, fi.original_name ASC
        {limit_sql}
        """,
        params + paging_params,
    ).fetchall()

    return {
        "data": [dict(row) for row in rows],
        "pagination": {
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": 1 if page_size <= 0 else (total + page_size - 1) // page_size,
        },
    }


def upsert_external_database_profile(
    conn: sqlite3.Connection,
    *,
    original_name: str,
    canonical_name: Optional[str],
    taxid: int,
    rank: str,
    summary: Dict[str, Any],
    now_iso: str,
) -> None:
    conn.execute(
        """
        UPDATE curated_microorganism_index
        SET assembly_count = ?, nuccore_16s_count = ?, last_synced_at = ?
        WHERE original_name = ?
        """,
        (
            summary["assembly_count"],
            summary["nuccore_16s_count"],
            now_iso,
            original_name,
        ),
    )
    conn.execute(
        """
        UPDATE curated_microorganism_profile
        SET assembly_count = ?, nuccore_16s_count = ?, last_synced_at = ?
        WHERE original_name = ?
        """,
        (
            summary["assembly_count"],
            summary["nuccore_16s_count"],
            now_iso,
            original_name,
        ),
    )
    conn.execute(
        """
        INSERT INTO curated_external_database_profile (
            original_name, canonical_name, taxid, rank, ncbi_taxonomy_url,
            assembly_count, representative_assemblies_json,
            nuccore_total_count, nuccore_16s_count, representative_16s_sequences_json,
            biosample_count, representative_biosamples_json,
            bioproject_count, representative_bioprojects_json,
            source_databases_json, last_synced_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(original_name) DO UPDATE SET
            canonical_name = excluded.canonical_name,
            taxid = excluded.taxid,
            rank = excluded.rank,
            ncbi_taxonomy_url = excluded.ncbi_taxonomy_url,
            assembly_count = excluded.assembly_count,
            representative_assemblies_json = excluded.representative_assemblies_json,
            nuccore_total_count = excluded.nuccore_total_count,
            nuccore_16s_count = excluded.nuccore_16s_count,
            representative_16s_sequences_json = excluded.representative_16s_sequences_json,
            biosample_count = excluded.biosample_count,
            representative_biosamples_json = excluded.representative_biosamples_json,
            bioproject_count = excluded.bioproject_count,
            representative_bioprojects_json = excluded.representative_bioprojects_json,
            source_databases_json = excluded.source_databases_json,
            last_synced_at = excluded.last_synced_at
        """,
        (
            original_name,
            canonical_name,
            taxid,
            rank,
            f"https://www.ncbi.nlm.nih.gov/Taxonomy/Browser/wwwtax.cgi?id={taxid}",
            summary["assembly_count"],
            json.dumps(summary["representative_assemblies"], ensure_ascii=False),
            summary["nuccore_total_count"],
            summary["nuccore_16s_count"],
            json.dumps(summary["representative_16s_sequences"], ensure_ascii=False),
            summary["biosample_count"],
            json.dumps(summary["representative_biosamples"], ensure_ascii=False),
            summary["bioproject_count"],
            json.dumps(summary["representative_bioprojects"], ensure_ascii=False),
            json.dumps(summary["source_databases"], ensure_ascii=False),
            now_iso,
        ),
    )


def prefetch_external_database_profiles(
    conn: sqlite3.Connection,
    client: NcbiTaxonomyClient,
    now_iso: str,
) -> None:
    rows = conn.execute(
        """
        SELECT original_name, canonical_name, taxid, rank, curation_status, source_record_count
        FROM curated_microorganism_index
        WHERE taxid IS NOT NULL
          AND LOWER(rank) IN ('species', 'subspecies', 'genus')
          AND NOT EXISTS (
              SELECT 1
              FROM curated_external_database_profile ext
              WHERE ext.original_name = curated_microorganism_index.original_name
          )
        ORDER BY
          CASE curation_status
            WHEN 'high_confidence' THEN 1
            WHEN 'moderate_confidence' THEN 2
            WHEN 'needs_manual_review' THEN 3
            ELSE 4
          END,
          source_record_count DESC,
          original_name ASC
        """
    ).fetchall()

    total = len(rows)
    for index, row in enumerate(rows, start=1):
        try:
            summary = client.fetch_external_database_profile(int(row["taxid"]))
        except Exception:
            continue

        upsert_external_database_profile(
            conn,
            original_name=row["original_name"],
            canonical_name=row["canonical_name"],
            taxid=int(row["taxid"]),
            rank=row["rank"] or "",
            summary=summary,
            now_iso=now_iso,
        )

        if index % 10 == 0 or index == total:
            conn.commit()
            print(f"[integration] external profile {index}/{total}", flush=True)

    conn.commit()


def refresh_sequence_summary_for_original_name(conn: sqlite3.Connection, original_name: str) -> None:
    row = conn.execute(
        """
        SELECT original_name, canonical_name, taxid, rank, assembly_count, nuccore_16s_count
        FROM curated_microorganism_index
        WHERE original_name = ?
        """,
        (original_name,),
    ).fetchone()
    if row is None:
        return
    if not row["taxid"]:
        return
    if (row["rank"] or "").lower() not in {"species", "subspecies", "genus"}:
        return

    external_row = conn.execute(
        """
        SELECT original_name
        FROM curated_external_database_profile
        WHERE original_name = ?
        """,
        (original_name,),
    ).fetchone()
    if (
        row["assembly_count"] is not None
        and row["nuccore_16s_count"] is not None
        and external_row is not None
    ):
        return

    client = NcbiTaxonomyClient()
    try:
        summary = client.fetch_external_database_profile(int(row["taxid"]))
    except Exception:
        return

    now_iso = datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
    upsert_external_database_profile(
        conn,
        original_name=original_name,
        canonical_name=row["canonical_name"],
        taxid=int(row["taxid"]),
        rank=row["rank"] or "",
        summary=summary,
        now_iso=now_iso,
    )
    conn.commit()
    conn.commit()
