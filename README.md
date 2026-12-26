# Hereditary Cancer Variant Browser

Search **68,001 ClinVar variants** across BRCA1, BRCA2, TP53, PALB2, and ATM. Compare clinical classifications and plot genomic positions on GRCh38.

`Python` `MySQL` `Jinja2` `JavaScript` `SVG`

[Screenshot tour](docs/tour.md) · [Setup guide](docs/setup.md) · [SQL analysis](sql/analysis.sql)

![BRCA1 dashboard with 15,644 total records and 3,807 matching the Pathogenic filter](docs/screenshots/filtered-results.png)

## Genomic Data Analysis

Analysis of 15,644 BRCA1 variants identified a genomic interval on chromosome 17 with a higher proportion of pathogenic classifications compared with the remaining BRCA1 positions.

| Genomic Region (GRCh38) | Total Variants | Pathogenic | Percentage |
|---|---:|---:|---:|
| chr17:43,089,902–43,093,354 | 4,141 | 1,376 | 33.2% |
| Remaining BRCA1 positions | 11,503 | 2,431 | 21.1% |

<details>
<summary><strong>View detailed findings and interpretation</strong></summary>

The observed difference persisted after accounting for the number of variant records in each region.

Further analysis revealed that deletions represented 18.8% of variants within the interval compared with 12.9% elsewhere in BRCA1. Among these deletions, 88.7% within the interval were classified as pathogenic compared with 77.2% outside it.

These findings suggest that differences in variant composition and clinical classifications contribute to the observed distribution.

This analysis is exploratory and reflects records submitted to ClinVar. The results cannot establish mutation rates or individual cancer risk.

</details>

[View genomic distribution](docs/screenshots/position-plot.png) · [View SQL analysis](sql/analysis.sql)

## Example Queries

| Search Type | Example | Results |
|---|---|---:|
| Gene symbol | `BRCA1` | 15,644 |
| Clinical condition | `breast cancer` | 42,030 |
| dbSNP identifier | `rs80357064` | 3 |
| HGVS notation | `c.190T>G` | 2 |
| ClinVar Variation ID | `17660` | 1 |

*Result counts reflect the original ClinVar dataset used for this project, queried with the updated search functionality.*

## How It Works

- **Data pipeline.** Python streams the compressed [NCBI ClinVar summary](https://ftp.ncbi.nlm.nih.gov/pub/clinvar/tab_delimited/variant_summary.txt.gz), filters five genes on GRCh38, and loads a normalized MySQL schema. The snapshot links 68,001 distinct variants to 428 condition records through 149,427 associations.
- **Search and filtering.** Parameterized queries handle identifiers, partial HGVS expressions and condition terms. The dashboard keeps the gene-wide classification distribution visible as the table and plot respond to filters.
- **Presentation.** Python calculates the bin counts and coordinates. Jinja2 renders the HTML and SVG with automatic escaping. JavaScript updates the dashboard and browser history. Ordinary links and forms also work without JavaScript.

## Run Locally

With Python 3 and a virtual environment, run the offline tests first.

```bash
python3 -m pip install -r requirements.txt
python3 -m unittest discover -s tests -v
```

Follow the [setup guide](docs/setup.md) for MySQL, data loading and CGI deployment. The [tour](docs/tour.md) uses screenshots from the original implementation. This portfolio edition adds multi-term condition search and Jinja2 templates. A new ClinVar download can change all counts.

**Keidra Carter** · Bioinformatics portfolio project · For research and education only.
