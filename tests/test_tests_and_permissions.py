def _to_testing(tech, sid):
    for s in ("PROCESSING", "TESTING"):
        tech.patch(f"/samples/{sid}/status", json={"status": s})


def _new_test(tech, sid):
    return tech.post("/tests/", json={"sample_id": sid, "test_name": "Glucose"}).json()["id"]


def test_result_requires_testing_state(tech, sample):
    tid = _new_test(tech, sample["id"])
    assert tech.patch(f"/tests/{tid}/result", json={"result": 5.0}).status_code == 422


def test_non_numeric_result_rejected(tech, sample):
    tid = _new_test(tech, sample["id"])
    _to_testing(tech, sample["id"])
    assert tech.patch(f"/tests/{tid}/result", json={"result": "abc"}).status_code == 422


def test_reviewer_cannot_enter_result(tech, reviewer, sample):
    tid = _new_test(tech, sample["id"])
    _to_testing(tech, sample["id"])
    assert reviewer.patch(f"/tests/{tid}/result", json={"result": 5}).status_code == 403


def test_technician_cannot_approve(tech, sample):
    tid = _new_test(tech, sample["id"])
    assert tech.patch(f"/tests/{tid}/approve").status_code == 403


def test_test_for_unknown_sample(tech):
    assert tech.post("/tests/", json={"sample_id": 999, "test_name": "X"}).status_code == 404


def test_audit_log_access_control(tech, reviewer, admin):
    assert tech.get("/audit-logs/").status_code == 403
    assert reviewer.get("/audit-logs/").status_code == 200
    assert admin.get("/audit-logs/").status_code == 200