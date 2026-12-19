
import os
from typing import List
from dotenv import load_dotenv
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from sqlalchemy.orm import Session

# Load environment variables from .env
load_dotenv()

from database import Base, engine, get_db, SessionLocal
import models
import schemas
import crud
import cache
from auth import hash_password, verify_password, get_current_user, require_admin, require_normal_user, seed_admin_user
from logging_config import logger

secret = os.environ.get('SESSION_SECRET_KEY')

if not secret or len(secret) < 32:
    raise RuntimeError('Set SESSION_SECRET_KEY to a random string of at least 32 characters')


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_admin_user(db)
    yield


app = FastAPI(
    title='Online Support Ticket Management System',
    version='1.0.0',
    lifespan=lifespan
)

app.add_middleware(
    SessionMiddleware,
    secret_key=secret,
    same_site='lax',
    https_only=os.getenv('SESSION_HTTPS_ONLY', 'false').lower() == 'true'
)


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    logger.warning('Invalid request data at %s %s', request.method, request.url.path)
    errors = [{'loc': list(e['loc']), 'msg': e['msg'], 'type': e['type']} for e in exc.errors()]
    return JSONResponse(status_code=422, content={'detail': errors})


@app.exception_handler(HTTPException)
async def http_handler(request: Request, exc: HTTPException):
    if exc.status_code in (401, 403, 404):
        logger.warning('HTTP %s at %s %s', exc.status_code, request.method, request.url.path)
    return JSONResponse(status_code=exc.status_code, content={'detail': exc.detail}, headers=exc.headers)


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_handler(request: Request, exc: SQLAlchemyError):
    logger.error('Database exception at %s %s: %s', request.method, request.url.path, type(exc).__name__)
    return JSONResponse(status_code=500, content={'detail': 'An unexpected error occurred'})


@app.exception_handler(Exception)
async def unexpected_handler(request: Request, exc: Exception):
    logger.error('Unexpected application exception at %s: %s', request.url.path, type(exc).__name__)
    return JSONResponse(status_code=500, content={'detail': 'An unexpected error occurred'})


def safe_db(operation, db=None):
    try:
        return operation()
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        if db is not None:
            db.rollback()
        logger.error('Database operation failed: %s', type(exc).__name__)
        raise HTTPException(status_code=500, detail='An unexpected error occurred') from None
    except Exception as exc:
        if db is not None:
            db.rollback()
        logger.error('Unexpected application exception: %s', type(exc).__name__)
        raise HTTPException(status_code=500, detail='An unexpected error occurred') from None


def permitted(ticket, user):
    if ticket is None:
        raise HTTPException(status_code=404, detail='Ticket not found')
    if user.role != 'admin' and ticket.user_id != user.id:
        logger.warning('Forbidden ticket access: user_id=%s ticket_id=%s', user.id, ticket.id)
        raise HTTPException(status_code=403, detail='You do not have permission to access this resource')
    return ticket


@app.post('/register', response_model=schemas.UserResponse, status_code=201)
def register(data: schemas.UserRegister, db: Session = Depends(get_db)):
    def action():
        email = crud.normalize_email(data.email)
        if crud.get_user_by_email(db, email):
            logger.warning('Duplicate registration attempt')
            raise HTTPException(status_code=409, detail='Email already registered')
        try:
            user = crud.create_user(db, data.name, email, hash_password(data.password))
        except IntegrityError:
            db.rollback()
            raise HTTPException(status_code=409, detail='Email already registered')
        logger.info('New user registered id=%s', user.id)
        return user
    return safe_db(action, db)


@app.post('/login')
def login(data: schemas.UserLogin, request: Request, db: Session = Depends(get_db)):
    def action():
        user = crud.get_user_by_email(db, data.email)
        if not user or not verify_password(data.password, user.password) or not user.is_active:
            logger.warning('Invalid login credentials or inactive account')
            raise HTTPException(status_code=401, detail='Invalid email or password')
        request.session.clear()
        request.session.update({'user_id': user.id, 'role': user.role})
        logger.info('User logged in successfully id=%s', user.id)
        return {
            'message': 'Login successful',
            'role': user.role,
            'user': schemas.UserResponse.model_validate(user).model_dump(mode='json')
        }
    return safe_db(action, db)


@app.post('/logout')
def logout(request: Request):
    uid = request.session.get('user_id')
    request.session.clear()
    logger.info('User logged out id=%s', uid)
    return {'message': 'Logout successful'}


@app.post('/tickets', response_model=schemas.TicketResponse, status_code=201)
def create_ticket(data: schemas.TicketCreate, user=Depends(require_normal_user), db: Session = Depends(get_db)):
    def action():
        ticket = crud.create_ticket(db, data.model_dump(), user.id)
        cache.invalidate(user.id)
        logger.info('Ticket created successfully id=%s', ticket.id)
        return ticket
    return safe_db(action, db)


