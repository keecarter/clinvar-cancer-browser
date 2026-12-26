#!/usr/bin/env python3
"""Display one variant and all its locally stored condition associations."""
from contextlib import closing
import re
import traceback
from common import connect, error, parameters, render, respond


def details(cursor, vid):
    cursor.execute('SELECT * FROM clinvar_variants WHERE clinvar_variation_id = %s', (vid,))
    row = cursor.fetchone()
    if row is None:
        return None
    cursor.execute('''SELECT g.gene_symbol FROM clinvar_variant_genes vg JOIN clinvar_genes g
        ON g.gene_id = vg.gene_id WHERE vg.variant_id = %s ORDER BY g.gene_symbol''', (row['variant_id'],))
    genes = cursor.fetchall()
    cursor.execute('''SELECT c.condition_name, c.condition_identifier FROM clinvar_variant_conditions vc
        JOIN clinvar_conditions c ON c.condition_id = vc.condition_id WHERE vc.variant_id = %s
        ORDER BY c.condition_name, c.condition_identifier''', (row['variant_id'],))
    conditions = cursor.fetchall()
    return dict(variant=row, genes=genes, conditions=conditions,
                conflict="conflict" in (row["clinical_significance"] or "").lower())


def main():
    try:
        raw = parameters().get('id', '')
        if not re.fullmatch(r'[0-9]{1,18}', raw) or int(raw) == 0:
            raise ValueError('Provide a valid positive ClinVar Variation ID.')
        with closing(connect()) as connection:
            with closing(connection.cursor(dictionary=True)) as cursor:
                data = details(cursor, int(raw))
        if data is None:
            error("404 Not Found", "Variant not found", "This variant is outside the local dataset.",
                  "search.cgi", "Search variants")
        else:
            respond(render("variant.html", "Variant Details", **data))
    except ValueError as exc:
        error("400 Bad Request", "Invalid variant ID", str(exc), "search.cgi", "Search variants")
    except Exception:
        traceback.print_exc()
        error("503 Service Unavailable", "Database unavailable",
              "Unable to retrieve variant details at this time.", "search.cgi", "Search variants")


if __name__ == "__main__":
    main()
