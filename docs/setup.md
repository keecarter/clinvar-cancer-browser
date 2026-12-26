# Run the browser

The source includes the application, the data pipeline and tests. You supply a Python 3 environment, MySQL, and a CGI-capable web server. The data files and credentials stay local.

## 1. Prepare Python

From the project root, run the following commands on macOS or Linux.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m unittest discover -s tests -v
```

The tests use small in-memory fixtures. They check condition matching, exact IDs, literal text, escaping, and the position plot without contacting MySQL or ClinVar.

## 2. Generate a dataset

```bash
python3 scripts/filter_clinvar.py
python3 scripts/load_clinvar.py --dry-run
```

The filter streams [variant_summary.txt.gz](https://ftp.ncbi.nlm.nih.gov/pub/clinvar/tab_delimited/variant_summary.txt.gz), checks the headings and writes 26 selected fields to `data/clinvar_cancer_variants.tsv`. It retains GRCh38 records with at least one target gene. The dry run counts raw rows and condition links before deduplication.

The project snapshot contained 68,001 distinct Variation IDs, 149,435 raw links and 149,427 distinct variant–condition pairs. For repeatable work, record the download date and keep a private copy of the filtered file. A later download will have different counts.

## 3. Build the database

Choose a fresh MySQL database and replace the example names with your own. From the project root, load the tables with an account authorized to create them.

```bash
mysql -u YOUR_DATABASE_USERNAME -p YOUR_DATABASE_NAME < sql/schema.sql
```

Create an untracked `scripts/config.py` for the loader. Replace all placeholder values locally.

```python
DB_HOST = "localhost"
DB_NAME = "your_database_name"
DB_USER = "your_loader_username"
DB_PASSWORD = "your_loader_password"
```

```bash
chmod 600 scripts/config.py
python3 scripts/load_clinvar.py
mysql -u YOUR_DATABASE_USERNAME -p YOUR_DATABASE_NAME < sql/analysis.sql
```

The loader inserts or updates records by Variation ID, reuses conditions by name and identifier, and commits every 1,000 variants. A repeat load can retain obsolete records and links. Use a fresh database to compare releases.

## 4. Serve the application

Keep the source checkout outside the public web directory. In a dedicated deployment directory, preserve the relative paths of `index.html`, `css/`, `js/`, `cgi-bin/` and `templates/`. Configure your web server to serve the static files and execute only the three `.cgi` endpoints under `cgi-bin/`. Deny direct web access to Python helpers and templates. Keep `scripts/`, `data/`, configuration files and Git metadata out of the web directory.

The CGI scripts use `#!/usr/bin/env python3`. Make sure that interpreter can import both dependencies. A web server may use a different PATH from your shell. Give the service account read access to the templates and execute access to the three CGI entry points.

Create a second configuration file outside the web directory using the same four keys and a read-only MySQL account. Set the CGI environment variable `CLINVAR_CONFIG` to its absolute path. The default is `~/.clinvar/config.py` for the account running CGI. Limit access to that account.

Open the deployed `index.html`, follow a gene link and search for `17660`. A static file server alone cannot run the CGI endpoints. See the [walkthrough](tour.md) for expected behavior.

## Data model

| Table | Purpose |
|---|---|
| `clinvar_genes` | Stores gene identifiers and symbols. |
| `clinvar_variants` | Stores variant identifiers, names, coordinates, alleles, classifications, and review information. |
| `clinvar_variant_genes` | Links variants to genes. |
| `clinvar_conditions` | Stores condition names and identifiers. |
| `clinvar_variant_conditions` | Links variants to associated conditions. |
| `clinvar_interpretations` | Reserved for potential future submitter-level interpretation data. The loader leaves this table empty. |

The gene and condition junction tables support many-to-many relationships, reducing duplication and allowing a variant to be associated with multiple conditions or genes. The internal variant primary key is distinct from the unique public ClinVar Variation ID. The loader reuses condition records based on the combination of condition name and identifier and ignores duplicate junction-table entries.

Condition names and identifiers use `TEXT` fields to accommodate long values observed during the initial database load. The schema was revised after a field-length error and the subsequent load completed successfully.

### Review stars and conflicting classifications

The loader converts the aggregate ClinVar review status to a numeric value as shown below.

| Stars | Review status |
|---:|---|
| 4 | Practice guideline |
| 3 | Reviewed by expert panel |
| 2 | Criteria provided, multiple submitters, no conflicts |
| 1 | Criteria provided, conflicting classifications or single submitter |
| 0 | No assertion criteria, no assertion, no classification, missing or unmapped status |

Review stars describe how a record was reviewed. The browser retains conflicting classifications as reported by ClinVar. The original ClinVar record should be consulted for individual submissions and condition-specific evidence.
