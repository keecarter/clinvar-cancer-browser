# Hereditary Cancer Variant Browser

Explore **68,001 ClinVar variants** across **BRCA1, BRCA2, TP53, PALB2, and ATM** in a GRCh38 snapshot. Search a condition, compare classifications, and follow a genomic interval down to individual variant records.

**Python · MySQL · Jinja2 · JavaScript · SVG**
[Setup and database build](docs/setup.md) · [Screenshot tour](docs/tour.md) · [Analysis queries](sql/analysis.sql)

![BRCA1 dashboard with 15,644 total records and 3,807 matching the Pathogenic filter](docs/screenshots/filtered-results.png)

## What explains the peak in BRCA1?

The tallest bar in the BRCA1 Pathogenic plot contains 1,376 records. A high count could simply reflect a region with more records overall. I compared the proportion of records classified as Pathogenic inside that interval with the proportion elsewhere in BRCA1.

| GRCh38 chromosome 17 | All records | Pathogenic | Share | Pathogenic deletions |
|---|---:|---:|---:|---:|
| 43,089,902–43,093,354 | 4,141 | 1,376 | 33.2% | 690 |
| Remaining BRCA1 positions | 11,503 | 2,431 | 21.1% | 1,142 |

The difference persisted after accounting for record volume. Deletions made up 18.8% of records inside the interval and 12.9% outside it. Of the deletions, 88.7% inside and 77.2% outside carried the Pathogenic label. Both the mix of variant types and the classifications within each type matter when interpreting this peak.

The comparison is descriptive. I chose the interval after viewing the plot, and ClinVar reflects submitted records. These counts cannot establish a mutation rate or estimate individual cancer risk. [See the plot](docs/screenshots/position-plot.png) or [run the queries](sql/analysis.sql).

## Try three searches

| Query | What it demonstrates in the project snapshot |
|---|---|
| `breast cancer` | Finds 42,030 variants by matching both terms within a single condition name, in either order. A contiguous phrase search found only 595. |
| `rs80357064` | Returns three distinct BRCA1 variants at the same position. Open Variation ID `17660` to inspect one record. |
| `c.190T>G` | Returns a BRCA1 record and an ATM record. Check the transcript and gene to distinguish them. |

## How it works

- **Data pipeline.** Python streams the compressed [NCBI ClinVar summary](https://ftp.ncbi.nlm.nih.gov/pub/clinvar/tab_delimited/variant_summary.txt.gz), filters five genes on GRCh38, and loads a normalized MySQL schema. The snapshot links 68,001 distinct variants to 428 condition records through 149,427 associations.
- **Search and filtering.** Parameterized queries handle identifiers, partial HGVS expressions and condition terms. The dashboard keeps the gene-wide classification distribution visible as the table and plot respond to filters.
- **Presentation.** Python calculates the bin counts and coordinates. Jinja2 renders the HTML and SVG with automatic escaping. JavaScript updates the dashboard and browser history. Ordinary links and forms also work without JavaScript.

## Run locally

With Python 3 and a virtual environment, run the offline tests first.

```bash
python3 -m pip install -r requirements.txt
python3 -m unittest discover -s tests -v
```

Follow the [setup guide](docs/setup.md) for MySQL, data loading and CGI deployment. The [tour](docs/tour.md) uses screenshots from the original implementation. This portfolio edition adds multi-term condition search and Jinja2 templates. A new ClinVar download can change all counts.

**Keidra Carter** · Bioinformatics portfolio project · For research and education only.
