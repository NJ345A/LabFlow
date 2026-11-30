def test_register_patient(tech):
    r = tech.post("/patients/", json={"name": "Asha K", "age": 30, "gender": "Female"})
    assert r.status_code == 201
    assert r.json()["patient_code"] == f"PAT-{r.json()['id']:05d}"


def test_patient_codes_are_unique(tech):
    codes = {
        tech.post("/patients/", json={"name": f"P{i}", "age": 20, "gender": "Male"}).json()["patient_code"]
        for i in range(3)
    }
    assert len(codes) == 3


def test_negative_age_rejected(tech):
    r = tech.post("/patients/", json={"name": "X", "age": -5, "gender": "Male"})
    assert r.status_code == 422


def test_invalid_gender_rejected(tech):
    r = tech.post("/patients/", json={"name": "X", "age": 5, "gender": "??"})
    assert r.status_code == 422


def test_search_by_name(tech, patient):
    assert len(tech.get("/patients/?search=test").json()) == 1
    assert tech.get("/patients/?search=zzz").json() == []


def test_get_patient_not_found(tech):
    assert tech.get("/patients/999").status_code == 404


def test_reviewer_cannot_register_patient(reviewer):
    r = reviewer.post("/patients/", json={"name": "X", "age": 5, "gender": "Male"})
    assert r.status_code == 403