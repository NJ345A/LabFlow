def test_login_success(make_client):
    client = make_client()
    r = client.post("/auth/login", json={"username": "tech", "password": "tech123"})
    assert r.status_code == 200
    assert r.json()["role"] == "technician"
    assert client.get("/auth/me").json()["username"] == "tech"


def test_login_wrong_password(make_client):
    r = make_client().post("/auth/login", json={"username": "tech", "password": "bad"})
    assert r.status_code == 401


def test_login_unknown_user(make_client):
    r = make_client().post("/auth/login", json={"username": "ghost", "password": "x"})
    assert r.status_code == 401


def test_protected_route_requires_login(make_client):
    assert make_client().get("/patients/").status_code == 401


def test_logout_ends_session(tech):
    tech.post("/auth/logout")
    assert tech.get("/auth/me").status_code == 401