import pytest
from app import create_app, db
from app.models import User

@pytest.fixture()
def app(tmp_path):
    app = create_app()
    app.config.update(TESTING=True, WTF_CSRF_ENABLED=False, SQLALCHEMY_DATABASE_URI=f"sqlite:///{tmp_path/'test.db'}", SESSION_COOKIE_SECURE=False)
    with app.app_context():
        db.create_all()
        organizer = User(name="Organizer", email="org@test.local", role="organizer")
        organizer.set_password("password123")
        participant = User(name="Participant", email="p@test.local", role="participant")
        participant.set_password("password123")
        db.session.add_all([organizer, participant])
        db.session.commit()
    yield app
    with app.app_context():
        db.drop_all()

@pytest.fixture()
def client(app):
    return app.test_client()

def test_home_page(client):
    assert client.get("/").status_code == 200

def test_registration_page(client):
    assert client.get("/register").status_code == 200

def test_login_page(client):
    assert client.get("/login").status_code == 200

def test_dashboard_requires_login(client):
    response = client.get("/dashboard")
    assert response.status_code in (302, 401)
