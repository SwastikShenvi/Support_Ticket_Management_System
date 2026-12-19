import pytest
from models import User, SupportTicket
from auth import hash_password
import cache

USER = {'name': 'Asha Rao', 'email': 'asha@example.com', 'password': 'Support@123'}

def create_ticket(client, ticket_data):
    response = client.post('/tickets', json=ticket_data)
    assert response.status_code == 201, response.text
    return response.json()['id']

def test_registration(client):
    response = client.post('/register', json=USER)
    assert response.status_code == 201
    assert response.json()['role'] == 'user'
    assert 'password' not in response.json()
    assert client.post('/register', json=USER).status_code == 409

def test_email_normalization(client):
    assert client.post('/register', json={**USER, 'email': 'ASHA@EXAMPLE.COM'}).status_code == 201
    assert client.post('/register', json=USER).status_code == 409
    assert client.post('/login', json={'email': 'ASHA@EXAMPLE.COM', 'password': USER['password']}).status_code == 200

def test_login_success(client):
    client.post('/register', json=USER)
    response = client.post('/login', json={'email': USER['email'], 'password': USER['password']})
    assert response.status_code == 200
    assert response.json()['message'] == 'Login successful'
    assert response.json()['role'] == 'user'
    assert response.json()['user']['email'] == USER['email']
    assert 'password' not in response.json()['user']
    assert client.get('/dashboard').status_code == 200

def test_login_failure(client):
    assert client.post('/login', json={'email': 'missing@example.com', 'password': 'bad'}).status_code == 401

def test_create_ticket(logged_in, ticket_data):
    response = logged_in.post('/tickets', json=ticket_data)
    assert response.status_code == 201
    assert response.json()['status'] == 'Open'

def test_list_own_tickets(logged_in, ticket_data):
    create_ticket(logged_in, ticket_data)
    response = logged_in.get('/tickets')
    assert response.status_code == 200
    assert len(response.json()) == 1

def test_get_ticket(logged_in, ticket_data):
    ticket_id = create_ticket(logged_in, ticket_data)
    response = logged_in.get(f'/tickets/{ticket_id}')
    assert response.status_code == 200
    assert response.json()['title'] == ticket_data['title']

def test_put_ticket(logged_in, ticket_data):
    ticket_id = create_ticket(logged_in, ticket_data)
    response = logged_in.put(f'/tickets/{ticket_id}', json={**ticket_data, 'priority': 'High'})
    assert response.status_code == 200
    assert response.json()['priority'] == 'High'

def test_patch_ticket(logged_in, ticket_data):
    ticket_id = create_ticket(logged_in, ticket_data)
    response = logged_in.patch(f'/tickets/{ticket_id}', json={'priority': 'High'})
    assert response.status_code == 200
    assert response.json()['description'] == ticket_data['description']

def test_delete_ticket(logged_in, ticket_data):
    ticket_id = create_ticket(logged_in, ticket_data)
    assert logged_in.delete(f'/tickets/{ticket_id}').status_code == 200
    assert logged_in.get(f'/tickets/{ticket_id}').status_code == 404

def test_unauthenticated(client):
    response = client.get('/dashboard')
    assert response.status_code == 401
    assert response.json() == {'detail': 'Authentication required'}

def test_cross_user_forbidden(logged_in, ticket_data):
    ticket_id = create_ticket(logged_in, ticket_data)
    assert logged_in.post('/login', json={'email': 'other@example.com', 'password': 'OtherPass123'}).status_code == 200
    response = logged_in.get(f'/tickets/{ticket_id}')
    assert response.status_code == 403
    assert response.json()['detail'].startswith('You do not have permission')

def test_user_cannot_access_admin(logged_in):
    assert logged_in.get('/admin/dashboard').status_code == 403
    assert logged_in.get('/admin/users').status_code == 403

def test_admin_access(client):
    client.post('/register', json=USER)
    assert client.post('/login', json={'email': 'admin@example.com', 'password': 'AdminPass123'}).status_code == 200
    assert client.get('/admin/dashboard').status_code == 200
    assert len(client.get('/admin/users').json()) == 3
    assert client.get('/admin/tickets').status_code == 200

def test_logout(logged_in):
    assert logged_in.post('/logout').status_code == 200
    assert logged_in.get('/dashboard').status_code == 401
    assert logged_in.post('/logout').status_code == 200  # Preserve idempotent-style logout.

