-- Count each variant once per gene. Only exact classifications enter each numerator.
SELECT g.gene_symbol, COUNT(*) AS variants,
       SUM(v.clinical_significance = 'Pathogenic') AS pathogenic,
       SUM(v.clinical_significance = 'Uncertain significance') AS uncertain
FROM clinvar_variants AS v
JOIN clinvar_variant_genes AS vg ON vg.variant_id = v.variant_id
JOIN clinvar_genes AS g ON g.gene_id = vg.gene_id
GROUP BY g.gene_symbol
ORDER BY g.gene_symbol;

-- Compare the selected BRCA1 interval from the project snapshot with the rest of chr17 BRCA1.
SELECT CASE WHEN v.start_position BETWEEN 43089902 AND 43093354
            THEN 'Inside' ELSE 'Outside' END AS region_label,
       COUNT(*) AS variants,
       SUM(v.clinical_significance = 'Pathogenic') AS pathogenic,
       SUM(v.variant_type = 'Deletion') AS deletions,
       SUM(v.variant_type = 'Deletion' AND v.clinical_significance = 'Pathogenic') AS pathogenic_deletions
FROM clinvar_variants AS v
JOIN clinvar_variant_genes AS vg ON vg.variant_id = v.variant_id
JOIN clinvar_genes AS g ON g.gene_id = vg.gene_id
WHERE g.gene_symbol = 'BRCA1' AND v.assembly = 'GRCh38'
  AND v.chromosome = '17' AND v.start_position > 0
GROUP BY region_label;

-- Compare phrase and word matching within the same label, counting distinct variants.
SELECT COUNT(DISTINCT CASE WHEN LOWER(c.condition_name) LIKE '%breast cancer%'
                            THEN vc.variant_id END) AS exact_phrase,
       COUNT(DISTINCT CASE WHEN LOWER(c.condition_name) LIKE '%breast%'
                            AND LOWER(c.condition_name) LIKE '%cancer%'
                            THEN vc.variant_id END) AS both_terms,
       COUNT(DISTINCT CASE WHEN LOWER(c.condition_name) LIKE '%breast%'
                            THEN vc.variant_id END) AS breast_only_query
FROM clinvar_conditions AS c
JOIN clinvar_variant_conditions AS vc ON vc.condition_id = c.condition_id;
