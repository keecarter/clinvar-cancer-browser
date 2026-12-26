"""Shared HTML and database helpers for the ClinVar CGI pages."""
import importlib.util
import os
import sys
from collections import defaultdict
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from urllib.parse import parse_qs, urlencode

ROOT = Path(__file__).resolve().parent.parent
GENES = ("BRCA1", "BRCA2", "TP53", "PALB2", "ATM")


PAGE_SIZE = 50
TEMPLATES = Environment(
    loader=FileSystemLoader(ROOT / "templates"),
    autoescape=True,
    undefined=StrictUndefined,
    trim_blocks=True,
    lstrip_blocks=True,
)


def render(name, title, **values):
    return TEMPLATES.get_template(name).render(title=title, **values)


def respond(page, status="200 OK"):
    sys.stdout.write(f"Status: {status}\r\nContent-Type: text/html; charset=utf-8\r\n\r\n{page}")


def error(status, title, message, target, link):
    respond(render("error.html", title, message=message, target=target, link=link), status)


def page_number(query):
    try:
        return max(1, min(100000, int(query.get("page", "1"))))
    except ValueError:
        raise ValueError("Enter a whole number for the page.") from None


def fetch(cursor, sql, args=()):
    cursor.execute(sql, tuple(args))
    return cursor.fetchall()


def results(cursor, where, args, page, path, params):
    """Fetch one page of distinct variants, then batch-load its associations."""
    total = fetch(cursor, f"SELECT COUNT(*) AS n FROM clinvar_variants v{where}", args)[0]["n"]
    pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
    page = min(max(page, 1), pages)
    offset = (page - 1) * PAGE_SIZE
    rows = fetch(cursor, f"""SELECT v.variant_id, v.clinvar_variation_id, v.variant_name,
        v.rsid, v.chromosome, v.start_position, v.end_position, v.variant_type,
        v.clinical_significance, v.review_stars FROM clinvar_variants v{where}
        ORDER BY v.clinvar_variation_id LIMIT %s OFFSET %s""", [*args, PAGE_SIZE, offset])
    genes, conditions = defaultdict(list), defaultdict(list)
    if rows:
        ids = [row["variant_id"] for row in rows]
        slots = ", ".join(["%s"] * len(ids))
        for item in fetch(cursor, f"""SELECT vg.variant_id, g.gene_symbol
                FROM clinvar_variant_genes vg JOIN clinvar_genes g ON g.gene_id = vg.gene_id
                WHERE vg.variant_id IN ({slots}) ORDER BY g.gene_symbol""", ids):
            genes[item["variant_id"]].append(item["gene_symbol"])
        for item in fetch(cursor, f"""SELECT DISTINCT vc.variant_id, c.condition_name
                FROM clinvar_variant_conditions vc JOIN clinvar_conditions c ON c.condition_id = vc.condition_id
                WHERE vc.variant_id IN ({slots}) ORDER BY c.condition_name""", ids):
            conditions[item["variant_id"]].append(item["condition_name"])
        for row in rows:
            row["genes"] = genes[row["variant_id"]]
            row["conditions"] = conditions[row["variant_id"]]
    return dict(rows=rows, total=total, page=page, pages=pages, offset=offset, limit=PAGE_SIZE,
                previous=url(path, **params, page=page - 1) if page > 1 else None,
                next=url(path, **params, page=page + 1) if page < pages else None)


def parameters():
    raw = os.environ.get("QUERY_STRING", "")
    if len(raw) > 4096:
        raise ValueError("Search query is too long.")
    return {key: vals[0] for key, vals in parse_qs(raw, keep_blank_values=True, max_num_fields=20).items()}


def url(path, **params):
    query = urlencode({key: val for key, val in params.items() if val not in (None, "")})
    return path + ("?" + query if query else "")


TEMPLATES.globals["url"] = url
TEMPLATES.filters["countfmt"] = lambda number: f"{number:,}"
TEMPLATES.filters["known"] = lambda value: "Unknown" if value is None or value == "" else value


def connect():
    # Credentials stay outside the publicly served project directory.
    config_path = Path(os.environ.get("CLINVAR_CONFIG", str(Path.home() / ".clinvar" / "config.py"))).expanduser()
    if not config_path.is_file():
        raise RuntimeError("Database configuration file is missing.")
    spec = importlib.util.spec_from_file_location("clinvar_config", config_path)
    config = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(config)
    import mysql.connector
    return mysql.connector.connect(host=config.DB_HOST, user=config.DB_USER,
                                   password=config.DB_PASSWORD, database=config.DB_NAME,
                                   connection_timeout=10)
