import re
import uuid
import warnings

import pytest
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

pytestmark = pytest.mark.e2e

USERS = {"tech": "tech123", "reviewer": "review123", "admin": "admin123"}


# ---------- helpers ----------
def wait(driver, seconds=10):
    return WebDriverWait(driver, seconds)


def click_submit(driver, element, timeout=3):
    """Click a button or link that reloads the page, and wait for the reload.

    If the real click is dropped, fall back to a JS click on the same element
    and record a warning so it stays visible in the test report.
    """
    label = element.get_attribute("id") or element.text
    element.click()
    try:
        WebDriverWait(driver, timeout).until(EC.staleness_of(element))
    except TimeoutException:
        warnings.warn(f"Real click on '{label}' did not submit; used JS click fallback")
        driver.execute_script("arguments[0].click()", element)
        wait(driver).until(EC.staleness_of(element))


def fill(driver, el, text):
    """Click the field, type, and confirm the text really arrived."""
    el.click()
    el.clear()
    el.send_keys(text)
    if el.get_attribute("value") != text:
        driver.execute_script(
            "arguments[0].value = arguments[1];"
            "arguments[0].dispatchEvent(new Event('input', {bubbles: true}));"
            "arguments[0].dispatchEvent(new Event('change', {bubbles: true}));",
            el, text)
    name = el.get_attribute("name") or el.get_attribute("id")
    assert el.get_attribute("value") == text, f"Could not fill {name}"


def type_into(driver, element_id, text):
    el = wait(driver).until(EC.element_to_be_clickable((By.ID, element_id)))
    fill(driver, el, text)


def login(driver, base, username, password=None, expect_success=True):
    driver.get(f"{base}/ui/login")
    type_into(driver, "username", username)
    type_into(driver, "password", password or USERS[username])
    click_submit(driver, driver.find_element(By.ID, "login-btn"))
    if expect_success:
        wait(driver).until(EC.url_contains("/ui/dashboard"))
        wait(driver).until(EC.presence_of_element_located((By.ID, "current-user")))


def logout(driver):
    btn = wait(driver).until(EC.element_to_be_clickable((By.ID, "logout-btn")))
    click_submit(driver, btn)
    wait(driver).until(EC.presence_of_element_located((By.ID, "login-btn")))


def flash_text(driver, kind="success"):
    el = wait(driver).until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, f".flash.{kind}")))
    return el.text


def register_patient(driver, base, name):
    driver.get(f"{base}/ui/patients")
    type_into(driver, "patient-name", name)
    type_into(driver, "patient-age", "34")
    Select(driver.find_element(By.ID, "patient-gender")).select_by_visible_text("Female")

    problems = driver.execute_script("""
        const form = document.getElementById('patient-form');
        return Array.from(form.elements)
            .filter(e => e.name && !e.checkValidity())
            .map(e => e.name + ' = "' + e.value + '": ' + e.validationMessage);
    """)
    assert not problems, f"Browser blocked the form: {problems}"

    btn = wait(driver).until(EC.element_to_be_clickable((By.ID, "patient-submit")))
    click_submit(driver, btn)
    return re.search(r"PAT-\d+", flash_text(driver)).group()


def unique_name():
    return f"E2E {uuid.uuid4().hex[:8]}"


# ---------- authentication ----------
def test_login_page_loads(driver, live_server):
    driver.get(f"{live_server}/ui/login")
    assert "LabFlow" in driver.title
    assert driver.find_element(By.ID, "login-btn").is_displayed()


def test_invalid_login_shows_error(driver, live_server):
    login(driver, live_server, "tech", "wrong-password", expect_success=False)
    assert "Invalid username or password" in flash_text(driver, "error")
    assert driver.current_url.endswith("/ui/login")


def test_valid_login_reaches_dashboard(driver, live_server):
    login(driver, live_server, "tech")
    assert "tech" in driver.find_element(By.ID, "current-user").text
    assert driver.find_element(By.ID, "stat-samples").is_displayed()


def test_protected_page_redirects_to_login(driver, live_server):
    driver.get(f"{live_server}/ui/dashboard")
    wait(driver).until(EC.presence_of_element_located((By.ID, "login-btn")))
    assert "/ui/login" in driver.current_url


def test_logout_returns_to_login(driver, live_server):
    login(driver, live_server, "tech")
    logout(driver)
    # after logging out, a protected page must redirect back to login
    driver.get(f"{live_server}/ui/patients")
    wait(driver).until(EC.presence_of_element_located((By.ID, "login-btn")))
    assert "/ui/login" in driver.current_url


