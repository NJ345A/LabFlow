# LabFlow Test Cases

Automated suite: **48 tests** (39 API/unit, 9 browser end-to-end). Run with `pytest`.

## Unit tests: workflow state machine (`tests/test_state_machine.py`)
| ID | Test | Expected result |
|---|---|---|
| UT-01 | Each of the 4 allowed transitions (REGISTERED→PROCESSING→TESTING→PENDING_REVIEW→COMPLETED) | Accepted |
| UT-02 | Skipping or reversing a step (e.g. REGISTERED→COMPLETED, PROCESSING→REGISTERED, COMPLETED→PROCESSING) | Rejected |
| UT-03 | COMPLETED has no outgoing transitions | Final state |
| UT-04 | Unknown status value | `ValueError` |

## Unit tests: security (`tests/test_security.py`)
| ID | Test | Expected result |
|---|---|---|
| UT-05 | Same password hashed twice | Different hashes (random salt); both verify |
| UT-06 | Malformed stored hash | Verification returns False |

## API tests: authentication (`tests/test_auth.py`)
| ID | Test | Expected result |
|---|---|---|
| API-01 | Valid login | 200, correct role |
| API-02 | Wrong password | 401 |
| API-03 | Unknown user | 401 |
| API-04 | Protected route without login | 401 |
| API-05 | Logout | Session ended, `/auth/me` returns 401 |

## API tests: patients (`tests/test_patients.py`)
| ID | Test | Expected result |
|---|---|---|
| API-06 | Register patient | 201, code `PAT-xxxxx` |
| API-07 | Register several patients | Unique codes |
| API-08 | Negative age | 422 |
| API-09 | Invalid gender | 422 |
| API-10 | Search by name | Matching patients only |
| API-11 | Unknown patient id | 404 |
| API-12 | Reviewer registers a patient | 403 |

## API tests: samples and workflow (`tests/test_samples.py`)
| ID | Test | Expected result |
|---|---|---|
| API-13 | Register sample | 201, status REGISTERED, code `SMP-...` |
| API-14 | Sample for unknown patient | 404 |
| API-15 | Invalid sample type | 422 |
| API-16 | REGISTERED→COMPLETED | 409 |
| API-17 | Invalid status value | 422 |
| API-18 | Submit for review without results | 422 |
| API-19 | Full lifecycle across technician and reviewer | 200 at each step; audit log holds all actions |
| API-20 | Audit record of a status change | Old and new values stored |
| API-21 | Technician completes a sample | 403 |

## API tests: lab tests and permissions (`tests/test_tests_and_permissions.py`)
| ID | Test | Expected result |
|---|---|---|
| API-22 | Enter result before sample is in TESTING | 422 |
| API-23 | Non-numeric result | 422 |
| API-24 | Reviewer enters a result | 403 |
| API-25 | Technician approves a result | 403 |
| API-26 | Test for unknown sample | 404 |
| API-27 | Audit log access by role | Technician 403; reviewer and admin 200 |

## End-to-end tests with Selenium (`tests/e2e/test_ui.py`)
| ID | Test | Expected result |
|---|---|---|
| E2E-01 | Open login page | Login form displayed |
| E2E-02 | Login with wrong password | Error message, stays on login |
| E2E-03 | Valid login | Dashboard with statistics |
| E2E-04 | Open a protected page when logged out | Redirected to login |
| E2E-05 | Log out, then open a protected page | Redirected to login |
| E2E-06 | Register a patient | Patient appears in the table |
| E2E-07 | Search for a patient | Matching patient shown |
| E2E-08 | Reviewer opens Patients page | No registration form |
| E2E-09 | Full workflow: technician registers patient, sample and test, enters a result and submits for review; reviewer approves and completes; admin checks the audit log | Each step succeeds; technician never sees the "Complete" action; audit log shows every action |

## Manual test cases
| ID | Steps | Expected result |
|---|---|---|
| MAN-01 | Log in as `tech`, open Patients, submit the form with an empty name | Browser blocks submission |
| MAN-02 | Register a patient with age 200 | Red error message, no patient created |
| MAN-03 | As `reviewer`, open `/ui/audit` | Audit log shown |
| MAN-04 | As `tech`, open `/ui/audit` | Redirected to dashboard with an error message |
| MAN-05 | Open `/ui/dashboard` while logged out | Redirected to login |

## Known limitation
In headless Chrome some real clicks were not registered. The browser tests therefore fall back to a JavaScript click on the same element and emit a warning. The root cause was not identified.