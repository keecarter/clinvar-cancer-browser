"""Run offline with python3 -m unittest discover -s tests."""
from pathlib import Path
import runpy
import sqlite3
import sys
import unittest

CGI = Path(__file__).resolve().parents[1] / "cgi-bin"
sys.path.insert(0, str(CGI))
from common import render, url

search_filter = runpy.run_path(str(CGI / "search.cgi"))["search_filter"]
position_plot = runpy.run_path(str(CGI / "browse.cgi"))["position_plot"]


class SearchTests(unittest.TestCase):
    def setUp(self):
        # Only the condition predicate needs a database in these unit tests.
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.create_function("LOCATE", 2, lambda part, text: text.find(part) + 1)
        self.db.executescript("""
            CREATE TABLE clinvar_variants (variant_id INTEGER, variant_name TEXT, hgvs TEXT);
            CREATE TABLE clinvar_variant_conditions (variant_id INTEGER, condition_id INTEGER);
            CREATE TABLE clinvar_conditions (condition_id INTEGER, condition_name TEXT);
            INSERT INTO clinvar_variants VALUES (1, 'a', 'c.190T>G'), (2, 'b', ''), (3, 'c', '');
            INSERT INTO clinvar_conditions VALUES (1, 'Familial cancer of breast'),
                (2, 'Breast-ovarian cancer, familial'), (3, 'Breast disorder'),
                (4, 'Other cancer'), (5, 'Breast cancer');
            INSERT INTO clinvar_variant_conditions VALUES (1,1), (2,2), (3,3), (3,4), (2,5);
        """)

    def match(self, term):
        where, args = search_filter(term)
        sql = "SELECT variant_id FROM clinvar_variants v WHERE " + where + " ORDER BY variant_id"
        return [row[0] for row in self.db.execute(sql.replace("%s", "?"), args)]

    def test_all_terms_must_appear_in_one_condition(self):
        self.assertEqual(self.match("breast cancer"), [1, 2])
        self.assertEqual(self.match("CANCER  breast"), [1, 2])
        self.assertEqual(self.match("breast"), [1, 2, 3])

    def test_literal_hgvs_and_punctuation(self):
        self.assertEqual(self.match("190T>G"), [1])
        self.assertEqual(self.match("%"), [])
        self.assertEqual(self.match("_"), [])

    def test_exact_identifiers(self):
        for term, value in [("17660", 17660), ("VCV000017660.1", 17660),
                            ("RS80357064", "rs80357064"), ("brca1", "BRCA1")]:
            clause, args = search_filter(term)
            self.assertEqual(args, [value])
            self.assertNotIn("LOCATE", clause)


class TemplateTests(unittest.TestCase):
    def test_html_and_urls_are_escaped(self):
        html = render("search.html", "Search", term='A & "B" <C>', result=None)
        self.assertIn("A &amp; &#34;B&#34; &lt;C&gt;", html)
        self.assertEqual(url("search.cgi", q="c.190T>G"), "search.cgi?q=c.190T%3EG")

    def test_histogram_and_legend(self):
        class Cursor:
            def execute(self, sql, args):
                self.bounds = "MIN(" in sql

            def fetchall(self):
                if self.bounds:
                    return [dict(chrom="17", lo=100, hi=399, n=4)]
                return [dict(bin_no=1, label="A & B", n=3), dict(bin_no=1, label="C", n=1)]

        plot = position_plot(Cursor(), "BRCA1", "", [], "", [])
        self.assertEqual(plot["plotted"], 4)
        self.assertEqual(sum(s["height"] for s in plot["segments"]), 160)
        html = render("position_plot.html", "Plot", plot=plot, result={"total": 4})
        self.assertEqual(html.count('<rect '), 2)
        self.assertIn("chr17:110–119 | A &amp; B: 3 variants", html)

    def test_no_gene_selected(self):
        plot = position_plot(None, "", "", [], "", [])
        html = render("position_plot.html", "Plot", plot=plot)
        self.assertIn("Select a single gene", html)
        self.assertNotIn("<svg", html)


if __name__ == "__main__":
    unittest.main()
