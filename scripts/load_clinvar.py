#!/usr/bin/env python3

import argparse
import csv
import re
from collections import Counter
from pathlib import Path

INPUT_FILE = Path("data/clinvar_cancer_variants.tsv")

TARGET_GENES = {
    "BRCA1",
    "BRCA2",
    "TP53",
    "PALB2",
    "ATM",
}


REVIEW_STARS = {
    "practice guideline": 4,
    "reviewed by expert panel": 3,
    "criteria provided, multiple submitters, no conflicts": 2,
    "criteria provided, conflicting classifications": 1,
    "criteria provided, single submitter": 1,
    "no assertion criteria provided": 0,
    "no assertion provided": 0,
    "no classification provided": 0,
}


def clean(value):
    if value is None:
        return None

    value = value.strip()

    if value in {"", "-", "na", "NA"}:
        return None

    return value


def clean_int(value):
    value = clean(value)

    if value is None:
        return None

    try:
        return int(value)
    except ValueError:
        return None


def normalize_rsid(value):
    value = clean(value)

    if value is None:
        return None

    if value.lower().startswith("rs"):
        return value

    return f"rs{value}"


def extract_target_genes(gene_field):
    if not gene_field:
        return []

    symbols = [
        symbol.strip()
        for symbol in re.split(r"[;,|]", gene_field)
        if symbol.strip()
    ]

    return [
        symbol
        for symbol in symbols
        if symbol in TARGET_GENES
    ]


def split_conditions(names, identifiers):
    name_list = names.split("|") if names else []
    id_list = identifiers.split("|") if identifiers else []

    length = max(len(name_list), len(id_list))

    conditions = []

    for i in range(length):
        name = clean(name_list[i]) if i < len(name_list) else None
        identifier = clean(id_list[i]) if i < len(id_list) else None

        if name:
            conditions.append((name, identifier))

    return conditions


def review_stars(review_status):
    if not review_status:
        return 0

    return REVIEW_STARS.get(review_status.lower(), 0)


def dry_run():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"{INPUT_FILE} does not exist. Run filter_clinvar.py first."
        )

    total_rows = 0
    genes = Counter()
    significance = Counter()
    review_statuses = Counter()
    variant_types = Counter()
    condition_count = 0
    multi_gene_rows = 0

    with INPUT_FILE.open(
        encoding="utf-8",
        newline=""
    ) as handle:

        reader = csv.DictReader(
            handle,
            delimiter="\t"
        )

        for row in reader:
            total_rows += 1

            target_genes = extract_target_genes(
                row["GeneSymbol"]
            )

            if len(target_genes) > 1:
                multi_gene_rows += 1

            for gene in target_genes:
                genes[gene] += 1

            significance[
                clean(row["ClinicalSignificance"]) or "Unknown"
            ] += 1

            review_statuses[
                clean(row["ReviewStatus"]) or "Unknown"
            ] += 1

            variant_types[
                clean(row["Type"]) or "Unknown"
            ] += 1

            condition_count += len(
                split_conditions(
                    row["PhenotypeList"],
                    row["PhenotypeIDS"]
                )
            )

    print("Dry run complete.")
    print()
    print(f"Variants: {total_rows:,}")
    print(f"Condition links: {condition_count:,}")
    print(f"Rows linked to multiple target genes: {multi_gene_rows:,}")

    print("\nTarget gene associations:")
    for gene in sorted(TARGET_GENES):
        print(f"{gene}: {genes[gene]:,}")

    print("\nTop clinical significance values:")
    for value, count in significance.most_common(10):
        print(f"{value}: {count:,}")

    print("\nReview statuses:")
    for value, count in review_statuses.most_common():
        print(f"{value}: {count:,}")

    print("\nTop variant types:")
    for value, count in variant_types.most_common(10):
        print(f"{value}: {count:,}")


