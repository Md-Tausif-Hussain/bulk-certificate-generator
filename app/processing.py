from pathlib import Path
from sqlalchemy.orm import Session
from app.config import OUTPUT_DIR
from app.models import Certificate, Job
from app.certificate import create_pdf


def process_job(job_id: int, session_factory=None) -> None:
    """Generate each certificate independently; one failure never stops the batch."""
    if session_factory is None:
        from app.database import SessionLocal
        session_factory = SessionLocal
    db: Session = session_factory()
    try:
        job = db.get(Job, job_id)
        if job is None:
            return
        job.status = "processing"
        db.commit()
        certificate_ids = [row.id for row in db.query(Certificate).filter_by(job_id=job_id).all()]
        for certificate_id in certificate_ids:
            cert = db.get(Certificate, certificate_id)
            if cert is None or cert.status != "pending":
                continue
            try:
                path = OUTPUT_DIR / f"job_{job_id}" / f"certificate_{cert.id}.pdf"
                create_pdf(cert.recipient_name, job.event_name, job.issuer, job.issue_date, path)
                cert.file_path = str(path)
                cert.status = "success"
                cert.error = None
            except Exception as exc:  # isolated per-recipient failure
                cert.status = "failed"
                cert.error = f"Generation failed: {type(exc).__name__}: {exc}"
            finally:
                db.commit()
        statuses = [row.status for row in db.query(Certificate).filter_by(job_id=job_id).all()]
        if any(status == "pending" for status in statuses):
            job.status = "processing"
        elif any(status == "failed" for status in statuses):
            job.status = "completed_with_errors"
        else:
            job.status = "completed"
        db.commit()
    except Exception:
        db.rollback()
        job = db.get(Job, job_id)
        if job:
            job.status = "failed"
            db.commit()
    finally:
        db.close()
