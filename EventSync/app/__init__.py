from flask import Flask
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from flask_sqlalchemy import SQLAlchemy
from config import Config

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    if app.config["SQLALCHEMY_DATABASE_URI"].startswith("sqlite"):
        app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"connect_args": {"check_same_thread": False}}
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    csrf.init_app(app)

    from app.models import User, Event, Session, Checkin, AuditEntry

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    from app.auth import auth_bp
    from app.routes import main_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)

    @app.cli.command("init-db")
    def init_db():
        db.create_all()
        print("Database tables created.")

    @app.cli.command("seed-demo")
    def seed_demo():
        db.create_all()
        if not User.query.filter_by(email="organizer@eventsync.demo").first():
            organizer = User(name="Demo Organizer", email="organizer@eventsync.demo", role="organizer")
            organizer.set_password("Organizer123!")
            participant = User(name="Demo Participant", email="participant@eventsync.demo", role="participant")
            participant.set_password("Participant123!")
            db.session.add_all([organizer, participant])
            db.session.flush()
            event = Event(title="Campus Innovation Workshop", description="A sample workshop for testing live check-in.", venue="Main Auditorium")
            db.session.add(event)
            db.session.flush()
            session = Session(event_id=event.id, title="Opening Session", starts_at="2027-01-15 09:00", ends_at="2027-01-15 10:30", capacity=40, access_code="OPEN2027")
            db.session.add(session)
            db.session.commit()
            print("Demo users created. Organizer: organizer@eventsync.demo / Organizer123! Participant: participant@eventsync.demo / Participant123!")
        else:
            print("Demo data already exists.")

    return app
