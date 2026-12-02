#!/usr/bin/env python3
"""Resumable Europe PMC discovery and licensed JATS figure inventory.

Metadata enumeration is not visual review. Raw XML stays in an ignored local cache.
Public exports contain bibliographic facts, figure locators and heuristic tags, not
full captions, copyrighted article text, or third-party figure images.
"""
from __future__ import annotations
import argparse
import csv
from datetime import datetime, timezone, date, timedelta
from zoneinfo import ZoneInfo
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import sqlite3
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

BASE = "https://www.ebi.ac.uk/europepmc/webservices/rest/"
TERMS = ["radiotherap*", '"radiation therapy"', '"radiation oncology"', "brachytherap*",
         "radiosurg*", "dosimetr*", '"dose volume"', '"treatment planning"',
         '"proton therapy"', '"medical imaging"', "imaging", "tomograph*",
         '"magnetic resonance"', '"positron emission"', "ultrasonograph*",
         "radiomics", '"image segmentation"', '"image reconstruction"',
         '"image registration"', '"X-ray"', "mammograph*", '"computed tomography"']
TAGS = {
    "dose_dvh": r"dose.volume|\bDVH\b|isodose|dosimetr|dose distribution",
    "segmentation": r"segment|delineat|contour|\bdice\b|hausdorff",
    "image_reconstruction": r"reconstruct|denois|super.resolution|artifact|artefact",
    "image_plate": r"\bCT\b|\bMRI?\b|tomograph|ultrasound|microscop|image|scan",
    "roc_pr": r"\bROC\b|receiver.operating|precision.recall|\bAUC\b",
    "calibration": r"calibrat|reliability diagram|Brier",
    "survival": r"Kaplan.Meier|survival|cumulative incidence|competing risk",
    "effect_interval": r"forest plot|confidence interval|odds ratio|hazard ratio",
    "agreement": r"Bland.Altman|agreement|concordance|identity line",
    "workflow": r"workflow|flowchart|flow diagram|pipeline|architecture|schematic",
    "distribution": r"box.plot|violin|distribution|histogram|interquartile",
    "heatmap": r"heat.map|confusion matrix|correlation matrix",
    "external_validation": r"external|multi.center|multi.centre|independent cohort",
}


def now():
    return datetime.now(timezone.utc).isoformat()


def eligible(r):
    return (r.get("scheme") == "CAS" and r.get("edition") == 2025
            and bool(r.get('source_url'))
            and r.get("scope") == "large_category" and r.get("verified") is True
            and (r.get("rank") == 1 or (r.get("rank") == 2 and r.get("top") is True)))


def topic_tags(text):
    return [tag for tag, pattern in TAGS.items() if re.search(pattern, text, re.I)]


def canonical_doi(value):
    value = (value or "").strip().lower()
    return re.sub(r"^https?://(?:dx\.)?doi\.org/", "", value)


def db_open(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=60)
    db.row_factory = sqlite3.Row
    db.executescript("""
      PRAGMA journal_mode=WAL;
      CREATE TABLE IF NOT EXISTS queries (
        query_id TEXT PRIMARY KEY, query TEXT, expected INTEGER, cursor TEXT DEFAULT '*',
        received INTEGER DEFAULT 0, pages INTEGER DEFAULT 0, complete INTEGER DEFAULT 0,
        last_error TEXT, updated TEXT);
      CREATE TABLE IF NOT EXISTS articles (
        source_key TEXT PRIMARY KEY, pmid TEXT, doi TEXT, pmcid TEXT, title TEXT,
        journal TEXT, issns TEXT, year TEXT, published TEXT, pubtype TEXT,
        open_access INTEGER, journal_verified INTEGER, metadata_json TEXT,
        xml_status TEXT DEFAULT 'not_requested', license TEXT, figure_count INTEGER DEFAULT 0,
        visual_status TEXT DEFAULT 'not_reviewed', retrieved TEXT);
      CREATE INDEX IF NOT EXISTS article_doi ON articles(doi);
      CREATE TABLE IF NOT EXISTS query_membership (
        query_id TEXT, source_key TEXT, PRIMARY KEY(query_id,source_key));
      CREATE TABLE IF NOT EXISTS figures (
        source_key TEXT, figure_id TEXT, label TEXT, graphic_hrefs TEXT,
        caption_chars INTEGER, caption_sha256 TEXT, tags TEXT, source_url TEXT,
        image_status TEXT DEFAULT 'not_retrieved', visual_status TEXT DEFAULT 'not_reviewed',
        PRIMARY KEY(source_key,figure_id));
      CREATE TABLE IF NOT EXISTS events (time TEXT, stage TEXT, detail TEXT);
      CREATE TABLE IF NOT EXISTS pubmed_queries (
        query_id TEXT PRIMARY KEY, query TEXT, expected INTEGER, received INTEGER,
        complete INTEGER, error TEXT, updated TEXT);
      CREATE TABLE IF NOT EXISTS pubmed_ids (
        pmid TEXT, query_id TEXT, PRIMARY KEY(pmid,query_id));
      CREATE TABLE IF NOT EXISTS query_partitions (
        parent_id TEXT, child_id TEXT, PRIMARY KEY(parent_id,child_id));
    """)
    if 'completion_method' not in {r[1] for r in db.execute('PRAGMA table_info(queries)')}:
        db.execute("ALTER TABLE queries ADD COLUMN completion_method TEXT DEFAULT 'cursor'")
    return db


