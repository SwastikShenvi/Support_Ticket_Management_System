import os
from fastapi import Depends, HTTPException, Request
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from database import get_db
from logging_config import logger
from models import User

pwd_context = CryptContext(schemes=['bcrypt'], deprecated='auto')

def hash_password(password):
    return pwd_context.hash(password)

def verify_password(plain, hashed):
    return pwd_context.verify(plain, hashed)

def get_current_user(request: Request, db: Session = Depends(get_db)):
    uid, role = request.session.get('user_id'), request.session.get('role')
    if type(uid) is not int or role not in ('user', 'admin'):
        request.session.clear()
        logger.warning('Missing or malformed authentication session')
        raise HTTPException(401, 'Authentication required')
    user = db.get(User, uid)
    if not user or not user.is_active or user.role != role:
        request.session.clear()
        logger.warning('Invalid, inactive or stale session user_id=%s', uid)
        raise HTTPException(401, 'Authentication required')
    return user

def require_admin(user: User = Depends(get_current_user)):
    if user.role != 'admin':
        logger.warning('Forbidden admin operation user_id=%s', user.id)
        raise HTTPException(403, 'You do not have permission to access this resource')
    return user

def require_normal_user(user: User = Depends(get_current_user)):
    if user.role != 'user':
        logger.warning('Forbidden user operation user_id=%s', user.id)
        raise HTTPException(403, 'You do not have permission to access this resource')
    return user

def seed_admin_user(db):
    email = os.getenv('ADMIN_EMAIL', '').strip().lower()
    password = os.getenv('ADMIN_PASSWORD', '')
    if not email and not password:
        logger.info('Automatic admin seeding skipped; manual admin_seed.py remains available')
        return
    if not email or len(password) < 8:
        raise RuntimeError('Configure both ADMIN_EMAIL and ADMIN_PASSWORD (minimum 8 characters)')
    if db.query(User).filter(User.email == email).first():
        return
    try:
        db.add(User(name=os.getenv('ADMIN_NAME', 'Administrator'), email=email,
                    password=hash_password(password), role='admin', is_active=True))
        db.commit()
        logger.info('Administrator account seeded')
    except Exception:
        db.rollback()
        raise


