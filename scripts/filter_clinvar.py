#!/usr/bin/env python3

import csv
import gzip
import io
import re
import urllib.request
from pathlib import Path

CLINVAR_URL = (
    "https://ftp.ncbi.nlm.nih.gov/pub/clinvar/"
    "tab_delimited/variant_summary.txt.gz"
)

TARGET_GENES = {
    "BRCA1",
    "BRCA2",
    "TP53",
    "PALB2",
    "ATM",
}

TARGET_ASSEMBLY = "GRCh38"

OUTPUT_FILE = Path("data/clinvar_cancer_variants.tsv")

FIELDS = [
    "AlleleID",
    "Type",
    "Name",
    "GeneID",
    "GeneSymbol",
    "HGNC_ID",
    "ClinicalSignificance",
    "ClinSigSimple",
    "LastEvaluated",
    "RS# (dbSNP)",
    "RCVaccession",
    "PhenotypeIDS",
    "PhenotypeList",
    "Assembly",
    "Chromosome",
    "Start",
    "Stop",
    "ReferenceAllele",
    "AlternateAllele",
    "ReviewStatus",
    "NumberSubmitters",
    "VariationID",
    "PositionVCF",
    "ReferenceAlleleVCF",
    "AlternateAlleleVCF",
    "SCVsForAggregateGermlineClassification",
]


def gene_matches(gene_field):
    symbols = {
        symbol.strip()
        for symbol in re.split(r"[;,|]", gene_field)
        if symbol.strip()
    }

    return bool(symbols & TARGET_GENES)


def main():
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    count = 0

    print("Streaming ClinVar data...")
    print(f"Assembly: {TARGET_ASSEMBLY}")
    print("Genes:", ", ".join(sorted(TARGET_GENES)))

    with urllib.request.urlopen(CLINVAR_URL) as response:
        with gzip.GzipFile(fileobj=response) as compressed:
            with io.TextIOWrapper(
                compressed,
                encoding="utf-8",
                newline=""
            ) as text_file:

                reader = csv.DictReader(
                    text_file,
                    delimiter="\t"
                )

                # ClinVar names the first column "#AlleleID".
                # Normalize it to "AlleleID" for easier processing.
                if reader.fieldnames and reader.fieldnames[0] == "#AlleleID":
                    reader.fieldnames[0] = "AlleleID"

                missing_fields = [
                    field
                    for field in FIELDS
                    if field not in reader.fieldnames
                ]

                if missing_fields:
                    raise ValueError(
                        "Missing expected ClinVar fields: "
                        + ", ".join(missing_fields)
                    )

                with OUTPUT_FILE.open(
                    "w",
                    encoding="utf-8",
                    newline=""
                ) as output:

                    writer = csv.DictWriter(
                        output,
                        fieldnames=FIELDS,
                        delimiter="\t"
                    )

                    writer.writeheader()

                    for row in reader:

                        if row["Assembly"] != TARGET_ASSEMBLY:
                            continue

                        if not gene_matches(row["GeneSymbol"]):
                            continue

                        writer.writerow(
                            {
                                field: row.get(field, "")
                                for field in FIELDS
                            }
                        )

                        count += 1

    print()
    print(f"Finished.")
    print(f"Variants written: {count:,}")
    print(f"Output: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