@app.get('/tickets', response_model=List[schemas.TicketResponse])
def list_tickets(user=Depends(get_current_user), db: Session = Depends(get_db)):
    def action():
        if user.role == 'admin':
            result = crud.all_tickets(db)
        else:
            result = cache.get(user.id)
            if result is None:
                result = [schemas.TicketResponse.model_validate(t) for t in crud.list_tickets(db, user.id)]
                cache.set(user.id, result)
        logger.info('Tickets retrieved user=%s', user.id)
        return result
    return safe_db(action, db)


@app.get('/tickets/{ticket_id}', response_model=schemas.TicketResponse)
def get_ticket(ticket_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    def action():
        ticket = permitted(crud.get_ticket(db, ticket_id), user)
        logger.info('Ticket retrieved id=%s', ticket.id)
        return ticket
    return safe_db(action, db)


@app.put('/tickets/{ticket_id}', response_model=schemas.TicketResponse)
def put_ticket(ticket_id: int, data: schemas.TicketUpdate, user=Depends(get_current_user), db: Session = Depends(get_db)):
    def action():
        ticket = permitted(crud.get_ticket(db, ticket_id), user)
        result = crud.update_ticket(db, ticket, data.model_dump())
        cache.invalidate(ticket.user_id)
        logger.info('Ticket updated via PUT id=%s', ticket.id)
        return result
    return safe_db(action, db)


@app.patch('/tickets/{ticket_id}', response_model=schemas.TicketResponse)
def patch_ticket(ticket_id: int, data: schemas.TicketPatch, user=Depends(get_current_user), db: Session = Depends(get_db)):
    def action():
        ticket = permitted(crud.get_ticket(db, ticket_id), user)
        changes = data.model_dump(exclude_unset=True)
        if any(v is None for v in changes.values()):
            raise HTTPException(status_code=422, detail='Fields cannot be null')
        result = crud.update_ticket(db, ticket, changes)
        cache.invalidate(ticket.user_id)
        logger.info('Ticket updated via PATCH id=%s', ticket.id)
        return result
    return safe_db(action, db)


@app.delete('/tickets/{ticket_id}')
def remove_ticket(ticket_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    def action():
        ticket = permitted(crud.get_ticket(db, ticket_id), user)
        owner_id = ticket.user_id
        crud.delete_ticket(db, ticket)
        cache.invalidate(owner_id)
        logger.info('Ticket deleted successfully id=%s', ticket_id)
        return {'message': 'Ticket deleted successfully'}
    return safe_db(action, db)


@app.get('/dashboard', response_model=schemas.DashboardResponse)
def dashboard(user=Depends(require_normal_user), db: Session = Depends(get_db)):
    def action():
        stats = crud.statistics(db, user.id)
        stats.pop('closed_tickets')
        return {
            'user_id': user.id,
            'user_name': user.name,
            'welcome_message': f'Welcome, {user.name}',
            'recent_tickets': crud.list_tickets(db, user.id)[:5],
            **stats
        }
    return safe_db(action, db)


@app.get('/admin/dashboard', response_model=schemas.AdminDashboardResponse)
def admin_dashboard(admin=Depends(require_admin), db: Session = Depends(get_db)):
    return safe_db(lambda: {'total_users': len(crud.all_users(db)), **crud.statistics(db)}, db)


@app.get('/admin/users', response_model=List[schemas.UserResponse])
def admin_users(admin=Depends(require_admin), db: Session = Depends(get_db)):
    return safe_db(lambda: crud.all_users(db), db)


@app.get('/admin/tickets', response_model=List[schemas.AdminTicketResponse])
def admin_tickets(admin=Depends(require_admin), db: Session = Depends(get_db)):
    return safe_db(lambda: crud.all_tickets(db), db)


@app.patch('/admin/tickets/{ticket_id}', response_model=schemas.TicketResponse)
def admin_patch(ticket_id: int, data: schemas.AdminTicketPatch, admin=Depends(require_admin), db: Session = Depends(get_db)):
    def action():
        ticket = permitted(crud.get_ticket(db, ticket_id), admin)
        changes = data.model_dump(exclude_unset=True)
        if any(v is None for v in changes.values()):
            raise HTTPException(status_code=422, detail='Fields cannot be null')
        result = crud.update_ticket(db, ticket, changes)
        cache.invalidate(ticket.user_id)
        logger.info('Administrator updated ticket status/priority id=%s admin=%s', ticket.id, admin.id)
        return result
    return safe_db(action, db)
