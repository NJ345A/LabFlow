def _add_test(tech, sample_id):
    return tech.post("/tests/", json={"sample_id": sample_id, "test_name": "Hemoglobin",
                                      "unit": "g/dL", "reference_range": "12-16"}).json()


def test_register_sample(sample):
    assert sample["status"] == "REGISTERED"
    assert sample["sample_code"].startswith("SMP-")


def test_sample_for_unknown_patient(tech):
    r = tech.post("/samples/", json={"patient_id": 999, "sample_type": "blood"})
    assert r.status_code == 404


def test_invalid_sample_type(tech, patient):
    r = tech.post("/samples/", json={"patient_id": patient["id"], "sample_type": "gold"})
    assert r.status_code == 422


def test_invalid_transition_rejected(tech, sample):
    r = tech.patch(f"/samples/{sample['id']}/status", json={"status": "COMPLETED"})
    assert r.status_code == 409


def test_invalid_status_value(tech, sample):
    r = tech.patch(f"/samples/{sample['id']}/status", json={"status": "BOGUS"})
    assert r.status_code == 422


def test_cannot_submit_review_without_results(tech, sample):
    sid = sample["id"]
    for s in ("PROCESSING", "TESTING"):
        tech.patch(f"/samples/{sid}/status", json={"status": s})
    r = tech.patch(f"/samples/{sid}/status", json={"status": "PENDING_REVIEW"})
    assert r.status_code == 422


def test_full_lifecycle_with_audit_trail(tech, reviewer, admin, sample):
    sid = sample["id"]
    test_id = _add_test(tech, sid)["id"]
    for s in ("PROCESSING", "TESTING"):
        assert tech.patch(f"/samples/{sid}/status", json={"status": s}).status_code == 200
    assert tech.patch(f"/tests/{test_id}/result", json={"result": 13.5}).status_code == 200
    assert tech.patch(f"/samples/{sid}/status", json={"status": "PENDING_REVIEW"}).status_code == 200
    assert reviewer.patch(f"/tests/{test_id}/approve").status_code == 200
    r = reviewer.patch(f"/samples/{sid}/status", json={"status": "COMPLETED"})
    assert r.status_code == 200
    assert r.json()["status"] == "COMPLETED"

    actions = [a["action"] for a in admin.get("/audit-logs/").json()]
    for expected in ("REGISTER_SAMPLE", "UPDATE_SAMPLE_STATUS", "ENTER_RESULT", "APPROVE_RESULT"):
        assert expected in actions


def test_status_audit_records_old_and_new(tech, admin, sample):
    tech.patch(f"/samples/{sample['id']}/status", json={"status": "PROCESSING"})
    row = next(a for a in admin.get("/audit-logs/").json() if a["action"] == "UPDATE_SAMPLE_STATUS")
    assert (row["old_value"], row["new_value"]) == ("REGISTERED", "PROCESSING")


def test_technician_cannot_complete(tech, sample):
    sid = sample["id"]
    tid = _add_test(tech, sid)["id"]
    for s in ("PROCESSING", "TESTING"):
        tech.patch(f"/samples/{sid}/status", json={"status": s})
    tech.patch(f"/tests/{tid}/result", json={"result": 1})
    tech.patch(f"/samples/{sid}/status", json={"status": "PENDING_REVIEW"})
    r = tech.patch(f"/samples/{sid}/status", json={"status": "COMPLETED"})
    assert r.status_code == 403