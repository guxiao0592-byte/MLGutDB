// 1. 约束
CREATE CONSTRAINT micro_id IF NOT EXISTS
FOR (n:Microorganism) REQUIRE n.microorganism_id IS UNIQUE;

CREATE CONSTRAINT disease_id IF NOT EXISTS
FOR (n:Disease) REQUIRE n.disease_id IS UNIQUE;

CREATE CONSTRAINT pub_id IF NOT EXISTS
FOR (n:Publication) REQUIRE n.pubmed_id IS UNIQUE;

CREATE CONSTRAINT assoc_id IF NOT EXISTS
FOR (n:Association) REQUIRE n.association_id IS UNIQUE;

CREATE CONSTRAINT pathway_id IF NOT EXISTS
FOR (n:Pathway) REQUIRE n.pathway_id IS UNIQUE;

CREATE CONSTRAINT metabolite_id IF NOT EXISTS
FOR (n:Metabolite) REQUIRE n.metabolite_id IS UNIQUE;

CREATE CONSTRAINT context_id IF NOT EXISTS
FOR (n:ExperimentContext) REQUIRE n.context_id IS UNIQUE;


// 2. 导入节点
LOAD CSV WITH HEADERS FROM 'file:///microorganisms.csv' AS row
MERGE (n:Microorganism {microorganism_id: row.microorganism_id})
SET n.name = row.name,
    n.canonical_name = row.canonical_name,
    n.entity_type = row.entity_type;

LOAD CSV WITH HEADERS FROM 'file:///diseases.csv' AS row
MERGE (n:Disease {disease_id: row.disease_id})
SET n.name = row.name;

LOAD CSV WITH HEADERS FROM 'file:///publications.csv' AS row
MERGE (n:Publication {pubmed_id: row.pubmed_id})
SET n.doi = row.doi,
    n.journal = row.journal,
    n.pubmed_url = row.pubmed_url,
    n.doi_url = row.doi_url,
    n.paper_country = row.paper_country;

LOAD CSV WITH HEADERS FROM 'file:///pathways.csv' AS row
MERGE (n:Pathway {pathway_id: row.pathway_id})
SET n.name = row.name;

LOAD CSV WITH HEADERS FROM 'file:///metabolites.csv' AS row
MERGE (n:Metabolite {metabolite_id: row.metabolite_id})
SET n.name = row.name;

LOAD CSV WITH HEADERS FROM 'file:///contexts.csv' AS row
MERGE (n:ExperimentContext {context_id: row.context_id})
SET n.sample_source_tag = row.sample_source_tag,
    n.sample_country = row.sample_country,
    n.country = row.country;

LOAD CSV WITH HEADERS FROM 'file:///associations.csv' AS row
MERGE (n:Association {association_id: row.association_id})
SET n.ad_relation = row.ad_relation,
    n.relative_abundance_change = row.relative_abundance_change,
    n.relevance_score = toFloat(row.relevance_score),
    n.experimental_evidence = row.experimental_evidence,
    n.significance_level = row.significance_level,
    n.fold_change = row.fold_change,
    n.p_value = row.p_value,
    n.created_at = row.created_at;


// 3. 导入关系
LOAD CSV WITH HEADERS FROM 'file:///rel_micro_assoc.csv' AS row
MATCH (a:Microorganism {microorganism_id: row.microorganism_id})
MATCH (b:Association {association_id: row.association_id})
MERGE (a)-[:HAS_ASSOCIATION]->(b);

LOAD CSV WITH HEADERS FROM 'file:///rel_assoc_disease.csv' AS row
MATCH (a:Association {association_id: row.association_id})
MATCH (b:Disease {disease_id: row.disease_id})
MERGE (a)-[:WITH_DISEASE]->(b);

LOAD CSV WITH HEADERS FROM 'file:///rel_pub_assoc.csv' AS row
MATCH (a:Publication {pubmed_id: row.pubmed_id})
MATCH (b:Association {association_id: row.association_id})
MERGE (a)-[:SUPPORTS]->(b);

LOAD CSV WITH HEADERS FROM 'file:///rel_assoc_pathway.csv' AS row
MATCH (a:Association {association_id: row.association_id})
MATCH (b:Pathway {pathway_id: row.pathway_id})
MERGE (a)-[:INVOLVES_PATHWAY]->(b);

LOAD CSV WITH HEADERS FROM 'file:///rel_assoc_metabolite.csv' AS row
MATCH (a:Association {association_id: row.association_id})
MATCH (b:Metabolite {metabolite_id: row.metabolite_id})
MERGE (a)-[:INVOLVES_METABOLITE]->(b);

LOAD CSV WITH HEADERS FROM 'file:///rel_assoc_context.csv' AS row
MATCH (a:Association {association_id: row.association_id})
MATCH (b:ExperimentContext {context_id: row.context_id})
MERGE (a)-[:OBSERVED_IN]->(b);
