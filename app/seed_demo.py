"""Fictional demo data. Run with:  python -m app.seed_demo"""
from itertools import cycle

from sqlalchemy import select

from . import models  # noqa: F401
from .database import Base, SessionLocal, engine
from .constants import SampleStatus as S
from .models import Patient, User
from .schemas import PatientCreate, TestCreate
from .seed import seed_users
from .services.patient_service import PatientService
from .services.sample_service import SampleService
from .services.test_service import LabTestService

ORDER = ["REGISTERED", "PROCESSING", "TESTING", "PENDING_REVIEW", "COMPLETED"]

PATIENTS = [  # name, age, gender, contact (all fictional)
    ("Anita Menon", 34, "Female", "9000000001"),
    ("Rahul Nair", 45, "Male", "9000000002"),
    ("Sneha Pillai", 29, "Female", "9000000003"),
    ("Arjun Das", 52, "Male", "9000000004"),
    ("Meera Thomas", 61, "Female", "9000000005"),
    ("Vishnu Kumar", 38, "Male", "9000000006"),
    ("Divya Joseph", 27, "Female", "9000000007"),
    ("Kiran Varma", 47, "Other", "9000000008"),
    ("Lakshmi Iyer", 72, "Female", "9000000009"),
    ("Sanjay Reddy", 41, "Male", "9000000010"),
]

# patient index, sample type, target status, number of tests  (15 samples, 20 tests)
SAMPLES = [
    (0, "blood", "REGISTERED", 1), (1, "urine", "REGISTERED", 1), (2, "blood", "REGISTERED", 1),
    (3, "blood", "PROCESSING", 1), (4, "serum", "PROCESSING", 1), (5, "blood", "PROCESSING", 1),
    (6, "blood", "TESTING", 2), (7, "plasma", "TESTING", 2), (8, "urine", "TESTING", 1),
    (9, "blood", "PENDING_REVIEW", 2), (0, "serum", "PENDING_REVIEW", 1), (1, "blood", "PENDING_REVIEW", 1),
    (2, "blood", "COMPLETED", 2), (3, "urine", "COMPLETED", 1), (4, "blood", "COMPLETED", 2),
]

CATALOG = [  # test name, unit, reference range, demo result
    ("Hemoglobin", "g/dL", "12-16", 13.8), ("Glucose (fasting)", "mg/dL", "70-100", 92.0),
    ("Creatinine", "mg/dL", "0.6-1.2", 0.9), ("WBC count", "10^3/uL", "4-11", 7.2),
    ("Platelets", "10^3/uL", "150-400", 250.0), ("Total cholesterol", "mg/dL", "<200", 185.0),
    ("TSH", "mIU/L", "0.4-4.0", 2.1),
]


def run() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_users(db)
        if db.scalar(select(Patient).limit(1)) is not None:
            print("Database already has patients - skipping demo data.")
            return
        users = {u.role: u for u in db.scalars(select(User))}
        tech, reviewer = users["technician"], users["reviewer"]
        patients_svc, samples_svc, tests_svc = PatientService(db), SampleService(db), LabTestService(db)

        patients = [patients_svc.register_patient(
            tech.id, PatientCreate(name=n, age=a, gender=g, contact=c)) for n, a, g, c in PATIENTS]

        catalog = cycle(CATALOG)
        n_tests = 0
        for p_idx, s_type, target, count in SAMPLES:
            sample = samples_svc.register_sample(tech.id, patients[p_idx].id, s_type)
            tests = []
            for _ in range(count):
                name, unit, ref, value = next(catalog)
                t = tests_svc.create_test(tech.id, TestCreate(
                    sample_id=sample.id, test_name=name, unit=unit, reference_range=ref))
                tests.append((t, value))
                n_tests += 1

            rank = ORDER.index(target)
            if rank >= 1:
                samples_svc.update_status(tech, sample.id, S.PROCESSING)
            if rank >= 2:
                samples_svc.update_status(tech, sample.id, S.TESTING)
                for t, value in (tests if rank >= 3 else tests[:1]):
                    tests_svc.enter_result(tech.id, t.id, value)
            if rank >= 3:
                samples_svc.update_status(tech, sample.id, S.PENDING_REVIEW)
            if rank >= 4:
                for t, _ in tests:
                    tests_svc.approve_result(reviewer.id, t.id)
                samples_svc.update_status(reviewer, sample.id, S.COMPLETED)

        print(f"Created {len(patients)} patients, {len(SAMPLES)} samples, {n_tests} tests.")


if __name__ == "__main__":
    run()