# LabFlow: Laboratory Information Management System

> **Demonstration system with fictional data. Not a clinically validated diagnostic product.**

LabFlow digitises a diagnostic-lab workflow: register patients, track samples through a
controlled lifecycle, enter and approve test results, and keep a full audit trail.

![Dashboard](screenshots/dashboard.png)

## Problem
Laboratories must trace every sample and result: who did what, when, and what changed.
LabFlow models that workflow, with rules that stop invalid operations.

## Features
- Patient registration with generated IDs, search and testing history
- Sample tracking: `REGISTERED → PROCESSING → TESTING → PENDING_REVIEW → COMPLETED`; invalid jumps are rejected
- Lab tests with units and reference ranges, result entry and reviewer approval
- Role-based access (admin, technician, reviewer), enforced on the server
- Audit log recording user, action, old and new value and timestamp
- REST API with Swagger docs at `/docs`, plus a server-rendered web UI at `/ui`

## Tech stack
Python 3 · FastAPI · SQLAlchemy 2 · SQLite · Pydantic · Jinja2 · Pytest · Selenium

## Architecture
```mermaid
flowchart LR
    B[Browser] --> P[UI routes: pages.py]
    C[API client] --> R[API routers]
    P --> S[Services]
    R --> S
    S --> M[SQLAlchemy models]
    M --> D[(SQLite)]
    S --> A[Audit service]
    A --> M
```
- **Routers** handle HTTP only. **Services** hold business rules, transactions and audit writes.
- The audit row is written in the same transaction as the change, so both succeed or both roll back.
- Domain exceptions (`NotFoundError`, `InvalidTransitionError`, ...) are mapped to HTTP codes in one place.

## Database schema
```mermaid
erDiagram
    USERS ||--o{ AUDIT_LOGS : creates
    PATIENTS ||--o{ SAMPLES : has
    SAMPLES ||--o{ LAB_TESTS : has
    USERS ||--o{ SAMPLES : assigned
    USERS ||--o{ LAB_TESTS : "enters/approves"
    USERS { int id string username string password_hash string role }
    PATIENTS { int id string patient_code string name int age string gender string contact }
    SAMPLES { int id string sample_code int patient_id string sample_type string status }
    LAB_TESTS { int id int sample_id string test_name float result string status }
    AUDIT_LOGS { int id int user_id string action string entity_type string old_value string new_value datetime timestamp }
```

## Permissions
| Action | Admin | Technician | Reviewer |
|---|---|---|---|
| Register patient / sample | Yes | Yes | No |
| Assign test | Yes | Yes | No |
| Enter result | No | Yes | No |
| Approve result, complete sample | No | No | Yes |
| View audit log | Yes | No | Yes |

## Run locally
```bash
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python -m app.seed_demo        # optional: fictional demo data
uvicorn app.main:app --reload
```
- Web UI: http://127.0.0.1:8000/ · API docs: http://127.0.0.1:8000/docs
- Demo logins: `admin/admin123`, `tech/tech123`, `reviewer/review123`

## Testing
```bash
pytest                                              # all 48 tests
pytest tests --ignore=tests/e2e                     # API and unit tests only
pytest tests/e2e                                    # browser tests (needs Google Chrome)
pytest --html=report.html --self-contained-html     # HTML report
```
48 tests: unit, API integration (isolated in-memory database) and Selenium end-to-end.
Test cases are listed in [docs/TEST_CASES.md](docs/TEST_CASES.md).

![Test report](screenshots/test-report.png)

## Limitations
- Demo only: not validated for clinical use, uses SQLite and demo passwords.
- In headless Chrome some real clicks were not registered, so the Selenium helpers fall back to a JavaScript click and log a warning.