@pytest.mark.parametrize('body', [
    {'name': 'Asha', 'email': 'bad-email', 'password': 'Support@123'},
    {'email': 'asha@example.com', 'password': 'Support@123'},
    {'name': '', 'email': 'asha@example.com', 'password': 'Support@123'},
    {'name': 'Asha', 'email': 'asha@example.com', 'password': 'short'},
    {'name': 'Asha', 'email': 'asha@example.com', 'password': 'Support@123', 'role': 'admin'},
])
def test_registration_validation(client, body):
    assert client.post('/register', json=body).status_code == 422

@pytest.mark.parametrize('changes', [
    {'title': None}, {'description': ''}, {'priority': 'Urgent'},
    {'category': 'Accounts'}, {'title': ''},
])
def test_ticket_validation(logged_in, ticket_data, changes):
    assert logged_in.post('/tickets', json={**ticket_data, **changes}).status_code == 422

def test_not_found(logged_in, ticket_data):
    assert logged_in.get('/tickets/9999').status_code == 404
    assert logged_in.put('/tickets/9999', json=ticket_data).status_code == 404
    assert logged_in.delete('/tickets/9999').status_code == 404

def test_admin_patch_and_delete(logged_in, ticket_data):
    ticket_id = create_ticket(logged_in, ticket_data)
    assert logged_in.patch(f'/admin/tickets/{ticket_id}', json={'status': 'Resolved'}).status_code == 403
    assert logged_in.post('/login', json={'email': 'admin@example.com', 'password': 'AdminPass123'}).status_code == 200
    response = logged_in.patch(f'/admin/tickets/{ticket_id}', json={'status': 'Resolved', 'priority': 'High'})
    assert response.status_code == 200
    assert response.json()['status'] == 'Resolved'
    assert logged_in.delete(f'/tickets/{ticket_id}').status_code == 200

def test_cache_invalidation(logged_in, ticket_data):
    assert logged_in.get('/tickets').json() == []
    ticket_id = create_ticket(logged_in, ticket_data)
    assert len(logged_in.get('/tickets').json()) == 1
    assert logged_in.put(f'/tickets/{ticket_id}', json={**ticket_data, 'priority': 'High'}).status_code == 200
    assert logged_in.get('/tickets').json()[0]['priority'] == 'High'
    assert logged_in.patch(f'/tickets/{ticket_id}', json={'priority': 'Low'}).status_code == 200
    assert logged_in.get('/tickets').json()[0]['priority'] == 'Low'
    assert logged_in.delete(f'/tickets/{ticket_id}').status_code == 200
    assert logged_in.get('/tickets').json() == []

def test_admin_patch_invalidates_owner_cache(logged_in, ticket_data):
    ticket_id = create_ticket(logged_in, ticket_data)
    logged_in.get('/tickets')
    assert logged_in.post('/login', json={'email': 'admin@example.com', 'password': 'AdminPass123'}).status_code == 200
    assert logged_in.patch(f'/admin/tickets/{ticket_id}', json={'status': 'Resolved'}).status_code == 200
    assert logged_in.post('/login', json={'email': USER['email'], 'password': USER['password']}).status_code == 200
    assert logged_in.get('/tickets').json()[0]['status'] == 'Resolved'

def test_cache_custom_ttl(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(cache, 'monotonic', lambda: clock[0])
    cache.set(123, ['ticket'], ttl_seconds=2)
    assert cache.get(123) == ['ticket']
    clock[0] += 3
    assert cache.get(123) is None

def test_inactive_user_cannot_login(context):
    client, session_factory = context
    with session_factory() as db:
        user = db.query(User).filter(User.email == 'other@example.com').one()
        user.is_active = False
        db.commit()
    assert client.post('/login', json={'email': 'other@example.com', 'password': 'OtherPass123'}).status_code == 401

def test_dashboard_counts(logged_in, ticket_data):
    create_ticket(logged_in, ticket_data)
    stats = logged_in.get('/dashboard')
    assert stats.status_code == 200
    assert stats.json()['total_tickets'] == 1
    assert stats.json()['open_tickets'] == 1
    assert len(stats.json()['recent_tickets']) == 1

def test_admin_ticket_owner_eager_loaded(logged_in, ticket_data):
    create_ticket(logged_in, ticket_data)
    logged_in.post('/login', json={'email': 'admin@example.com', 'password': 'AdminPass123'})
    response = logged_in.get('/admin/tickets')
    assert response.status_code == 200
    assert response.json()[0]['owner']['email'] == USER['email']