from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from database import Base

def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)

class User(Base):
    __tablename__ = 'Users'
    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default='user')
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=now, nullable=False)
    tickets = relationship('SupportTicket', back_populates='owner', cascade='all, delete-orphan')

class SupportTicket(Base):
    __tablename__ = 'SupportTickets'
    id = Column(Integer, primary_key=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    category = Column(String(30), nullable=False)
    priority = Column(String(20), nullable=False)
    status = Column(String(30), nullable=False, default='Open')
    created_at = Column(DateTime, default=now, nullable=False)
    updated_at = Column(DateTime, default=now, onupdate=now, nullable=False)
    user_id = Column(Integer, ForeignKey('Users.id'), nullable=False, index=True)
    owner = relationship('User', back_populates='tickets')
