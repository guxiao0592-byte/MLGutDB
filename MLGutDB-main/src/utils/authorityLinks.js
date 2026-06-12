function normalizeTaxid(taxid) {
  if (taxid === null || taxid === undefined || taxid === '') {
    return ''
  }

  return String(taxid).trim()
}

function normalizeName(canonicalName, originalName) {
  return (canonicalName || originalName || '').trim()
}

function buildNcbiSearchTerm(taxid, name, suffix = '') {
  if (taxid) {
    return `txid${taxid}[Organism:exp]${suffix}`
  }

  if (!name) {
    return ''
  }

  return `${name}[Organism]${suffix}`
}

function buildNcbiSearchUrl(basePath, term) {
  if (!term) {
    return ''
  }

  return `https://www.ncbi.nlm.nih.gov/${basePath}/?term=${encodeURIComponent(term)}`
}

export function buildNcbiTaxonomyUrl({ taxid, canonicalName, originalName } = {}) {
  const normalizedTaxid = normalizeTaxid(taxid)

  if (normalizedTaxid) {
    return `https://www.ncbi.nlm.nih.gov/Taxonomy/Browser/wwwtax.cgi?id=${normalizedTaxid}`
  }

  const query = normalizeName(canonicalName, originalName)
  if (!query) {
    return ''
  }

  return `https://www.ncbi.nlm.nih.gov/Taxonomy/Browser/wwwtax.cgi?name=${encodeURIComponent(query)}`
}

export function buildAuthorityLinks({ taxid, canonicalName, originalName } = {}) {
  const normalizedTaxid = normalizeTaxid(taxid)
  const normalizedName = normalizeName(canonicalName, originalName)

  if (!normalizedTaxid && !normalizedName) {
    return []
  }

  const nucleotideTerm = buildNcbiSearchTerm(normalizedTaxid, normalizedName)
  const assemblyTerm = buildNcbiSearchTerm(normalizedTaxid, normalizedName)
  const biosampleTerm = buildNcbiSearchTerm(normalizedTaxid, normalizedName)
  const bioprojectTerm = buildNcbiSearchTerm(normalizedTaxid, normalizedName)
  const bacdiveQuery = normalizedTaxid ? `taxid:${normalizedTaxid}` : normalizedName

  return [
    {
      key: 'ncbi-taxonomy',
      label: 'NCBI Taxonomy',
      url: buildNcbiTaxonomyUrl({
        taxid: normalizedTaxid,
        canonicalName: normalizedName,
        originalName: normalizedName
      })
    },
    {
      key: 'ncbi-assembly',
      label: 'NCBI Assembly',
      url: buildNcbiSearchUrl('assembly', assemblyTerm)
    },
    {
      key: 'ncbi-nucleotide',
      label: 'NCBI Nucleotide',
      url: buildNcbiSearchUrl('nuccore', nucleotideTerm)
    },
    {
      key: 'ncbi-biosample',
      label: 'NCBI BioSample',
      url: buildNcbiSearchUrl('biosample', biosampleTerm)
    },
    {
      key: 'ncbi-bioproject',
      label: 'NCBI BioProject',
      url: buildNcbiSearchUrl('bioproject', bioprojectTerm)
    },
    {
      key: 'bacdive',
      label: 'BacDive',
      url: bacdiveQuery ? `https://bacdive.dsmz.de/search?search=${encodeURIComponent(bacdiveQuery)}` : ''
    }
  ].filter(link => link.url)
}
