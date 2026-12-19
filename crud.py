from sqlalchemy import func, select
from sqlalchemy.orm import joinedload
from models import User, SupportTicket, now

def normalize_email(email):
    return str(email).strip().lower()

def get_user_by_email(db, email):
    return db.scalar(select(User).where(func.lower(User.email) == normalize_email(email)))

def _commit_refresh(db, obj):
    try:
        db.commit()
        db.refresh(obj)
    except Exception:
        db.rollback()
        raise
    return obj

def create_user(db, name, email, password, role='user'):
    user = User(name=name, email=normalize_email(email), password=password, role=role)
    try:
        db.add(user)
        return _commit_refresh(db, user)
    except Exception:
        db.rollback()
        raise

def create_ticket(db, data, user_id):
    ticket = SupportTicket(**data, user_id=user_id)
    try:
        db.add(ticket)
        return _commit_refresh(db, ticket)
    except Exception:
        db.rollback()
        raise

def get_ticket(db, ticket_id):
    return db.get(SupportTicket, ticket_id)

def list_tickets(db, user_id):
    return db.scalars(select(SupportTicket).where(SupportTicket.user_id == user_id)
                      .order_by(SupportTicket.id.desc())).all()

def all_tickets(db):
    return db.scalars(select(SupportTicket).options(joinedload(SupportTicket.owner))
                      .order_by(SupportTicket.id.desc())).all()

def all_users(db):
    return db.scalars(select(User).order_by(User.id)).all()

def update_ticket(db, ticket, changes):
    try:
        for key, value in changes.items():
            setattr(ticket, key, value)
        ticket.updated_at = now()
        return _commit_refresh(db, ticket)
    except Exception:
        db.rollback()
        raise

def delete_ticket(db, ticket):
    try:
        db.delete(ticket)
        db.commit()
    except Exception:
        db.rollback()
        raise

def statistics(db, user_id=None):
    query = select(SupportTicket.status, func.count(SupportTicket.id)).group_by(SupportTicket.status)
    if user_id is not None:
        query = query.where(SupportTicket.user_id == user_id)
    counts = dict(db.execute(query).all())
    return {'total_tickets': sum(counts.values()), 'open_tickets': counts.get('Open', 0),
            'in_progress_tickets': counts.get('In Progress', 0),
            'resolved_tickets': counts.get('Resolved', 0), 'closed_tickets': counts.get('Closed', 0)}
