import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from figure_corpus import db_open, make_queries, harvest, parse_figures, export, restore, eligible, canonical_doi, merge_pubmed, partition_query, summary, pubmed_inventory


JOURNAL = {"journal": "Test journal", "issn": "1234-567X", "scheme": "CAS", "edition": 2025,
           "scope": "large_category", "rank": 2, "top": True, "verified": True,
           "source_url": "https://example.org/2025-cas-evidence"}


class CorpusTests(unittest.TestCase):
    def test_visual_lessons_have_eligible_sources_and_asset_identity(self):
        root=Path(__file__).resolve().parents[1]/'references'
        policy=json.loads((root/'journal-policy.json').read_text())
        allowed={r['journal'] for r in policy['journals'] if eligible(r)}
        cards=json.loads((root/'figure-lessons.json').read_text())
        identities=[]
        for card in cards:
            self.assertIn(card['journal'],allowed)
            self.assertEqual(card['status'],'visually_reviewed')
            self.assertEqual(len(card['sha256']),64)
            self.assertTrue(card['url'].startswith('https://'))
            self.assertTrue(card['learn'] and card['avoid'] and card['review_scope'])
            identities.append((card['doi'],card['figure']))
        self.assertEqual(len(set(identities)),len(identities))

    def test_pubmed_cap_splits_dates_and_archive_omits_keywords(self):
        from urllib.parse import parse_qs, urlparse
        class Client:
            def __init__(self): self.queries=[]
            def get(self, url):
                self.queries.append(parse_qs(urlparse(url).query)['term'][0])
                ids = [] if len(self.queries)==1 else [str(len(self.queries))]
                return json.dumps({'esearchresult': {'count': '10001' if not ids else '1', 'idlist': ids}}).encode()
        with tempfile.TemporaryDirectory() as tmp:
            db=db_open(Path(tmp)/'db.sqlite');client=Client()
            pubmed_inventory(db,[{**JOURNAL,'full_archive':True}], '2026-12-02',client,full_archive=True)
            self.assertEqual(len(client.queries),3)
            self.assertTrue(all('[Title/Abstract]' not in q for q in client.queries))
            self.assertEqual(db.execute('SELECT count(*) FROM pubmed_ids').fetchone()[0],2)
            self.assertEqual(db.execute('SELECT sum(complete) FROM pubmed_queries').fetchone()[0],2)

    def test_gate_and_unbounded_lower_year(self):
        self.assertTrue(eligible(JOURNAL))
        self.assertFalse(eligible({**JOURNAL, "top": False}))
        self.assertFalse(eligible({**JOURNAL, "verified": False}))
        self.assertFalse(eligible({**JOURNAL, "source_url": ""}))
        self.assertEqual(make_queries([{**JOURNAL, "top": False}], "2026-12-02"), [])
        self.assertIn("FIRST_PDATE:[* TO 2026-12-02]", make_queries([JOURNAL], "2026-12-02")[0][1])

    def test_short_pages_do_not_truncate_and_resume_is_idempotent(self):
        record = {"source": "MED", "id": "1", "pmid": "1", "doi": "HTTPS://DOI.ORG/10.1234/TEST",
                  "journalIssn": "1234-567X;", "title": "segmentation", "isOpenAccess": "Y"}
        pages = [
            {"hitCount": 2, "nextCursorMark": "cursor-2", "resultList": {"result": [record]}},
            {"hitCount": 2, "nextCursorMark": "cursor-3", "resultList": {"result": [{**record, "id": "2", "pmid": "2"}]}},
            {"hitCount": 2, "nextCursorMark": "cursor-3", "resultList": {"result": []}}]
        class Client:
            def get(self, url):
                return json.dumps(pages.pop(0)).encode()
        with tempfile.TemporaryDirectory() as tmp:
            db = db_open(Path(tmp) / "db.sqlite")
            harvest(db, [JOURNAL], "2026-12-02", Client())
            self.assertEqual(db.execute("SELECT count(*) FROM articles").fetchone()[0], 2)
            self.assertEqual(db.execute("SELECT complete FROM queries").fetchone()[0], 1)
            harvest(db, [JOURNAL], "2026-12-02", Client())
            self.assertEqual(db.execute("SELECT count(*) FROM articles").fetchone()[0], 2)
            self.assertEqual(db.execute("SELECT doi FROM articles LIMIT 1").fetchone()[0], "10.1234/test")
            policy = Path(tmp) / "policy.json";policy.write_text("{}")
            directory = Path(tmp) / "snapshot"
            export(db, directory, policy, "2026-12-02")
            resumed = db_open(Path(tmp) / "restored.sqlite")
            restore(resumed, directory)
            self.assertEqual(resumed.execute("SELECT count(*) FROM articles").fetchone()[0], 2)
            self.assertEqual(resumed.execute("SELECT complete FROM queries").fetchone()[0], 1)
            self.assertEqual(summary(resumed)['queries'][0]['unique_records'], 2)

    def test_jats_inventory_is_not_visual_review(self):
        xml = b'''<article xmlns:xlink="http://www.w3.org/1999/xlink"><front><permissions>
        <license xlink:href="https://creativecommons.org/licenses/by/4.0/">CC BY</license>
        </permissions></front><body><fig id="f1"><label>Fig. 1</label><caption>
        <p>Dose-volume curves and image segmentation.</p></caption><graphic xlink:href="figure1.png"/>
        </fig></body></article>'''
        license_record, figures = parse_figures(xml)
        self.assertIn("creativecommons.org", license_record)
        self.assertIn("dose_dvh", figures[0]["tags"])
        self.assertIn("segmentation", figures[0]["tags"])
        self.assertEqual(figures[0]["graphic_hrefs"], ["figure1.png"])
        self.assertNotIn("visual_status", figures[0])

    def test_internal_entities_are_not_expanded(self):
        with self.assertRaisesRegex(ValueError, "entities"):
            parse_figures(b'<!DOCTYPE x [<!ENTITY secret SYSTEM "file:///etc/passwd">]><article/>')

    def test_pmc_presence_does_not_invent_open_access(self):
        class Client:
            def get(self, url, data=None):
                assert data is not None
                return json.dumps({"result": {"uids": ["7"], "7": {"title": "A study", "issn": "1234-567X",
                    "pubdate": "2025 Jan", "fulljournalname": "Test journal", "pubtype": ["Journal Article"],
                    "articleids": [{"idtype": "pmc", "value": "PMC7"}, {"idtype": "doi", "value": "10.1/test"}]}}}).encode()
        with tempfile.TemporaryDirectory() as tmp:
            db = db_open(Path(tmp) / "db.sqlite")
            db.execute("INSERT INTO pubmed_ids VALUES('7','q')");db.commit()
            merge_pubmed(db, [JOURNAL], Client())
            row = db.execute("SELECT pmcid,open_access,journal_verified FROM articles").fetchone()
            self.assertEqual(row["pmcid"], "PMC7")
            self.assertIsNone(row["open_access"])
            self.assertEqual(row["journal_verified"], 1)

    def test_caption_inventory_never_marks_a_visual_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = db_open(Path(tmp) / "db.sqlite")
            db.execute("INSERT INTO figures(source_key,figure_id) VALUES('MED:1','f1')")
            row = db.execute("SELECT visual_status,image_status FROM figures").fetchone()
            self.assertEqual(tuple(row), ("not_reviewed", "not_retrieved"))

    def test_date_partition_parent_requires_all_children(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = db_open(Path(tmp) / "db.sqlite")
            qid, query = make_queries([JOURNAL], "2026-12-02")[0]
            db.execute("INSERT INTO queries(query_id,query) VALUES(?,?)",(qid,query));db.commit()
            children = partition_query(db,qid,"2026-12-02")
            self.assertEqual(len(children),5)
            self.assertIn('FIRST_PDATE:[* TO 1999-12-31]',db.execute('SELECT query FROM queries WHERE query_id=?',(children[0],)).fetchone()[0])
            self.assertIn('FIRST_PDATE:[2023-01-01 TO 2026-12-02]',db.execute('SELECT query FROM queries WHERE query_id=?',(children[-1],)).fetchone()[0])
            db.execute('UPDATE queries SET complete=1 WHERE query_id=?',(children[0],));db.commit()
            summary(db)
            self.assertEqual(db.execute('SELECT complete FROM queries WHERE query_id=?',(qid,)).fetchone()[0],0)
            db.executemany('UPDATE queries SET complete=1 WHERE query_id=?',[(x,) for x in children]);db.commit()
            summary(db)
            self.assertEqual(tuple(db.execute('SELECT complete,completion_method FROM queries WHERE query_id=?',(qid,)).fetchone()),(1,'date_partitions'))


if __name__ == "__main__":
    unittest.main()
