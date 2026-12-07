[![Python Tests](https://github.com/Md-Tausif-Hussain/bulk-certificate-generator/actions/workflows/tests.yml/badge.svg)](https://github.com/Md-Tausif-Hussain/bulk-certificate-generator/actions/workflows/tests.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

# Bulk Certificate Generator API

A Python REST API that accepts one bulk request, validates recipients independently, generates PDF certificates from one fixed template, tracks progress in a relational database, and supports individual and ZIP downloads.


## API Documentation

The API provides interactive documentation through Swagger UI, allowing users to explore endpoints, inspect request schemas, and understand API responses.

## API Screenshots

### Swagger UI – Available Endpoints

![Swagger UI Overview](docs/images/swagger-overview.png.png)

### Create Bulk Certificate Generation Job

![Create Job Endpoint](docs/images/create-job-endpoint.png.png)

### Completed Job Status

![Completed Job](docs/images/job-status-completed.png.png)

### Individual Certificate Download

![Individual PDF Download](docs/images/individual-certificate-download.png.png)

### Bulk ZIP Download

![ZIP Download](docs/images/zip-download.png.png)


## System Architecture

```mermaid
flowchart TD
    A[Client] --> B[FastAPI REST API]
    B --> C[Pydantic Job Validation]
    C --> D[Create Job in SQLite]
    D --> E[Return Job ID - HTTP 202]
    D --> F[Background Processing]

    F --> G[Validate Each Recipient]
    G --> H[Generate PDF using ReportLab]
    H --> I[Save PDF Files]
    I --> J[Update Certificate Status in SQLite]

    J --> K[GET Job Status]
    I --> L[Individual PDF Download]
    I --> M[Bulk ZIP Download]
    
    K --> N[Client]
    L --> N
    M --> N
```


## Tech stack

- FastAPI – REST API and interactive OpenAPI documentation
- SQLite + SQLAlchemy – relational persistence
- Pydantic – request and recipient validation
- ReportLab – PDF certificate generation
- FastAPI `BackgroundTasks` – simple background execution
- Pytest – automated tests

## Requirements

Python 3.10+ (Python 3.11+ recommended).

## Setup

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## Run the application

```bash
uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`. Open `http://127.0.0.1:8000/docs` to try the endpoints interactively. The SQLite database and generated PDFs are created automatically.

## Run tests

```bash
pytest -v
```

Tests use an isolated in-memory SQLite database and a temporary output directory.

## Submit a bulk request

```bash
curl -X POST http://127.0.0.1:8000/jobs \
  -H "Content-Type: application/json" \
  -d '{
    "event_name": "Python Backend Bootcamp",
    "issuer": "Tech Academy",
    "issue_date": "2026-10-01",
    "recipients": [
      {"name": "Asha Rao", "email": "asha@example.com"},
      {"name": "Ravi Kumar", "email": "ravi@example.com"},
      {"name": "", "email": "invalid@example.com"}
    ]
  }'
```

`issue_date` is optional and defaults to the server's current date. `recipients` must contain 1–1000 entries. Each valid recipient requires a nonblank name (maximum 100 characters) and valid email address. The API returns `202 Accepted` with a job ID and current counts. Recipient-level validation errors are stored against that recipient; they do not reject the entire batch.

## Check job status

```bash
curl http://127.0.0.1:8000/jobs/1
```

The response includes `total`, `succeeded`, `failed`, `pending`, and per-recipient status/error information. Job states are `pending`, `processing`, `completed`, `completed_with_errors`, and `failed`.

## Retrieve certificates

Download one certificate using its certificate ID from the job response:

```bash
curl -o certificate.pdf http://127.0.0.1:8000/jobs/1/certificates/1/download
```

Download all successful certificates as a ZIP:

```bash
curl -o certificates.zip http://127.0.0.1:8000/jobs/1/download
```

## API behavior and error handling

- `422` – malformed request, missing required job fields, empty recipients list, or more than 1000 recipients.
- `404` – job/certificate/file not found, or no successful certificates are available for ZIP download yet.
- `409` – a certificate exists but has not succeeded and cannot be downloaded.
- Individual recipient validation or PDF-generation failures are recorded without stopping other recipients.

## Design decisions

### Bulk-oriented data model

A `Job` represents one client submission. Each recipient becomes a `Certificate` row linked to that job. This makes status reporting and partial success explicit. Duplicate recipients are not silently removed: each input entry represents a requested certificate.

### Two levels of validation

Pydantic validates job-level fields and the batch size. Recipient dictionaries are validated individually so one malformed recipient can be recorded as failed while valid recipients continue. The status endpoint exposes the failure reason.

### Background processing choice

FastAPI `BackgroundTasks` returns a job response without making the client wait for PDF generation. It avoids requiring Redis/Celery for a small, self-contained assignment. This is appropriate for a demo or modest workload, but it is not a durable distributed queue: work can be interrupted by a process restart, and tasks run in the API process. For production/high-volume use, move processing to Celery/RQ/ Dramatiq with Redis or RabbitMQ, add retries and worker monitoring, and use shared object storage.

### Per-recipient failure isolation

Each PDF is generated in its own `try/except` block and committed independently. A failure marks only that certificate as failed; the loop continues with the remaining recipients.

### Certificate storage

Files are stored under `generated/job_<job_id>/certificate_<certificate_id>.pdf`. Database IDs are used in paths rather than recipient names to avoid unsafe filenames and collisions.

### Fixed template

`app/certificate.py` contains one ReportLab template. It places the recipient, event, issuer, and issue date on a landscape A4 certificate. Long recipient and event names are automatically reduced to fit the available width.

## Project structure

```text
bulk-certificate-generator/
│
├── app/
│   ├── __init__.py
│   ├── certificate.py
│   ├── config.py
│   ├── database.py
│   ├── main.py
│   ├── models.py
│   ├── processing.py
│   ├── schemas.py
│   └── validation.py
│
├── tests/
│   ├── conftest.py
│   └── test_jobs.py
│
├── docs/
│   └── images/
│
├── .github/
│   └── workflows/
│       └── tests.yml
│
├── .gitignore
├── LICENSE
├── README.md
└── requirements.txt
```

## Configuration

Optional environment variables:

- `DATABASE_URL` – defaults to a local SQLite database (`certificates.db`).
- `OUTPUT_DIR` – defaults to `generated/`.
- `MAX_RECIPIENTS` – defaults to `1000`.

Example PostgreSQL deployments can set `DATABASE_URL` to a SQLAlchemy PostgreSQL URL and install the corresponding PostgreSQL driver.

## License

This project is licensed under the [MIT License](LICENSE).

You are free to use, modify, and distribute this software in accordance with the license terms.