class Client:
    def __init__(self, interval=.55):
        self.interval = interval
        self.last = 0.
        self.lock = threading.Lock()

    def get(self, url, data=None):
        # A small bounded backoff; do not evade access restrictions or loop on errors.
        for attempt in range(3):
            with self.lock:
                time.sleep(max(0, self.interval - (time.monotonic() - self.last)))
                self.last = time.monotonic()
            headers = {"User-Agent": "SCI-Figure-Studio/1.1 literature-inventory",
                       "Accept": "application/json, application/xml"}
            if data is not None:
                headers['Content-Type'] = 'application/x-www-form-urlencoded'
            request = urllib.request.Request(url, data=data, headers=headers)
            try:
                with urllib.request.urlopen(request, timeout=45) as response:
                    content = response.read(25_000_001)
                    if len(content) > 25_000_000:
                        raise ValueError("Response exceeds the 25 MB local parser limit.")
                    return content
            except urllib.error.HTTPError as e:
                if e.code not in [429, 500, 502, 503, 504] or attempt == 2:
                    raise
                time.sleep(2 ** (attempt + 1))
            except (urllib.error.URLError, TimeoutError):
                if attempt == 2:
                    raise
                time.sleep(2 ** (attempt + 1))


def make_queries(journals, cutoff, group_size=18):
    rows = [r for r in journals if eligible(r)]
    result = []
    for start in range(0, len(rows), group_size):
        issns = sorted({issn for r in rows[start:start + group_size]
                        for issn in r.get("issns", [r["issn"]])})
        journal_part = " OR ".join("ISSN:" + issn for issn in issns)
        topic_part = " OR ".join("TITLE_ABS:" + term for term in TERMS)
        query = f"SRC:MED AND FIRST_PDATE:[* TO {cutoff}] AND ({journal_part}) AND ({topic_part})"
        result.append((hashlib.sha256(query.encode()).hexdigest()[:16], query))
    return result


def normalize_article(r, accepted_issns):
    issns = re.findall(r"\d{4}-\d{3}[\dXx]", r.get("journalIssn", ""))
    return (f"{r['source']}:{r['id']}", r.get("pmid", r["id"] if r["source"] == "MED" else ""),
            canonical_doi(r.get("doi")), r.get("pmcid", ""), r.get("title", ""),
            r.get("journalTitle", ""), ";".join(issns), r.get("pubYear", ""),
            r.get("firstPublicationDate", ""), r.get("pubType", ""),
            int(r.get("isOpenAccess") == "Y"), int(bool(set(issns) & accepted_issns)),
            json.dumps(r, ensure_ascii=False), now())


def harvest(db, journals, cutoff, client, seconds=0, only_qids=None):
    start_time = time.monotonic()
    accepted_issns = {v for r in journals if eligible(r) for v in r.get("issns", [r["issn"]])}
    ids = []
    query_specs = dict(make_queries(journals, cutoff))
    query_specs.update({r[0]:r[1] for r in db.execute("SELECT q.query_id,q.query FROM queries q JOIN query_partitions p ON p.child_id=q.query_id")})
    for qid, query in query_specs.items():
        if only_qids is not None and qid not in only_qids:
            continue
        ids.append(qid)
        db.execute("INSERT OR IGNORE INTO queries(query_id,query,updated) VALUES(?,?,?)", (qid, query, now()))
    db.commit()
    for qid in ids:
        while True:
            state = db.execute("SELECT * FROM queries WHERE query_id=?", (qid,)).fetchone()
            if state["complete"]:
                break
            if seconds and time.monotonic() - start_time >= seconds:
                return
            url = BASE + "search?" + urllib.parse.urlencode({"query": state["query"], "format": "json",
                "pageSize": 1000, "resultType": "lite", "cursorMark": state["cursor"]})
            try:
                result = json.loads(client.get(url))
                if "hitCount" not in result or "resultList" not in result:
                    raise ValueError("Provider returned an error instead of search results.")
                records = result["resultList"].get("result", [])
                next_cursor = result.get("nextCursorMark")
                # Short pages are not exhaustion: Europe PMC can return <1000 before the last page.
                complete = not records or not next_cursor or next_cursor == state["cursor"]
                with db:
                    for record in records:
                        row = normalize_article(record, accepted_issns)
                        db.execute("""INSERT OR IGNORE INTO articles
                          (source_key,pmid,doi,pmcid,title,journal,issns,year,published,pubtype,
                           open_access,journal_verified,metadata_json,retrieved)
                          VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                          ON CONFLICT(source_key) DO UPDATE SET
                            doi=CASE WHEN excluded.doi!='' THEN excluded.doi ELSE articles.doi END,
                            pmcid=CASE WHEN excluded.pmcid!='' THEN excluded.pmcid ELSE articles.pmcid END,
                            title=excluded.title,journal=excluded.journal,issns=excluded.issns,
                            year=excluded.year,published=excluded.published,pubtype=excluded.pubtype,
                            open_access=excluded.open_access,
                            journal_verified=excluded.journal_verified,
                            metadata_json=excluded.metadata_json,retrieved=excluded.retrieved""", row)
                        db.execute("INSERT OR IGNORE INTO query_membership VALUES(?,?)", (qid, row[0]))
                        for parent in db.execute("SELECT parent_id FROM query_partitions WHERE child_id=?", (qid,)):
                            db.execute("INSERT OR IGNORE INTO query_membership VALUES(?,?)", (parent[0], row[0]))
                    db.execute("""UPDATE queries SET expected=?,cursor=?,received=received+?,pages=pages+1,
                      complete=?,last_error=NULL,updated=? WHERE query_id=?""",
                      (result["hitCount"], next_cursor or state["cursor"], len(records), int(complete), now(), qid))
                print(json.dumps({"stage": "metadata", "query": qid, "expected": result["hitCount"],
                    "received": state["received"] + len(records), "complete": complete}), flush=True)
            except Exception as e:
                with db:
                    db.execute("UPDATE queries SET last_error=?,updated=? WHERE query_id=?", (str(e)[:300], now(), qid))
                print(json.dumps({"stage": "metadata_error", "query": qid, "error": str(e)[:200]}), flush=True)
                break


