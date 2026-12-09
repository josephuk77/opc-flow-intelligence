import json
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone

class RunStore:
    def __init__(self, path: str):
        self.path=path
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, created TEXT NOT NULL, scenario TEXT NOT NULL, result TEXT NOT NULL)")

    def save(self, scenario, result):
        run={"id":uuid4().hex,"created":datetime.now(timezone.utc).isoformat(),"scenario":scenario,"result":result}
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO runs VALUES (?, ?, ?, ?)",(run["id"],run["created"],scenario,json.dumps(result,ensure_ascii=False)))
        return run

    def get(self, run_id):
        with closing(sqlite3.connect(self.path)) as db:
            row=db.execute("SELECT id,created,scenario,result FROM runs WHERE id=?",(run_id,)).fetchone()
        return None if row is None else dict(id=row[0],created=row[1],scenario=row[2],result=json.loads(row[3]))

    def list(self):
        with closing(sqlite3.connect(self.path)) as db:
            rows=db.execute("SELECT id,created,scenario FROM runs ORDER BY created DESC LIMIT 100").fetchall()
        return [dict(id=r[0],created=r[1],scenario=r[2]) for r in rows]