def load_database():
    try:
        import mysql.connector
    except ImportError:
        raise SystemExit(
            "mysql-connector-python is required for database loading."
        )

    try:
        import config
    except ImportError:
        raise SystemExit(
            "Missing config.py. Create scripts/config.py with "
            "DB_HOST, DB_USER, DB_PASSWORD, and DB_NAME."
        )

    connection = mysql.connector.connect(
        host=config.DB_HOST,
        user=config.DB_USER,
        password=config.DB_PASSWORD,
        database=config.DB_NAME,
    )

    cursor = connection.cursor()

    gene_ids = {}

    for gene in sorted(TARGET_GENES):
        cursor.execute(
            """
            INSERT INTO clinvar_genes (gene_symbol)
            VALUES (%s)
            ON DUPLICATE KEY UPDATE
                gene_symbol = VALUES(gene_symbol)
            """,
            (gene,)
        )

        cursor.execute(
            """
            SELECT gene_id
            FROM clinvar_genes
            WHERE gene_symbol = %s
            """,
            (gene,)
        )

        gene_ids[gene] = cursor.fetchone()[0]

    loaded_variants = 0
    loaded_gene_links = 0
    loaded_condition_links = 0

    with INPUT_FILE.open(
        encoding="utf-8",
        newline=""
    ) as handle:

        reader = csv.DictReader(
            handle,
            delimiter="\t"
        )

        for row in reader:

            clinvar_id = clean_int(row["VariationID"])

            if clinvar_id is None:
                continue

            review_status = clean(row["ReviewStatus"])

            cursor.execute(
                """
                INSERT INTO clinvar_variants (
                    clinvar_variation_id,
                    allele_id,
                    variant_name,
                    hgvs,
                    rsid,
                    variant_type,
                    assembly,
                    chromosome,
                    start_position,
                    end_position,
                    reference_allele,
                    alternate_allele,
                    clinical_significance,
                    review_status,
                    review_stars,
                    last_evaluated
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s
                )
                ON DUPLICATE KEY UPDATE
                    allele_id = VALUES(allele_id),
                    variant_name = VALUES(variant_name),
                    hgvs = VALUES(hgvs),
                    rsid = VALUES(rsid),
                    variant_type = VALUES(variant_type),
                    chromosome = VALUES(chromosome),
                    start_position = VALUES(start_position),
                    end_position = VALUES(end_position),
                    reference_allele = VALUES(reference_allele),
                    alternate_allele = VALUES(alternate_allele),
                    clinical_significance =
                        VALUES(clinical_significance),
                    review_status = VALUES(review_status),
                    review_stars = VALUES(review_stars),
                    last_evaluated = VALUES(last_evaluated)
                """,
                (
                    clinvar_id,
                    clean_int(row["AlleleID"]),
                    clean(row["Name"]),
                    clean(row["Name"]),
                    normalize_rsid(row["RS# (dbSNP)"]),
                    clean(row["Type"]),
                    clean(row["Assembly"]),
                    clean(row["Chromosome"]),
                    clean_int(row["Start"]),
                    clean_int(row["Stop"]),
                    (
                        clean(row["ReferenceAlleleVCF"])
                        or clean(row["ReferenceAllele"])
                    ),
                    (
                        clean(row["AlternateAlleleVCF"])
                        or clean(row["AlternateAllele"])
                    ),
                    clean(row["ClinicalSignificance"]),
                    review_status,
                    review_stars(review_status),
                    clean(row["LastEvaluated"]),
                )
            )

            cursor.execute(
                """
                SELECT variant_id
                FROM clinvar_variants
                WHERE clinvar_variation_id = %s
                """,
                (clinvar_id,)
            )

            variant_id = cursor.fetchone()[0]

            loaded_variants += 1

            for gene in extract_target_genes(
                row["GeneSymbol"]
            ):
                cursor.execute(
                    """
                    INSERT IGNORE INTO clinvar_variant_genes (
                        variant_id,
                        gene_id
                    )
                    VALUES (%s, %s)
                    """,
                    (
                        variant_id,
                        gene_ids[gene]
                    )
                )

                loaded_gene_links += cursor.rowcount

            conditions = split_conditions(
                row["PhenotypeList"],
                row["PhenotypeIDS"]
            )

            for condition_name, condition_identifier in conditions:

                cursor.execute(
                    """
                    SELECT condition_id
                    FROM clinvar_conditions
                    WHERE condition_name = %s
                    AND (
                        condition_identifier = %s
                        OR (
                            condition_identifier IS NULL
                            AND %s IS NULL
                        )
                    )
                    LIMIT 1
                    """,
                    (
                        condition_name,
                        condition_identifier,
                        condition_identifier,
                    )
                )

                result = cursor.fetchone()

                if result:
                    condition_id = result[0]

                else:
                    cursor.execute(
                        """
                        INSERT INTO clinvar_conditions (
                            condition_name,
                            condition_identifier
                        )
                        VALUES (%s, %s)
                        """,
                        (
                            condition_name,
                            condition_identifier,
                        )
                    )

                    condition_id = cursor.lastrowid

                cursor.execute(
                    """
                    INSERT IGNORE INTO clinvar_variant_conditions (
                        variant_id,
                        condition_id
                    )
                    VALUES (%s, %s)
                    """,
                    (
                        variant_id,
                        condition_id
                    )
                )

                loaded_condition_links += cursor.rowcount

            if loaded_variants % 1000 == 0:
                connection.commit()
                print(
                    f"Loaded {loaded_variants:,} variants..."
                )

    connection.commit()

    cursor.close()
    connection.close()

    print()
    print("Database load complete.")
    print(f"Variants processed: {loaded_variants:,}")
    print(f"Gene links added: {loaded_gene_links:,}")
    print(
        f"Variant-condition links added: "
        f"{loaded_condition_links:,}"
    )


def main():
    parser = argparse.ArgumentParser(
        description="Load filtered ClinVar data into MySQL."
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and summarize the filtered data without MySQL."
    )

    args = parser.parse_args()

    if args.dry_run:
        dry_run()
    else:
        load_database()


if __name__ == "__main__":
    main()