def node_text(node):
    return " ".join(" ".join(node.itertext()).split()) if node is not None else ""


def parse_figures(xml):
    if b"<!ENTITY" in xml or b"<!DOCTYPE" in xml:
        # JATS commonly carries a DOCTYPE. Strip that declaration; ElementTree
        # does not fetch external DTDs. Internal entities are never accepted.
        if b"<!ENTITY" in xml:
            raise ValueError("XML internal entities are not accepted.")
        xml = re.sub(br"<!DOCTYPE[^>]*>", b"", xml)
    root = ET.fromstring(xml)
    license_node = root.find(".//permissions/license")
    license_text = node_text(license_node)
    license_url = ""
    if license_node is not None:
        for key, value in license_node.attrib.items():
            if key.endswith("href"):
                license_url = value
    license_record = " | ".join(v for v in [license_url, license_text] if v)
    figures = []
    for i, node in enumerate(root.findall(".//fig")):
        caption = node_text(node.find("caption"))
        hrefs = [v for g in node.findall(".//graphic") for k, v in g.attrib.items() if k.endswith("href")]
        figures.append({"figure_id": node.get("id") or f"figure-{i + 1}",
                        "label": node_text(node.find("label")), "graphic_hrefs": hrefs,
                        "caption": caption, "tags": topic_tags(caption)})
    return license_record, figures


def collect_figures(db, cache, client, seconds=0, retry=False, only_keys=None):
    cache = Path(cache);cache.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    states = ("not_requested", "retrieval_failed") if retry else ("not_requested",)
    placeholders = ",".join("?" for _ in states)
    rows = db.execute(f"""SELECT * FROM articles WHERE journal_verified=1 AND open_access=1
        AND pmcid!='' AND xml_status IN ({placeholders})
        ORDER BY CASE WHEN lower(title) LIKE '%radiotherap%' OR lower(title) LIKE '%dose%'
            OR lower(title) LIKE '%segment%' THEN 0 ELSE 1 END, published DESC""", states).fetchall()
    for row in rows:
        if only_keys is not None and row["source_key"] not in only_keys:
            continue
        if seconds and time.monotonic() - start >= seconds:
            return
        url = BASE + row["pmcid"] + "/fullTextXML"
        try:
            path = cache / (row["pmcid"] + ".xml.gz")
            if path.exists():
                content = gzip.decompress(path.read_bytes())
            else:
                content = client.get(url)
                path.write_bytes(gzip.compress(content))
            license_record, figures = parse_figures(content)
            if not license_record:
                # Metadata Open Access flag alone does not establish an explicit reuse license.
                status = "retrieved_license_unresolved"
            else:
                status = "jats_figures_extracted"
            with db:
                for figure in figures:
                    db.execute("""INSERT INTO figures
                       (source_key,figure_id,label,graphic_hrefs,caption_chars,caption_sha256,tags,source_url)
                       VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(source_key,figure_id) DO UPDATE SET
                       label=excluded.label,graphic_hrefs=excluded.graphic_hrefs,
                       caption_chars=excluded.caption_chars,caption_sha256=excluded.caption_sha256,
                       tags=excluded.tags,source_url=excluded.source_url""", (row["source_key"], figure["figure_id"], figure["label"],
                        json.dumps(figure["graphic_hrefs"]), len(figure["caption"]),
                        hashlib.sha256(figure["caption"].encode()).hexdigest(),
                        json.dumps(figure["tags"]), f"https://europepmc.org/articles/{row['pmcid']}#{figure['figure_id']}"))
                db.execute("UPDATE articles SET xml_status=?,license=?,figure_count=? WHERE source_key=?",
                           (status, license_record[:3000], len(figures), row["source_key"]))
            print(json.dumps({"stage": "figure_inventory", "pmcid": row["pmcid"], "figures": len(figures),
                              "visual_review": "not_reviewed", "license_present": bool(license_record)}), flush=True)
        except Exception as e:
            status = "not_available_via_api" if isinstance(e, urllib.error.HTTPError) and e.code in [403, 404] else "retrieval_failed"
            with db:
                db.execute("UPDATE articles SET xml_status=? WHERE source_key=?", (status, row["source_key"]))
                db.execute("INSERT INTO events VALUES(?,?,?)", (now(), "xml_error", row["pmcid"] + ": " + str(e)[:200]))
            print(json.dumps({"stage": "xml_error", "pmcid": row["pmcid"], "status": status}), flush=True)


