# Follow a variant from the gene dashboard to ClinVar

These screenshots document the original application. The portfolio edition retains the same workflow, moves presentation to Jinja2 and broadens multi-word condition searches. The search hints and footer have changed.

## 1. Choose BRCA1

Open the [homepage](screenshots/homepage.png) and select BRCA1. In the original snapshot, the dashboard shows 15,644 records. Select the Pathogenic bar to narrow the results to 3,807 records. The clinical significance chart retains the full gene as its denominator.

![BRCA1 dashboard and clinical significance chart](screenshots/gene-dashboard.png)

## 2. Inspect the genomic distribution

The stacked plot groups variant start coordinates into up to 30 equal-width bins. For each gene the application uses the chromosome with the most valid positions and keeps the same bins as filters change. Select a segment or focus it with the keyboard to inspect its interval and count.

![BRCA1 plot with stacked classification counts and results table](screenshots/position-plot.png)

To reproduce the [interval comparison](../sql/analysis.sql), choose the [Pathogenic filter](screenshots/filtered-results.png) and inspect the tallest bar. Clear the filters to keep BRCA1 selected, then select Deletion and three review stars. The original snapshot has 1,071 matches for that combination.

## 3. Search by name or identifier

Open [Search](screenshots/search.png) and enter `c.68_69del`. The example shows a partial match within a longer transcript description. Gene symbols, rsIDs and numeric Variation IDs match exactly. A VCV accession is resolved by its numeric identifier.

![A partial HGVS search returns one record](screenshots/search-results.png)

Try `breast cancer` in the portfolio version. Both terms must occur within one condition name. Order and capitalization can vary. Each term is a literal substring, so this search does not expand synonyms. The results table previews up to three conditions. Open a record to see all of them.

## 4. Read the full record

Search for `17677` and select the Variation ID to view the coordinates, alleles, review status, associated conditions and link to NCBI. Compare this record with [TP53 Variation ID 12350](screenshots/conflicting-variant.png), which carries conflicting classifications in the project snapshot.

![BRCA1 record with genomic information and review status](screenshots/variant-details.png)

Review stars describe the level of review. A condition link alone cannot establish a causal relationship. Use the source record to inspect individual interpretations.

[Original homepage HTML validation](screenshots/html-validation.png) · [Setup](setup.md) · [Project overview](../README.md)
