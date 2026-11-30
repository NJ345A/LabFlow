from sqlalchemy import select
from sqlalchemy.orm import Session
from .models import User
from .security import hash_password

DEMO_USERS = [
    ("admin", "admin123", "admin"),
    ("tech", "tech123", "technician"),
    ("reviewer", "review123", "reviewer"),
]


def seed_users(db: Session) -> None:
    if db.scalar(select(User).limit(1)) is not None:
        return  # already seeded
    for username, password, role in DEMO_USERS:
        db.add(User(username=username, password_hash=hash_password(password), role=role))
    db.commit()