def partition_query(db, parent_id, cutoff):
    parent = db.execute('SELECT * FROM queries WHERE query_id=?', (parent_id,)).fetchone()
    if not parent:
        raise ValueError('Parent query must exist before partitioning.')
    ranges = [('*','1999-12-31'),('2000-01-01','2009-12-31'),('2010-01-01','2017-12-31'),
              ('2018-01-01','2022-12-31'),('2023-01-01',cutoff)]
    children = []
    with db:
        for lo, hi in ranges:
            if lo != '*' and lo > cutoff:
                continue
            hi = min(hi, cutoff)
            query, substitutions = re.subn(r'FIRST_PDATE:\[\* TO [0-9-]+\]', f'FIRST_PDATE:[{lo} TO {hi}]', parent['query'])
            if substitutions != 1:
                raise ValueError('Expected a single unbounded-lower-date parent query.')
            qid = hashlib.sha256(query.encode()).hexdigest()[:16]
            db.execute('INSERT OR IGNORE INTO queries(query_id,query,updated) VALUES(?,?,?)', (qid,query,now()))
            db.execute('INSERT OR IGNORE INTO query_partitions VALUES(?,?)', (parent_id,qid))
            children.append(qid)
        db.execute("UPDATE queries SET complete=0,completion_method='date_partitions' WHERE query_id=?", (parent_id,))
    return children


def summary(db):
    for parent in db.execute('SELECT DISTINCT parent_id FROM query_partitions').fetchall():
        children = db.execute('SELECT q.complete FROM queries q JOIN query_partitions p ON p.child_id=q.query_id WHERE p.parent_id=?', (parent[0],)).fetchall()
        if children:
            with db:
                db.execute("UPDATE queries SET complete=?,completion_method='date_partitions' WHERE query_id=?", (int(all(r[0] == 1 for r in children)),parent[0]))
    count = lambda sql: db.execute(sql).fetchone()[0]
    return {"generated_at": now(), "metadata_records": count("SELECT count(*) FROM articles"),
      "distinct_dois": count("SELECT count(DISTINCT doi) FROM articles WHERE doi!=''"),
      "verified_journal_records": count("SELECT count(*) FROM articles WHERE journal_verified=1"),
      "provider_journal_labels_with_hits": count("SELECT count(DISTINCT journal) FROM articles WHERE journal_verified=1"),
      "open_access_with_pmcid": count("SELECT count(*) FROM articles WHERE open_access=1 AND pmcid!='' AND journal_verified=1"),
      "xml_status": dict(db.execute("SELECT xml_status,count(*) FROM articles GROUP BY xml_status").fetchall()),
      "figure_records": count("SELECT count(*) FROM figures"),
      "figures_visually_reviewed": count("SELECT count(*) FROM figures WHERE visual_status='reviewed'"),
      "pubmed_unique_pmids": count("SELECT count(DISTINCT pmid) FROM pubmed_ids"),
      "pubmed_only_pmids_pending_metadata": count("SELECT count(DISTINCT p.pmid) FROM pubmed_ids p LEFT JOIN articles a ON p.pmid=a.pmid WHERE a.pmid IS NULL"),
      "pubmed_queries": [dict(r) for r in db.execute("SELECT * FROM pubmed_queries")],
      "queries": [dict(r) for r in db.execute("""SELECT q.*,
          (SELECT count(*) FROM query_membership m WHERE m.query_id=q.query_id) AS unique_records
          FROM queries q""")],
      "tag_frequencies": {tag: count("SELECT count(*) FROM figures WHERE tags LIKE '%\"" + tag + "\"%'") for tag in TAGS},
      "limitations": ["Europe PMC MED index snapshot and explicit title/abstract query; not all world literature.",
          "Journal registry is a documented verified subset, not all CAS-qualified journals.",
          "Keywords are candidate screening, not a validated topical inclusion decision.",
          "Cursor exhaustion demonstrates provider query enumeration, not global recall.",
          "JATS caption inventory and heuristic tags are not image retrieval or visual learning.",
          "No subscribed Scopus/Web of Science/Embase or unrestricted publisher archive access was used."]}


