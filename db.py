"""SQLite history: every ad ever seen, its UGC classification, and a daily ranking snapshot."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS ads (
  ad_id TEXT PRIMARY KEY, competitor TEXT, page_name TEXT, first_seen TEXT, last_seen TEXT,
  data TEXT
);
CREATE TABLE IF NOT EXISTS ugc (
  ad_id TEXT PRIMARY KEY, ugc_score REAL, style TEXT, hook TEXT, method TEXT
);
CREATE TABLE IF NOT EXISTS durations (ad_id TEXT PRIMARY KEY, seconds REAL);
CREATE TABLE IF NOT EXISTS runs (run_date TEXT PRIMARY KEY, scanned INTEGER);
CREATE TABLE IF NOT EXISTS rankings (
  run_date TEXT, ad_id TEXT, rank INTEGER, score REAL, PRIMARY KEY (run_date, ad_id)
);
"""


class DB:
    def __init__(self, path: str):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.c = sqlite3.connect(path)
        self.c.executescript(SCHEMA)

    def ugc_cache(self) -> dict:
        return {r[0]: {"ugc_score": r[1], "style": r[2], "hook": r[3], "method": r[4]}
                for r in self.c.execute("SELECT ad_id, ugc_score, style, hook, method FROM ugc")}

    def save_ugc(self, cache: dict):
        self.c.executemany("INSERT OR REPLACE INTO ugc VALUES (?,?,?,?,?)",
                           [(k, v["ugc_score"], v["style"], v["hook"], v["method"]) for k, v in cache.items()])
        self.c.commit()

    def durations(self) -> dict:
        return dict(self.c.execute("SELECT ad_id, seconds FROM durations"))

    def save_durations(self, cache: dict):
        self.c.executemany("INSERT OR REPLACE INTO durations VALUES (?,?)", cache.items())
        self.c.commit()

    def upsert_ads(self, ads: list[dict], today: str):
        for a in ads:
            row = self.c.execute("SELECT first_seen FROM ads WHERE ad_id=?", (a["ad_id"],)).fetchone()
            first = row[0] if row else today
            a["first_seen"] = first
            self.c.execute("INSERT OR REPLACE INTO ads VALUES (?,?,?,?,?,?)",
                           (a["ad_id"], a["competitor"], a["page_name"], first, today,
                            json.dumps(a, default=str)))
        self.c.commit()

    def previous_ranks(self, today: str) -> dict:
        row = self.c.execute("SELECT MAX(run_date) FROM rankings WHERE run_date < ?", (today,)).fetchone()
        if not row or not row[0]:
            return {}
        return dict(self.c.execute("SELECT ad_id, rank FROM rankings WHERE run_date=?", (row[0],)))

    def days_in_top(self) -> dict:
        return dict(self.c.execute("SELECT ad_id, COUNT(*) FROM rankings GROUP BY ad_id"))

    def save_run(self, today: str, scanned: int):
        self.c.execute("INSERT OR REPLACE INTO runs VALUES (?,?)", (today, scanned))
        self.c.commit()

    def save_ranking(self, ranked: list[dict], today: str):
        self.c.execute("DELETE FROM rankings WHERE run_date=?", (today,))
        self.c.executemany("INSERT INTO rankings VALUES (?,?,?,?)",
                           [(today, a["ad_id"], a["rank"], a["score"]) for a in ranked])
        self.c.commit()

    def latest_ranking(self):
        """(run_date, ranked ads, ads seen that day) from the last saved run, for redraw-only."""
        row = self.c.execute("SELECT MAX(run_date) FROM rankings").fetchone()
        if not row or not row[0]:
            return None, [], 0
        day = row[0]
        ads = []
        q = """SELECT r.rank, r.score, a.data FROM rankings r JOIN ads a USING (ad_id)
               WHERE r.run_date=? ORDER BY r.rank"""
        for rk, sc, data in self.c.execute(q, (day,)):
            a = json.loads(data)
            a["rank"], a["score"] = rk, sc
            ads.append(a)
        r = self.c.execute("SELECT scanned FROM runs WHERE run_date=?", (day,)).fetchone()
        seen = r[0] if r else self.c.execute("SELECT COUNT(*) FROM ads WHERE last_seen=?", (day,)).fetchone()[0]
        return day, ads, seen

    def history(self, days: int = 30) -> list[dict]:
        """Per-day count of ranked ads by competitor, for the trend strip."""
        q = """SELECT r.run_date, a.competitor, COUNT(*) FROM rankings r JOIN ads a USING (ad_id)
               WHERE r.run_date >= date('now', ?) GROUP BY 1, 2 ORDER BY 1"""
        return [{"date": d, "competitor": c, "count": n} for d, c, n in self.c.execute(q, (f"-{days} days",))]
