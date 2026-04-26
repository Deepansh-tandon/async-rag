import fitz
import asyncio
from database import update_job
from llm import classify_document

def process_document(job_id: str, pdf_bytes: bytes):
    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        page_count = len(doc)
        text = ""
        for page in doc:
            text += page.get_text()
        doc.close()

        if not text.strip():
            raise ValueError("Could not extract text — PDF appears to be scanned")

        result = classify_document(text)

        data = {
            "status": "complete",
            "document_type": result.get("document_type"),
            "confidence": result.get("confidence"),
            "extracted_fields": {
                "document_date": result.get("document_date"),
                "total_amount": result.get("total_amount"),
                "counterparty": result.get("counterparty"),
            },
            "page_count": page_count,
            "processing_time_ms": result.get("processing_time_ms"),
            "error": None
        }

    except Exception as e:
        data = {
            "status": "failed",
            "document_type": None,
            "confidence": None,
            "extracted_fields": {
                "document_date": None,
                "total_amount": None,
                "counterparty": None
            },
            "page_count": None,
            "processing_time_ms": None,
            "error": str(e)
        }

    asyncio.run(update_job(job_id, data))