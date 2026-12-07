from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, sessionmaker
from app.config import OUTPUT_DIR
from app.database import Base, engine, get_db
from app.models import Certificate, Job
from app.schemas import JobCreate, JobResult
from app.validation import validate_recipient
from app.processing import process_job

Base.metadata.create_all(bind=engine)
app = FastAPI(title="Bulk Certificate Generator", version="1.0.0", description="Generate and retrieve PDF certificates in bulk.")


def build_job_result(job: Job) -> dict:
    certificates = list(job.certificates)
    succeeded = sum(c.status == "success" for c in certificates)
    failed = sum(c.status == "failed" for c in certificates)
    pending = sum(c.status == "pending" for c in certificates)
    return {
        "id": job.id, "event_name": job.event_name, "issuer": job.issuer,
        "issue_date": job.issue_date, "status": job.status,
        "total": len(certificates), "succeeded": succeeded,
        "failed": failed, "pending": pending,
        "certificates": certificates,
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/jobs", response_model=JobResult, status_code=202)
def create_job(payload: JobCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    job = Job(event_name=payload.event_name, issuer=payload.issuer, issue_date=payload.issue_date, status="pending")
    db.add(job)
    db.flush()
    for raw_recipient in payload.recipients:
        # Accept dicts here so recipient-level validation failures can be reported
        # without rejecting otherwise valid recipients in the same batch.
        valid, error = validate_recipient(raw_recipient)
        if valid:
            cert = Certificate(job_id=job.id, recipient_name=valid.name, recipient_email=str(valid.email), status="pending")
        else:
            name = raw_recipient.get("name", "") if isinstance(raw_recipient, dict) else ""
            email = raw_recipient.get("email", "") if isinstance(raw_recipient, dict) else ""
            cert = Certificate(job_id=job.id, recipient_name=str(name)[:100] or "Invalid recipient", recipient_email=str(email)[:254] or "invalid@example.invalid", status="failed", error=error)
        db.add(cert)
    db.commit()
    db.refresh(job)
    background_tasks.add_task(process_job, job.id, sessionmaker(bind=db.get_bind(), autoflush=False, autocommit=False))
    return build_job_result(job)


@app.get("/jobs/{job_id}", response_model=JobResult)
def get_job(job_id: int, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return build_job_result(job)


@app.get("/jobs/{job_id}/certificates/{certificate_id}/download")
def download_certificate(job_id: int, certificate_id: int, db: Session = Depends(get_db)):
    cert = db.query(Certificate).filter_by(id=certificate_id, job_id=job_id).first()
    if not cert:
        raise HTTPException(status_code=404, detail="Certificate not found")
    if cert.status != "success" or not cert.file_path:
        raise HTTPException(status_code=409, detail=f"Certificate is not available (status: {cert.status})")
    path = Path(cert.file_path)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Certificate file not found")
    return FileResponse(path, media_type="application/pdf", filename=f"certificate_{cert.id}.pdf")


@app.get("/jobs/{job_id}/download")
def download_job_zip(job_id: int, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    successful = [c for c in job.certificates if c.status == "success" and c.file_path and Path(c.file_path).is_file()]
    if not successful:
        raise HTTPException(status_code=404, detail="No generated certificates are available yet")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(delete=False, suffix=".zip", dir=OUTPUT_DIR) as temp:
        zip_path = Path(temp.name)
    with ZipFile(zip_path, "w", ZIP_DEFLATED) as archive:
        for cert in successful:
            archive.write(cert.file_path, arcname=f"certificate_{cert.id}.pdf")
    return FileResponse(zip_path, media_type="application/zip", filename=f"job_{job_id}_certificates.zip", background=None)
