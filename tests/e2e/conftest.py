import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

PORT = 8765
ROOT = Path(__file__).resolve().parents[2]      # the LabFlow folder
SERVER_LOG = ROOT / "tests" / "e2e" / "server.log"


@pytest.fixture(scope="session")
def live_server(tmp_path_factory):
    """Starts the real app on its own port with a throwaway database."""
    db_file = tmp_path_factory.mktemp("e2e") / "e2e.db"
    env = {**os.environ,
           "DATABASE_URL": f"sqlite:///{db_file.as_posix()}",
           "SECRET_KEY": "e2e-test-secret",
           "PYTHONUNBUFFERED": "1"}
    log = open(SERVER_LOG, "w")
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(PORT)],
        cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT,
    )
    base = f"http://127.0.0.1:{PORT}"
    for _ in range(60):
        try:
            urllib.request.urlopen(f"{base}/ui/login", timeout=1)
            break
        except Exception:
            time.sleep(0.5)
    else:
        proc.terminate()
        pytest.fail("Server did not start")
    yield base
    proc.terminate()
    proc.wait(timeout=10)
    log.close()


@pytest.fixture()
def driver():
    opts = Options()
    if not os.getenv("HEADED"):          # set HEADED=1 to watch the browser
        opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1280,900")
    d = webdriver.Chrome(options=opts)
    yield d
    d.quit()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """On a failed browser test: save a screenshot, show the page text and the server log."""
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed:
        d = item.funcargs.get("driver")
        if d is not None:
            folder = ROOT / "screenshots" / "failures"
            folder.mkdir(parents=True, exist_ok=True)
            d.save_screenshot(str(folder / f"{item.name}.png"))
            body = d.find_element(By.TAG_NAME, "body").text[:1500]
            report.sections.append(("Browser state", f"URL: {d.current_url}\n\n{body}"))
            try:
                log_text = SERVER_LOG.read_text(errors="replace")[-3000:]
            except OSError as e:
                log_text = f"(could not read server log: {e})"
            report.sections.append(("Server log", log_text))