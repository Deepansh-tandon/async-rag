import uuid
from database import init_db,insert_job,get_all_jobs,get_job
from fastapi import FastAPI,HTTPException,UploadFile,File,BackgroundTasks
from contextlib import asynccontextmanager
from queue_client import job_queue
from worker import process_document

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield

app=FastAPI(lifespan=lifespan)

@app.post("/process-document")
async def process_document_endpoint(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    if not file.content_type.startswith("application/pdf"):
        raise HTTPException(status_code=400, detail="File must be a PDF")
    
    job_id=str(uuid.uuid4())
    pdf_bytes=await file.read()

    await insert_job(job_id)
    if job_queue is not None:
        job_queue.enqueue(process_document, job_id, pdf_bytes, job_timeout=240)
    else:
        background_tasks.add_task(process_document, job_id, pdf_bytes)

    return {"job_id": job_id,"status": "processing"}

@app.post("/process-document/queue")
async def process_document_queue_endpoint(file: UploadFile = File(...)):
    if job_queue is None:
        raise HTTPException(
            status_code=503,
            detail="Redis queue not configured (set REDIS_URL)",
        )
    if not file.content_type.startswith("application/pdf"):
        raise HTTPException(status_code=400, detail="File must be a PDF")
    
    job_id=str(uuid.uuid4())
    pdf_bytes=await file.read()

    await insert_job(job_id)
    job_queue.enqueue(process_document,job_id,pdf_bytes,job_timeout=240)

    return {"job_id": job_id,"status": "processing"}


async def _job_response(job_id: str):
    job = await get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@app.get("/result/{job_id}")
async def get_result(job_id: str):
    return await _job_response(job_id)


@app.get("/jobs/{job_id}")
async def get_job_by_id(job_id: str):
    return await _job_response(job_id)

@app.get("/jobs")
async def get_jobs(limit: int = 50, offset: int = 0):
    jobs=await get_all_jobs(limit,offset)
    return jobs

@app.get("/queue-stats")
async def get_queue_stats():
    if job_queue is None:
        raise HTTPException(
            status_code=503,
            detail="Redis queue not configured (set REDIS_URL)",
        )
    return {
        "total_jobs": job_queue.count,
        "pending_jobs": job_queue.count_pending(),
        "failed_jobs": job_queue.count_failed(),
        "worker_count": job_queue.worker_count,
        "enqueued_jobs": job_queue.enqueued_count,
        "scheduled_jobs": job_queue.scheduled_count,
        "deferred_jobs": job_queue.deferred_count,
        "started_jobs": job_queue.started_count,
        "completed_jobs": job_queue.completed_count,
    }