def pubmed_inventory(db, journals, cutoff, client, full_archive=False):
    """Enumerate PubMed independently; recursively split date intervals above its ID cap."""
    accepted = [r for r in journals if eligible(r) and (not full_archive or r.get('full_archive'))]
    topic = " OR ".join(term + "[Title/Abstract]" for term in TERMS)
    def walk(base, low, high):
        query = base + f' AND ("{low.strftime("%Y/%m/%d")}"[Date - Publication] : "{high.strftime("%Y/%m/%d")}"[Date - Publication])'
        qid = hashlib.sha256(query.encode()).hexdigest()[:16]
        old = db.execute("SELECT complete FROM pubmed_queries WHERE query_id=?", (qid,)).fetchone()
        if old and old[0]:
            return
        url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?" + urllib.parse.urlencode(
            {"db": "pubmed", "term": query, "retmode": "json", "retmax": 9999, "tool": "sci_figure_studio"})
        try:
            result = json.loads(client.get(url))["esearchresult"]
            expected = int(result["count"])
            if expected > 9999:
                if low == high:
                    raise ValueError("A single day exceeds the PubMed ID cap; partition cannot be declared complete.")
                middle = low + (high - low) // 2
                walk(base, low, middle);walk(base, middle + timedelta(days=1), high)
                return
            ids = result.get("idlist", [])
            if len(ids) != expected:
                raise ValueError("PubMed returned a truncated ID list; partition remains incomplete.")
            with db:
                db.executemany("INSERT OR IGNORE INTO pubmed_ids VALUES(?,?)", [(pmid, qid) for pmid in ids])
                db.execute("INSERT OR REPLACE INTO pubmed_queries VALUES(?,?,?,?,?,?,?)",
                           (qid, query, expected, len(ids), 1, None, now()))
            print(json.dumps({"stage": "pubmed", "query": qid, "matched": expected, "complete": True}), flush=True)
        except Exception as e:
            with db:
                db.execute("INSERT OR REPLACE INTO pubmed_queries VALUES(?,?,?,?,?,?,?)",
                           (qid, query, None, 0, 0, str(e)[:300], now()))
            print(json.dumps({"stage": "pubmed_error", "query": qid, "error": str(e)[:200]}), flush=True)
    for start in range(0, len(accepted), 18):
        issns = sorted({v for r in accepted[start:start + 18] for v in r.get("issns", [r["issn"]])})
        journal_part = " OR ".join('"' + value + '"[ISSN]' for value in issns)
        base = f"({journal_part})" if full_archive else f"({journal_part}) AND ({topic})"
        walk(base, date(1800,1,1), date.fromisoformat(cutoff))


