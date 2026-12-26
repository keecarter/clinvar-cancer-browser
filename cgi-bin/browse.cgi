#!/usr/bin/env python3
"""Browse ClinVar variants using parameterized MySQL queries."""
from collections import defaultdict
from contextlib import closing
import traceback
from common import GENES, connect, error, fetch, page_number, parameters, render, respond, results, url

SIGNIFICANCE = "COALESCE(NULLIF(v.clinical_significance, ''), 'Unknown')"
REVIEW_STATUS = "COALESCE(NULLIF(v.review_status, ''), 'Unknown')"
VARIANT_TYPE = "COALESCE(NULLIF(v.variant_type, ''), 'Unknown')"


def browse(cursor, query):
    gene = query.get("gene", "").upper().strip()
    significance = query.get("significance", "")
    variant_type = query.get("type", "")
    stars = query.get("stars", "")
    review = query.get("review", "")
    if gene and gene not in GENES:
        raise ValueError("Select one of the five supported genes.")
    if stars not in ("", "0", "1", "2", "3", "4"):
        raise ValueError("Review stars must be between 0 and 4.")
    if len(significance) > 255 or len(variant_type) > 100 or len(review) > 255:
        raise ValueError("Filter value is too long.")
    page = page_number(query)

    base = []
    args = []
    if gene:
        base.append("EXISTS (SELECT 1 FROM clinvar_variant_genes vg JOIN clinvar_genes g ON g.gene_id = vg.gene_id WHERE vg.variant_id = v.variant_id AND g.gene_symbol = %s)")
        args.append(gene)
    base_where = " WHERE " + " AND ".join(base) if base else ""
    summary = fetch(cursor, f"SELECT {SIGNIFICANCE} AS label, COUNT(*) AS n FROM clinvar_variants v{base_where} GROUP BY {SIGNIFICANCE} ORDER BY n DESC, label", args)
    types = fetch(cursor, f"SELECT DISTINCT {VARIANT_TYPE} AS label FROM clinvar_variants v{base_where} ORDER BY label", args)
    reviews = fetch(cursor, f"SELECT DISTINCT {REVIEW_STATUS} AS label FROM clinvar_variants v{base_where} ORDER BY label", args)
    # Summary is deliberately based on gene only, before other filters.
    gene_total = sum(row['n'] for row in summary)
    filters = list(base)
    filtered_args = list(args)
    if significance:
        filters.append(SIGNIFICANCE + " = %s")
        filtered_args.append(significance)
    if variant_type:
        filters.append(VARIANT_TYPE + " = %s")
        filtered_args.append(variant_type)
    if stars != "":
        filters.append("v.review_stars = %s")
        filtered_args.append(int(stars))
    if review:
        filters.append(REVIEW_STATUS + " = %s")
        filtered_args.append(review)
    where = " WHERE " + " AND ".join(filters) if filters else ""
    params = dict(gene=gene, significance=significance, type=variant_type, stars=stars, review=review)
    result = results(cursor, where, filtered_args, page, "browse.cgi", params)
    for item in summary:
        item["percent"] = 100 * item["n"] / gene_total if gene_total else 0
        item["link"] = url("browse.cgi", **{**params, "significance": item["label"]})
    return dict(filters=params, genes=GENES, summary=summary, gene_total=gene_total,
                types=types, reviews=reviews, result=result,
                plot=position_plot(cursor, gene, base_where, args, where, filtered_args))


def position_plot(cursor, gene, base_where, args, where, filtered_args):
    """Stacked counts of variant starts in 30 fixed-width genomic bins."""
    if not gene:
        return {"message": "Select a single gene to view its genomic position distribution."}
    valid = "v.chromosome IS NOT NULL AND v.chromosome <> '' AND v.start_position > 0"
    base_valid = base_where + (" AND " if base_where else " WHERE ") + valid
    bounds = fetch(cursor, "SELECT v.chromosome AS chrom, MIN(v.start_position) AS lo, "
                   "MAX(v.start_position) AS hi, COUNT(*) AS n FROM clinvar_variants v" +
                   base_valid + " GROUP BY v.chromosome ORDER BY n DESC, chrom", args)
    if not bounds:
        return {"message": "No usable genomic positions are available for this gene."}
    chrom, lo, hi = bounds[0]['chrom'], int(bounds[0]['lo']), int(bounds[0]['hi'])
    width = max(1, (hi - lo + 30) // 30)
    filtered_valid = where + (" AND " if where else " WHERE ") + valid + " AND v.chromosome = %s"
    bins = fetch(cursor, f"SELECT ((v.start_position - %s) DIV %s) AS bin_no, "
                 f"{SIGNIFICANCE} AS label, COUNT(*) AS n FROM clinvar_variants v{filtered_valid} "
                 "GROUP BY bin_no, label ORDER BY bin_no, label", [lo, width] + filtered_args + [chrom])
    bin_count = (hi-lo)//width + 1
    step = 680 / bin_count
    counts = defaultdict(dict)
    for row in bins:
        counts[int(row['bin_no'])][row['label']] = int(row['n'])
    plotted = sum(sum(v.values()) for v in counts.values())
    if not plotted:
        return {"message": "No matching variants have usable positions on the plotted chromosome."}
    peak = max(sum(v.values()) for v in counts.values())
    labels = sorted({label for values in counts.values() for label in values})
    colors = {
        'Pathogenic': '#b04448',
        'Likely pathogenic': '#d97706',
        'Pathogenic/Likely pathogenic': '#943b65',
        'Benign': '#237c68',
        'Likely benign': '#5d782d',
        'Benign/Likely benign': '#226f91',
        'Uncertain significance': '#526476',
        'Conflicting classifications of pathogenicity': '#7551a1',
        'Unknown': '#777777',
        'not provided': '#a8a8a8',
        'VUS-high': '#a25228',
        'no classification for the single variant': '#4b58ac',
        'no classifications from unflagged records': '#007c88'
    }
    colors = {label: colors.get(label, '#999999') for label in labels}
    ticks = [{"y": 190 - tick * 40, "value": round(peak * tick / 4)} for tick in range(5)]
    segments = []
    for i, values in sorted(counts.items()):
        bottom = 190.0
        start = lo + i * width
        end = min(hi, start + width - 1)
        for label in labels:
            n = values.get(label, 0)
            if not n:
                continue
            height = 160 * n / peak
            bottom -= height
            segments.append(dict(start=start, end=end, label=label, count=n,
                                 x=round(59 + i * step, 2), y=round(bottom, 3),
                                 width=round(step * 0.88, 2), height=round(height, 3)))
    return dict(chrom=chrom, lo=lo, axis_end=lo + bin_count * width - 1, width=width,
                plotted=plotted, ticks=ticks, segments=segments, colors=colors)


def main():
    try:
        query = parameters()
        with closing(connect()) as connection:
            with closing(connection.cursor(dictionary=True)) as cursor:
                data = browse(cursor, query)
        respond(render("browse.html", "Browse Variants", **data))
    except ValueError as exc:
        error("400 Bad Request", "Invalid filter", str(exc), "browse.cgi", "Return to browsing")
    except Exception:
        traceback.print_exc()
        error("503 Service Unavailable", "Database unavailable",
              "Unable to retrieve variants at this time.", "../index.html", "Return home")


if __name__ == "__main__":
    main()
