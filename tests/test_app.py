import pytest
import json
from app import create_app, db
from config import TestConfig

@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        from app.services.seed import seed_admin
        seed_admin()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

def _login(client, username='admin', password='Admin@1234'):
    resp = client.post('/api/auth/login', json={'username': username, 'password': password})
    return resp.get_json()['token']

# ---- Auth tests ----
class TestAuth:
    def test_register_success(self, client):
        r = client.post('/api/auth/register', json={
            'username': 'testuser', 'email': 'test@test.com', 'password': 'pass123'
        })
        assert r.status_code == 201
        assert 'token' in r.get_json()

    def test_register_duplicate_username(self, client):
        client.post('/api/auth/register', json={
            'username': 'dup', 'email': 'a@a.com', 'password': 'pass'
        })
        r = client.post('/api/auth/register', json={
            'username': 'dup', 'email': 'b@b.com', 'password': 'pass'
        })
        assert r.status_code == 409

    def test_login_success(self, client):
        r = client.post('/api/auth/login', json={'username': 'admin', 'password': 'Admin@1234'})
        assert r.status_code == 200
        assert 'token' in r.get_json()

    def test_login_wrong_password(self, client):
        r = client.post('/api/auth/login', json={'username': 'admin', 'password': 'wrong'})
        assert r.status_code == 401

    def test_missing_fields(self, client):
        r = client.post('/api/auth/login', json={'username': 'admin'})
        assert r.status_code == 400

# ---- Access Control tests ----
class TestAccessControl:
    def test_viewer_cannot_create_record(self, client):
        # Register viewer
        client.post('/api/auth/register', json={
            'username': 'viewer1', 'email': 'v@v.com', 'password': 'pass'
        })
        token = _login(client, 'viewer1', 'pass')
        r = client.post('/api/records/', json={
            'amount': 100, 'type': 'income', 'category': 'Salary', 'date': '2024-01-01'
        }, headers={'Authorization': f'Bearer {token}'})
        assert r.status_code == 403

    def test_admin_can_create_record(self, client):
        token = _login(client)
        r = client.post('/api/records/', json={
            'amount': 500, 'type': 'income', 'category': 'Sales', 'date': '2024-03-15'
        }, headers={'Authorization': f'Bearer {token}'})
        assert r.status_code == 201

    def test_unauthenticated_cannot_access(self, client):
        r = client.get('/api/records/')
        assert r.status_code == 401

# ---- Record CRUD tests ----
class TestRecords:
    def _create_record(self, client, token, **overrides):
        payload = {'amount': 1000, 'type': 'income', 'category': 'Test', 'date': '2024-06-01'}
        payload.update(overrides)
        return client.post('/api/records/', json=payload,
                           headers={'Authorization': f'Bearer {token}'})

    def test_create_and_read(self, client):
        token = _login(client)
        r = self._create_record(client, token)
        assert r.status_code == 201
        rid = r.get_json()['record']['id']

        r2 = client.get(f'/api/records/{rid}', headers={'Authorization': f'Bearer {token}'})
        assert r2.status_code == 200
        assert r2.get_json()['amount'] == 1000.0

    def test_update_record(self, client):
        token = _login(client)
        rid = self._create_record(client, token).get_json()['record']['id']
        r = client.put(f'/api/records/{rid}', json={'amount': 2000},
                       headers={'Authorization': f'Bearer {token}'})
        assert r.status_code == 200
        assert r.get_json()['record']['amount'] == 2000.0

    def test_soft_delete(self, client):
        token = _login(client)
        rid = self._create_record(client, token).get_json()['record']['id']
        client.delete(f'/api/records/{rid}', headers={'Authorization': f'Bearer {token}'})
        r = client.get(f'/api/records/{rid}', headers={'Authorization': f'Bearer {token}'})
        assert r.status_code == 404

    def test_invalid_record_type(self, client):
        token = _login(client)
        r = self._create_record(client, token, type='invalid')
        assert r.status_code == 400

    def test_filter_by_type(self, client):
        token = _login(client)
        self._create_record(client, token, type='income')
        self._create_record(client, token, type='expense', amount=50)
        r = client.get('/api/records/?type=income', headers={'Authorization': f'Bearer {token}'})
        data = r.get_json()
        assert all(rec['type'] == 'income' for rec in data['records'])

# ---- Dashboard tests ----
class TestDashboard:
    def test_summary(self, client):
        token = _login(client)
        client.post('/api/records/', json={
            'amount': 1000, 'type': 'income', 'category': 'Job', 'date': '2024-01-01'
        }, headers={'Authorization': f'Bearer {token}'})
        client.post('/api/records/', json={
            'amount': 400, 'type': 'expense', 'category': 'Rent', 'date': '2024-01-05'
        }, headers={'Authorization': f'Bearer {token}'})
        r = client.get('/api/dashboard/summary', headers={'Authorization': f'Bearer {token}'})
        data = r.get_json()
        assert data['total_income'] == 1000.0
        assert data['total_expenses'] == 400.0
        assert data['net_balance'] == 600.0

    def test_recent_activity(self, client):
        token = _login(client)
        r = client.get('/api/dashboard/recent', headers={'Authorization': f'Bearer {token}'})
        assert r.status_code == 200
        assert isinstance(r.get_json(), list)