def merge_pubmed(db, journals, client):
    """Complete bibliography for independently found PMIDs; do not infer OA from PMC presence."""
    accepted = {v for r in journals if eligible(r) for v in r.get("issns", [r["issn"]])}
    ids = [r[0] for r in db.execute("SELECT DISTINCT p.pmid FROM pubmed_ids p LEFT JOIN articles a ON p.pmid=a.pmid WHERE a.pmid IS NULL ORDER BY p.pmid")]
    # NCBI recommends POST above ~200 IDs. 500 was verified against the live JSON endpoint.
    for start in range(0, len(ids), 500):
        chunk = ids[start:start + 500]
        url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
        body = urllib.parse.urlencode(
            {"db": "pubmed", "id": ",".join(chunk), "retmode": "json", "version": "2.0", "tool": "sci_figure_studio"}).encode()
        try:
            result = json.loads(client.get(url, data=body))["result"]
            if set(chunk) != set(result.get('uids', [])):
                raise ValueError('Bibliography response does not contain the requested UID set; preserve pending queue.')
            with db:
                for pmid in result["uids"]:
                    r = result[pmid]
                    if "error" in r:
                        continue
                    articleids = {a["idtype"]: a["value"] for a in r.get("articleids", [])}
                    issns = ";".join(v for v in [r.get("issn"), r.get("essn")] if v)
                    verified = int(bool(set(re.findall(r"\d{4}-\d{3}[\dXx]", issns)) & accepted))
                    pubdate = r.get("pubdate", "")
                    db.execute("""INSERT OR IGNORE INTO articles
                      (source_key,pmid,doi,pmcid,title,journal,issns,year,published,pubtype,
                       open_access,journal_verified,metadata_json,retrieved)
                      VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                      ("MED:" + pmid, pmid, canonical_doi(articleids.get("doi")), articleids.get("pmc", ""),
                       r.get("title", ""), r.get("fulljournalname", r.get("source", "")), issns,
                       pubdate[:4], pubdate, ";".join(r.get("pubtype", [])), None, verified,
                       json.dumps({"provider": "NCBI PubMed esummary", "record": r}), now()))
            print(json.dumps({"stage": "pubmed_bibliography", "processed": start + len(chunk), "queued": len(ids)}), flush=True)
        except Exception as e:
            with db:
                db.execute("INSERT INTO events VALUES(?,?,?)", (now(), "pubmed_bibliography_error", str(e)[:200]))
            print(json.dumps({"stage": "pubmed_bibliography_error", "error": str(e)[:200]}), flush=True)


def export(db, out, policy, cutoff):
    """Freeze an online backup so CSVs and counts describe the same instant."""
    import tempfile
    with tempfile.TemporaryDirectory() as directory:
        frozen = db_open(Path(directory) / 'snapshot.sqlite')
        try:
            db.backup(frozen)
            return _export_snapshot(frozen, out, policy, cutoff)
        finally:
            frozen.close()


def _export_snapshot(db, out, policy, cutoff):
    out = Path(out);out.mkdir(parents=True, exist_ok=True)
    for filename, sql in [
      ("articles.csv.gz", "SELECT source_key,pmid,doi,pmcid,title,journal,issns,year,published,pubtype,open_access,journal_verified,xml_status,license,figure_count,visual_status FROM articles ORDER BY source_key"),
      ("figures.csv.gz", "SELECT * FROM figures ORDER BY source_key,figure_id"),
      ("query-membership.csv.gz", "SELECT query_id,source_key FROM query_membership ORDER BY query_id,source_key"),
      ("retrieval-events.csv.gz", "SELECT * FROM events"),
      ("pubmed-identifiers.csv.gz", "SELECT pmid,query_id FROM pubmed_ids ORDER BY pmid,query_id"),
      ("year-counts.csv", "SELECT year,count(*) AS records FROM articles GROUP BY year ORDER BY year"),
      ("journal-counts.csv", "SELECT journal,count(*) AS articles,sum(open_access) AS open_access_articles,sum(figure_count) AS figures FROM articles WHERE journal_verified=1 GROUP BY journal ORDER BY articles DESC")]:
        rows = db.execute(sql)
        names = [c[0] for c in rows.description]
        opener = gzip.open if filename.endswith(".gz") else open
        with opener(out / filename, "wt", encoding="utf-8", newline="") as f:
            writer = csv.writer(f, lineterminator='\n');writer.writerow(names);writer.writerows(rows)
    report = summary(db)
    report["cutoff"] = cutoff
    report["journal_registry_sha256"] = hashlib.sha256(Path(policy).read_bytes()).hexdigest()
    (out / "coverage.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    # Public state is text and does not contain full captions, credentials or raw XML.
    states = [dict(r) for r in db.execute("SELECT * FROM queries")]
    (out / "query-checkpoints.json").write_text(json.dumps(states, ensure_ascii=False, indent=2) + "\n")
    (out / "query-partitions.json").write_text(json.dumps([dict(r) for r in db.execute('SELECT * FROM query_partitions')],indent=2)+'\n')
    registry = json.loads(Path(policy).read_text())
    journals = [r for r in registry.get('journals', []) if eligible(r)]
    archive_count = sum(bool(r.get('full_archive')) for r in journals)
    failed = [q for q in report['queries'] if q['last_error'] and not q['complete']]
    pubmed_incomplete = sum(not q['complete'] for q in report['pubmed_queries'])
    oa_pending = db.execute("SELECT count(*) FROM articles WHERE open_access=1 AND pmcid!='' AND journal_verified=1 AND xml_status='not_requested'").fetchone()[0]
    image_count = db.execute("SELECT count(*) FROM figures WHERE image_status='retrieved'").fetchone()[0]
    (out / 'README.md').write_text(f'''# 文献检索与图形学习快照

检索截止：{cutoff}。快照生成时间（UTC）：{report['generated_at']}。
方法与边界见 [检索协议](../corpus-protocol.md)，每张实际读图的原创分析见
[审查卡片](../figure-lessons.json) 和 [已提炼规则](../learned-design-rules.md)。

| 指标 | 数量 / 状态 |
|---|---:|
| 有分区核验记录的期刊名单 | {len(journals):,} |
| 补做无主题关键词整刊历史目录的核心期刊 | {archive_count:,} |
| 已合并完整基础题录（按 PMID 去重，含不同文章类型） | {report['metadata_records']:,} |
| 其中 ISSN 与当前合格期刊名单一致 | {report['verified_journal_records']:,} |
| 不同 DOI | {report['distinct_dois']:,} |
| PubMed 独立枚举的去重编号 | {report['pubmed_unique_pmids']:,} |
| 其中尚待补齐基础题录 | {report['pubmed_only_pmids_pending_metadata']:,} |
| PubMed 已完成的日期叶分片 | {len(report['pubmed_queries'])-pubmed_incomplete:,} |
| PubMed 未完成日期分片 | {pubmed_incomplete:,} |
| JATS fig 标签索引记录 | {report['figure_records']:,} |
| 本轮索引中已取得原图的记录 | {image_count:,} |
| 本轮索引中实际读图并写分析的记录 | {report['figures_visually_reviewed']:,} |
| 已知 OA/PMCID、尚未请求 JATS 的题录 | {oa_pending:,} |

**这些不是“已学习全部论文”的统计。** 题录是候选目录，尚需主题、文章类型和图形价值筛选；
宽主题检索可能命中非医学成像，整刊目录也可能包含社论、信件、勘误等。未匹配 ISSN 的记录
不进入图形学习。初版文献图谱的历史读图记录与本轮索引口径分开，不能直接相加冒称去重总量。

## 下载与复查

- [articles.csv.gz](articles.csv.gz)：题名、DOI/PMID/PMCID、期刊、年份、文章类型、许可与处理状态。
- [figures.csv.gz](figures.csv.gz)：图号、资源标识、来源定位、图注哈希、候选标签和实际查看状态。
- [coverage.json](coverage.json)：精确检索式、来源计数、唯一命中数、完成/错误状态与统计口径。
- [pubmed-identifiers.csv.gz](pubmed-identifiers.csv.gz)：独立检索的全部 PMID 与查询归属。
- [query-membership.csv.gz](query-membership.csv.gz)：Europe PMC 题录与查询归属。
- [query-checkpoints.json](query-checkpoints.json)、[query-partitions.json](query-partitions.json)：恢复游标与分片关系。
- [journal-counts.csv](journal-counts.csv)、[year-counts.csv](year-counts.csv)：来源显示名称和年份分布。
- [retrieval-events.csv.gz](retrieval-events.csv.gz)：历史错误事件；修复后的历史事件仍保留，不代表当前仍失败。

Gzip CSV 可用 Python/pandas 直接读取，或解压后在表格软件中按 DOI、题名、期刊和年份检索。
`journal-counts.csv` 按数据库原样显示名称分组，缩写/全称可能重复，不能拿行数充当不同期刊数。

## 已知缺口与续检

- 当前资格表是可核验子集，尚不等于全部合格期刊。名单注明高校公开表或公共二手交叉核验等
  不同证据层级；没有直接访问已关闭的官方 CAS 订阅数据库。继续核验
  [候选期刊队列](../journal-qualification-queue.json)，未核验前禁止学习其图形。
- Europe PMC 仍有 {len(failed)} 个查询/日期分片保留未解决的错误；父分片与子分片可能同属一个范围，
  不能把这些数字相加当作文献漏检数。详情在 coverage.json；503、超时不能记作完成。
- PubMed 的出版日期与 Europe PMC 首次出版日期定义不同，目录数量变化也可能来自索引更新。
  CSV 的 year 是来源卷期年份，可能晚于首次在线日期；少量 2027 卷期记录已于 2026 在线发表，
  应结合 published 和来源记录复查，不能按卷期年误判截止日期。
  日期叶分片完成仅证明当前来源/检索式被枚举，不证明全球召回率。
- 有 PMCID 不等于开放许可；从 PubMed 补入的 OA 状态保留未知，需后续许可核验。
  提取图注不等于下载原图，更不等于完成视觉学习。候选标签频率受处理顺序影响，不能作流行趋势统计。
- 未连接 Web of Science、Scopus、Embase 或所有封闭出版社历史档案；部分原图返回 403/500/超时，
  已保留待处理状态，不绕过访问限制，不把订阅文献假装已读。
- 原图、全文 XML 和完整图注留在私有缓存，GitHub 只保存题录、定位与原创设计分析。
  尚未通过真实 OpenAI API 批量分析这些图；凭据情况见 ../../validation.json。

按检索协议 restore 后继续处理未完成队列。月检与改进检查已加入此续检任务；
新一轮须报告四阶段的真实增量并保存一致快照，不以题录量替代读图量。
''', encoding='utf-8')
    return report


def restore(db, directory):
    directory = Path(directory)
    with gzip.open(directory / "articles.csv.gz", "rt", encoding="utf-8", newline="") as f, db:
        for r in csv.DictReader(f):
            # A public snapshot can restore the queue without retaining any full text.
            db.execute("""INSERT OR IGNORE INTO articles
             (source_key,pmid,doi,pmcid,title,journal,issns,year,published,pubtype,open_access,
              journal_verified,xml_status,figure_count,visual_status,metadata_json,retrieved,license)
             VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
             tuple(r[k] for k in ["source_key","pmid","doi","pmcid","title","journal","issns","year","published","pubtype"])
             + (int(r["open_access"]) if r["open_access"] else None, int(r["journal_verified"]),r["xml_status"],
                int(r["figure_count"]),r["visual_status"],"{}",now(),r.get("license", "")))
    figure_path = directory / "figures.csv.gz"
    if figure_path.exists():
        with gzip.open(figure_path, "rt", encoding="utf-8", newline="") as f, db:
            for r in csv.DictReader(f):
                keys = list(r)
                db.execute("INSERT OR IGNORE INTO figures (" + ",".join(keys) + ") VALUES (" + ",".join("?" for _ in keys) + ")", tuple(r.values()))
    membership = directory / 'query-membership.csv.gz'
    if membership.exists():
        with gzip.open(membership, 'rt', encoding='utf-8', newline='') as f, db:
            db.executemany('INSERT OR IGNORE INTO query_membership VALUES(?,?)',
                           [(r['query_id'],r['source_key']) for r in csv.DictReader(f)])
    checkpoint = directory / "query-checkpoints.json"
    if checkpoint.exists():
        with db:
            for r in json.loads(checkpoint.read_text()):
                db.execute("""INSERT OR IGNORE INTO queries
                  (query_id,query,expected,cursor,received,pages,complete,last_error,updated)
                  VALUES(?,?,?,?,?,?,?,?,?)""", tuple(r[k] for k in ["query_id","query","expected","cursor","received","pages","complete","last_error","updated"]))
                db.execute('UPDATE queries SET completion_method=? WHERE query_id=?', (r.get('completion_method','cursor'),r['query_id']))
    partition_path = directory / 'query-partitions.json'
    if partition_path.exists():
        with db:
            db.executemany('INSERT OR IGNORE INTO query_partitions VALUES(?,?)', [(r['parent_id'],r['child_id']) for r in json.loads(partition_path.read_text())])
    pmids = directory / "pubmed-identifiers.csv.gz"
    if pmids.exists():
        with gzip.open(pmids, "rt", encoding="utf-8", newline="") as f, db:
            db.executemany("INSERT OR IGNORE INTO pubmed_ids VALUES(?,?)", [(r['pmid'],r['query_id']) for r in csv.DictReader(f)])
    coverage_path = directory / "coverage.json"
    if coverage_path.exists():
        with db:
            for r in json.loads(coverage_path.read_text()).get("pubmed_queries", []):
                db.execute("INSERT OR IGNORE INTO pubmed_queries VALUES(?,?,?,?,?,?,?)", tuple(r[k] for k in ["query_id","query","expected","received","complete","error","updated"]))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=["metadata", "partition", "pubmed", "pubmed-archive", "pubmed-merge", "figures", "export", "restore", "status"])
    p.add_argument("--db", required=True)
    p.add_argument("--policy", default=str(Path(__file__).resolve().parents[1] / "references/journal-policy.json"))
    p.add_argument("--cutoff", default=datetime.now(ZoneInfo('Asia/Shanghai')).date().isoformat(),
                   help='Publication cutoff; defaults to today in Asia/Shanghai')
    p.add_argument("--cache", default="outputs/corpus-cache")
    p.add_argument("--out", default="references/corpus")
    p.add_argument("--seconds", type=int, default=0, help="0 runs until the stage's queue is exhausted; interrupted work is resumable")
    p.add_argument("--retry-failures", action="store_true")
    p.add_argument("--workers", type=int, default=4, help="Independent search groups; shared request-start rate limit")
    p.add_argument('--query-id', action='append', default=[], help='Explicit independent queries to run, or parent to partition')
    args = p.parse_args()
    db = db_open(args.db)
    policy = json.loads(Path(args.policy).read_text(encoding="utf-8"))
    client = Client()
    if args.stage == "metadata":
        from concurrent.futures import ThreadPoolExecutor
        qids = [qid for qid, _ in make_queries(policy["journals"], args.cutoff)]
        parents = {r[0] for r in db.execute('SELECT DISTINCT parent_id FROM query_partitions')}
        qids = [qid for qid in qids if qid not in parents]
        qids.extend(r[0] for r in db.execute('SELECT child_id FROM query_partitions'))
        if args.query_id:
            qids = [qid for qid in qids if qid in args.query_id]
        def worker(qid):
            remaining = max(0, deadline - time.monotonic()) if deadline else 0
            if deadline and remaining <= 0:
                return
            connection = db_open(args.db)
            try:
                harvest(connection, policy["journals"], args.cutoff, client, remaining, {qid})
            finally:
                connection.close()
        with ThreadPoolExecutor(max_workers=max(1, min(args.workers, 8))) as pool:
            deadline = time.monotonic() + args.seconds if args.seconds else None
            list(pool.map(worker, qids))
    elif args.stage == "figures":
        from concurrent.futures import ThreadPoolExecutor
        states = ("not_requested", "retrieval_failed") if args.retry_failures else ("not_requested",)
        keys = [r[0] for r in db.execute("SELECT source_key FROM articles WHERE open_access=1 AND pmcid!='' AND journal_verified=1 AND xml_status IN (" + ",".join("?" for _ in states) + ")", states)]
        workers = max(1, min(args.workers, 8))
        chunks = [set(keys[i::workers]) for i in range(workers)]
        def worker(chunk):
            connection = db_open(args.db)
            try:
                collect_figures(connection, args.cache, client, args.seconds, args.retry_failures, chunk)
            finally:
                connection.close()
        with ThreadPoolExecutor(max_workers=workers) as pool:
            list(pool.map(worker, chunks))
    elif args.stage == "restore":
        restore(db, args.out)
    elif args.stage == "pubmed":
        pubmed_inventory(db, policy["journals"], args.cutoff, Client(interval=.6))
    elif args.stage == "pubmed-archive":
        pubmed_inventory(db, policy["journals"], args.cutoff, Client(interval=1.5), full_archive=True)
    elif args.stage == "pubmed-merge":
        merge_pubmed(db, policy["journals"], Client(interval=.6))
    elif args.stage == 'partition':
        if len(args.query_id) != 1:
            p.error('partition requires exactly one --query-id parent.')
        print(json.dumps({'children':partition_query(db,args.query_id[0],args.cutoff)}),flush=True)
    if args.stage == "export":
        report = export(db, args.out, args.policy, args.cutoff)
    else:
        report = summary(db)
    print(json.dumps({k: v for k, v in report.items() if k not in ["queries", "pubmed_queries", "limitations"]}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
