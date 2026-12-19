import os

os.environ.setdefault('SESSION_SECRET_KEY', 'test-only-secret-key-which-is-long-enough')
# Avoid accidental admin seeding during tests.
os.environ.pop('ADMIN_EMAIL', None)
os.environ.pop('ADMIN_PASSWORD', None)

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from database import Base, get_db
from main import app
from models import User
from auth import hash_password
import cache

@pytest.fixture
def context():
    engine = create_engine('sqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_db():
        with session_factory() as db:
            yield db

    app.dependency_overrides[get_db] = override_db
    cache.clear()
    with session_factory() as db:
        db.add_all([
            User(name='Admin', email='admin@example.com', password=hash_password('AdminPass123'), role='admin'),
            User(name='Other', email='other@example.com', password=hash_password('OtherPass123'), role='user'),
        ])
        db.commit()
    # Deliberately do not enter TestClient as a context manager: that would run
    # main.lifespan against the real engine, bypassing the get_db override.
    client = TestClient(app, raise_server_exceptions=False)
    try:
        yield client, session_factory
    finally:
        client.close()
        app.dependency_overrides.clear()
        cache.clear()
        engine.dispose()

@pytest.fixture
def client(context):
    return context[0]

@pytest.fixture
def logged_in(client):
    assert client.post('/register', json={
        'name': 'Asha Rao', 'email': 'asha@example.com', 'password': 'Support@123'
    }).status_code == 201
    assert client.post('/login', json={
        'email': 'asha@example.com', 'password': 'Support@123'
    }).status_code == 200
    return client

@pytest.fixture
def ticket_data():
    return {'title': 'Email issue', 'description': 'Cannot open email',
            'category': 'Technical', 'priority': 'Medium'}