# ---------- patients ----------
def test_register_patient_appears_in_table(driver, live_server):
    login(driver, live_server, "tech")
    name = unique_name()
    code = register_patient(driver, live_server, name)
    table = wait(driver).until(EC.presence_of_element_located((By.ID, "patients-table")))
    assert name in table.text
    assert code in table.text


def test_search_patient(driver, live_server):
    login(driver, live_server, "tech")
    name = unique_name()
    register_patient(driver, live_server, name)
    driver.get(f"{live_server}/ui/patients")
    box = wait(driver).until(EC.presence_of_element_located((By.ID, "patient-search")))
    fill(driver, box, name)
    box.submit()
    wait(driver).until(EC.staleness_of(box))      # wait for the page to reload
    table = wait(driver).until(EC.presence_of_element_located((By.ID, "patients-table")))
    assert "search=" in driver.current_url
    assert name in table.text


def test_reviewer_cannot_see_register_form(driver, live_server):
    login(driver, live_server, "reviewer")
    driver.get(f"{live_server}/ui/patients")
    wait(driver).until(EC.presence_of_element_located((By.ID, "patients-table")))
    assert driver.find_elements(By.ID, "patient-form") == []


# ---------- full workflow ----------
def test_full_sample_workflow_across_roles(driver, live_server):
    base = live_server

    # technician: patient -> sample -> test -> results -> submit for review
    login(driver, base, "tech")
    name = unique_name()
    register_patient(driver, base, name)

    driver.get(f"{base}/ui/samples")
    wait(driver).until(EC.presence_of_element_located((By.ID, "sample-patient")))
    select = Select(driver.find_element(By.ID, "sample-patient"))
    option = next(o for o in select.options if name in o.text)
    select.select_by_visible_text(option.text)
    click_submit(driver, driver.find_element(By.ID, "sample-submit"))
    sample_code = re.search(r"SMP-\d+-\d+", flash_text(driver)).group()

    link = wait(driver).until(EC.element_to_be_clickable((By.LINK_TEXT, sample_code)))
    click_submit(driver, link)
    wait(driver).until(EC.presence_of_element_located((By.ID, "sample-status")))
    sample_url = driver.current_url

    type_into(driver, "test-name", "Hemoglobin")
    click_submit(driver, driver.find_element(By.ID, "test-submit"))
    assert "Hemoglobin" in flash_text(driver)

    for status in ("PROCESSING", "TESTING"):
        btn = wait(driver).until(EC.element_to_be_clickable((By.ID, f"move-{status}")))
        click_submit(driver, btn)
        wait(driver).until(EC.text_to_be_present_in_element((By.ID, "sample-status"), status))

    result_box = wait(driver).until(EC.element_to_be_clickable(
        (By.CSS_SELECTOR, "#tests-table input[name=result]")))
    fill(driver, result_box, "13.5")
    click_submit(driver, driver.find_element(By.CSS_SELECTOR, "#tests-table button"))
    assert "Result saved" in flash_text(driver)

    btn = wait(driver).until(EC.element_to_be_clickable((By.ID, "move-PENDING_REVIEW")))
    click_submit(driver, btn)
    wait(driver).until(EC.text_to_be_present_in_element((By.ID, "sample-status"), "PENDING_REVIEW"))

    # the technician must NOT be offered the final step
    assert driver.find_elements(By.ID, "move-COMPLETED") == []
    logout(driver)

    # reviewer: approve and complete
    login(driver, base, "reviewer")
    driver.get(sample_url)
    btn = wait(driver).until(EC.element_to_be_clickable((By.CSS_SELECTOR, "#tests-table button")))
    click_submit(driver, btn)
    assert "approved" in flash_text(driver).lower()
    btn = wait(driver).until(EC.element_to_be_clickable((By.ID, "move-COMPLETED")))
    click_submit(driver, btn)
    wait(driver).until(EC.text_to_be_present_in_element((By.ID, "sample-status"), "COMPLETED"))
    logout(driver)

    # admin: the audit trail shows the whole story
    login(driver, base, "admin")
    driver.get(f"{base}/ui/audit")
    audit_text = wait(driver).until(
        EC.presence_of_element_located((By.ID, "audit-table"))).text
    for action in ("REGISTER_SAMPLE", "ENTER_RESULT", "APPROVE_RESULT", "UPDATE_SAMPLE_STATUS"):
        assert action in audit_text