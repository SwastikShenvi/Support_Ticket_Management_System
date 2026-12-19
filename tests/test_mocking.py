from datetime import datetime
from types import SimpleNamespace
from unittest.mock import MagicMock
from fastapi.testclient import TestClient
import crud
from main import app
from database import get_db
from auth import get_current_user, require_normal_user
from logging_config import logger

class FakeTicket:
    def __init__(self, user_id=3):
        self.id = 42
        self.title = 'Mock ticket'
        self.description = 'Mock description'
        self.category = 'Technical'
        self.priority = 'Medium'
        self.status = 'Open'
        self.user_id = user_id
        self.created_at = datetime(2026, 1, 1)
        self.updated_at = datetime(2026, 1, 1)

def test_mock_get_success(logged_in, monkeypatch):
    user_id = logged_in.get('/dashboard').json()['user_id']
    mock = MagicMock(return_value=FakeTicket(user_id))
    monkeypatch.setattr(crud, 'get_ticket', mock)
    response = logged_in.get('/tickets/42')
    assert response.status_code == 200
    assert response.json()['title'] == 'Mock ticket'
    mock.assert_called_once()

def test_mock_get_not_found(logged_in, monkeypatch):
    mock = MagicMock(return_value=None)
    monkeypatch.setattr(crud, 'get_ticket', mock)
    response = logged_in.get('/tickets/42')
    assert response.status_code == 404
    assert response.json() == {'detail': 'Ticket not found'}
    mock.assert_called_once()

def test_mock_post_success(logged_in, ticket_data, monkeypatch):
    user_id = logged_in.get('/dashboard').json()['user_id']
    mock = MagicMock(return_value=FakeTicket(user_id))
    monkeypatch.setattr(crud, 'create_ticket', mock)
    response = logged_in.post('/tickets', json=ticket_data)
    assert response.status_code == 201
    assert response.json()['id'] == 42
    mock.assert_called_once()

def test_mock_exception(logged_in, monkeypatch, caplog):
    mock = MagicMock(side_effect=RuntimeError('controlled test failure'))
    monkeypatch.setattr(crud, 'get_ticket', mock)
    with caplog.at_level('ERROR', logger=logger.name):
        response = logged_in.get('/tickets/42')
    assert response.status_code == 500
    assert response.json() == {'detail': 'An unexpected error occurred'}
    assert 'Unexpected application exception' in caplog.text
    mock.assert_called_once()

def test_mock_db_get_success_and_method_called(client):
    db = MagicMock()
    db.get.return_value = FakeTicket(user_id=1)
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=1, role='user')
    app.dependency_overrides[get_db] = lambda: db
    try:
        response = client.get('/tickets/42')
        assert response.status_code == 200
        assert response.json()['id'] == 42
        db.get.assert_called_once()
    finally:
        app.dependency_overrides.pop(get_current_user, None)
        app.dependency_overrides.pop(get_db, None)

def test_mock_db_get_not_found(client):
    db = MagicMock()
    db.get.return_value = None
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=1, role='user')
    app.dependency_overrides[get_db] = lambda: db
    try:
        assert client.get('/tickets/999').status_code == 404
        db.get.assert_called_once()
    finally:
        app.dependency_overrides.pop(get_current_user, None)
        app.dependency_overrides.pop(get_db, None)

def test_mock_db_add_commit_refresh(client, ticket_data):
    db = MagicMock()
    def fake_refresh(obj):
        obj.id = 42
        obj.status = 'Open'
        obj.created_at = datetime(2026, 1, 1)
        obj.updated_at = datetime(2026, 1, 1)
    db.refresh.side_effect = fake_refresh
    app.dependency_overrides[require_normal_user] = lambda: SimpleNamespace(id=1, role='user')
    app.dependency_overrides[get_db] = lambda: db
    try:
        response = client.post('/tickets', json=ticket_data)
        assert response.status_code == 201, response.text
        assert response.json()['id'] == 42
        db.add.assert_called_once()
        db.commit.assert_called_once()
        db.refresh.assert_called_once()
    finally:
        app.dependency_overrides.pop(require_normal_user, None)
        app.dependency_overrides.pop(get_db, None)

def test_mock_db_commit_failure_rolls_back(client, ticket_data):
    db = MagicMock()
    db.commit.side_effect = RuntimeError('simulated commit failure')
    app.dependency_overrides[require_normal_user] = lambda: SimpleNamespace(id=1, role='user')
    app.dependency_overrides[get_db] = lambda: db
    try:
        response = client.post('/tickets', json=ticket_data)
        assert response.status_code == 500
        assert response.json()['detail'] == 'An unexpected error occurred'
        db.rollback.assert_called()
    finally:
        app.dependency_overrides.pop(require_normal_user, None)
        app.dependency_overrides.pop(get_db, None)

def test_mock_db_dependency_failure(logged_in, ticket_data):
    def broken_db():
        raise RuntimeError('Simulated DB connection failure')
    app.dependency_overrides[get_db] = broken_db
    try:
        error_client = TestClient(app, raise_server_exceptions=False)
        error_client.cookies.update(logged_in.cookies)
        response = error_client.post('/tickets', json=ticket_data)
        assert response.status_code == 500
        assert response.json()['detail'] == 'An unexpected error occurred'
    finally:
        app.dependency_overrides.pop(get_db, None)

