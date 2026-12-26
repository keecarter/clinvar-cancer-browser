#!/usr/bin/env python3
"""Search by identifier, variant notation or words within one condition name."""
from contextlib import closing
import re
import traceback

from common import GENES, connect, error, page_number, parameters, render, respond, results


def search_filter(term):
    identifier = re.fullmatch(r'(?:VCV)?([0-9]{1,18})(?:\.[0-9]+)?', term, re.I)
    if identifier:
        return 'v.clinvar_variation_id = %s', [int(identifier.group(1))]
    if re.fullmatch(r'rs[0-9]+', term, re.I):
        return 'LOWER(v.rsid) = %s', [term.lower()]
    if term.upper() in GENES:
        return """EXISTS (SELECT 1 FROM clinvar_variant_genes vg
            JOIN clinvar_genes g ON g.gene_id = vg.gene_id
            WHERE vg.variant_id = v.variant_id AND g.gene_symbol = %s)""", [term.upper()]

    # Keep variant names and HGVS literal. All condition terms must match a
    # single label, so a variant with two unrelated labels cannot qualify.
    words = list(dict.fromkeys(term.lower().split()))
    if not words:
        raise ValueError("Enter a search term.")
    predicates = " AND ".join(["LOCATE(%s, LOWER(c.condition_name)) > 0"] * len(words))
    where = f"""(LOCATE(LOWER(%s), LOWER(v.variant_name)) > 0
        OR LOCATE(LOWER(%s), LOWER(v.hgvs)) > 0
        OR EXISTS (SELECT 1 FROM clinvar_variant_conditions vc
            JOIN clinvar_conditions c ON c.condition_id = vc.condition_id
            WHERE vc.variant_id = v.variant_id AND {predicates}))"""
    return where, [term, term, *words]


def search(cursor, term, page):
    where, args = search_filter(term)
    return results(cursor, " WHERE " + where, args, page, "search.cgi", {"q": term})


def main():
    try:
        query = parameters()
        term = query.get("q", "").strip()
        if len(term) > 200:
            raise ValueError("Enter a search term of 200 characters or fewer.")
        page = page_number(query)
        result = None
        if term:
            with closing(connect()) as connection:
                with closing(connection.cursor(dictionary=True)) as cursor:
                    result = search(cursor, term, page)
        respond(render("search.html", "Search Variants", term=term, result=result))
    except ValueError as exc:
        error("400 Bad Request", "Invalid search", str(exc), "search.cgi", "Return to search")
    except Exception:
        traceback.print_exc()
        error("503 Service Unavailable", "Database unavailable",
              "Unable to retrieve variants at this time.", "search.cgi", "Return to search")


if __name__ == "__main__":
    main()
