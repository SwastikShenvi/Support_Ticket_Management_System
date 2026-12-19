import os
from database import Base, engine, SessionLocal
import models
import crud
from auth import hash_password

def main():
    email = os.environ.get('ADMIN_EMAIL', '').strip().lower()
    password = os.environ.get('ADMIN_PASSWORD', '')
    if not email or len(password) < 8:
        raise SystemExit('Set ADMIN_EMAIL and ADMIN_PASSWORD (at least 8 characters)')
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if crud.get_user_by_email(db, email):
            raise SystemExit('Email already exists; no changes made')
        user = crud.create_user(db, os.getenv('ADMIN_NAME', 'Administrator'), email,
                                hash_password(password), role='admin')
        print(f'Admin created with id={user.id}')

if __name__ == '__main__':
    main()
