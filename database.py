import aiosqlite
import json
import os

DB_PATH = os.getenv("DB_PATH", "jobs.db")

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                job_id              TEXT PRIMARY KEY,
                status              TEXT NOT NULL,
                document_type       TEXT,
                confidence          REAL,
                extracted_fields    TEXT,
                page_count          INTEGER,
                processing_time_ms  INTEGER,
                error               TEXT,
                created_at          DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()

async def insert_job(job_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO jobs (job_id, status) VALUES (?, ?)",
            (job_id, "processing")
        )
        await db.commit()

async def update_job(job_id: str, data: dict):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            UPDATE jobs SET
                status=?, document_type=?, confidence=?,
                extracted_fields=?, page_count=?,
                processing_time_ms=?, error=?
            WHERE job_id=?
        """, (
            data["status"],
            data.get("document_type"),
            data.get("confidence"),
            json.dumps(data.get("extracted_fields")),
            data.get("page_count"),
            data.get("processing_time_ms"),
            data.get("error"),
            job_id
        ))
        await db.commit()

async def get_job(job_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM jobs WHERE job_id=?", (job_id,)) as cur:
            row = await cur.fetchone()
            if not row:
                return None
            r = dict(row)
            r["extracted_fields"] = json.loads(r["extracted_fields"]) if r["extracted_fields"] else {
                "document_date": None,
                "total_amount": None,
                "counterparty": None
            }
            return r

async def get_all_jobs(limit: int = 50, offset: int = 0):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM jobs ORDER BY created_at DESC LIMIT ? OFFSET ?",
            (limit, offset)
        ) as cur:
            rows = await cur.fetchall()
            result = []
            for row in rows:
                r = dict(row)
                r["extracted_fields"] = json.loads(r["extracted_fields"]) if r["extracted_fields"] else {
                    "document_date": None, "total_amount": None, "counterparty": None
                }
                result.append(r)
            return result