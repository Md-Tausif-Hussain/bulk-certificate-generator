from unittest.mock import patch
from app.certificate import create_pdf


def sample_payload():
    return {
        "event_name": "Python Backend Bootcamp",
        "issuer": "Tech Academy",
        "issue_date": "2026-10-01",
        "recipients": [
            {"name": "Asha Rao", "email": "asha@example.com"},
            {"name": "Ravi Kumar", "email": "ravi@example.com"},
        ],
    }


def test_create_job_and_status(client):
    response = client.post("/jobs", json=sample_payload())
    assert response.status_code == 202
    submitted = response.json()
    assert submitted["total"] == 2

    status = client.get(f"/jobs/{submitted['id']}")
    body = status.json()
    assert body["succeeded"] == 2
    assert body["status"] == "completed"

    assert status.status_code == 200
    assert status.json()["succeeded"] == 2


def test_request_validation(client):
    invalid = sample_payload()
    invalid["recipients"] = []
    assert client.post("/jobs", json=invalid).status_code == 422


def test_invalid_recipient_does_not_block_valid_recipient(client):
    payload = sample_payload()
    payload["recipients"].append({"name": "   ", "email": "not-an-email"})
    response = client.post("/jobs", json=payload)
    assert response.status_code == 202
    body = client.get(f"/jobs/{response.json()['id']}").json()
    assert body["total"] == 3
    assert body["succeeded"] == 2
    assert body["failed"] == 1
    assert body["certificates"][2]["error"]


def test_certificate_pdf_generation(tmp_path):
    path = tmp_path / "sample.pdf"
    result = create_pdf("Asha Rao", "Python Bootcamp", "Tech Academy", "2026-10-01", path)
    assert result == str(path)
    assert path.exists()
    assert path.read_bytes().startswith(b"%PDF")


def test_one_generation_failure_does_not_stop_batch(client):
    payload = sample_payload()
    with patch("app.processing.create_pdf", side_effect=[RuntimeError("simulated failure"), None]):
        response = client.post("/jobs", json=payload)
    body = client.get(f"/jobs/{response.json()['id']}").json()
    assert response.status_code == 202
    assert body["succeeded"] == 1
    assert body["failed"] == 1
    assert body["status"] == "completed_with_errors"


def test_download_single_and_zip(client):
    response = client.post("/jobs", json=sample_payload())
    body = client.get(f"/jobs/{response.json()['id']}").json()
    job_id = body["id"]
    certificate_id = body["certificates"][0]["id"]

    single = client.get(f"/jobs/{job_id}/certificates/{certificate_id}/download")
    assert single.status_code == 200
    assert single.headers["content-type"] == "application/pdf"

    archive = client.get(f"/jobs/{job_id}/download")
    assert archive.status_code == 200
    assert archive.headers["content-type"] == "application/zip"


def test_missing_job_and_certificate(client):
    assert client.get("/jobs/999").status_code == 404
    assert client.get("/jobs/999/certificates/999/download").status_code == 404
