from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from app import db

def utcnow():
    return datetime.now(timezone.utc)

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="participant")
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    checkins = db.relationship("Checkin", backref="participant", lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    venue = db.Column(db.String(160), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    sessions = db.relationship("Session", backref="event", cascade="all, delete-orphan", lazy=True)

class Session(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey("event.id"), nullable=False)
    title = db.Column(db.String(160), nullable=False)
    starts_at = db.Column(db.String(32), nullable=False)
    ends_at = db.Column(db.String(32), nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    access_code = db.Column(db.String(32), unique=True, nullable=False)
    checkins = db.relationship("Checkin", backref="session", lazy=True)

    @property
    def attendance_count(self):
        return Checkin.query.filter_by(session_id=self.id, status="accepted").count()

    @property
    def remaining_seats(self):
        return max(0, self.capacity - self.attendance_count)

class Checkin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("session.id"), nullable=False)
    participant_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    checked_in_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="accepted")
    __table_args__ = (db.UniqueConstraint("session_id", "participant_id", name="uq_session_participant"),)

class AuditEntry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    actor_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    session_id = db.Column(db.Integer, db.ForeignKey("session.id"), nullable=True)
    action = db.Column(db.String(80), nullable=False)
    details = db.Column(db.String(255), nullable=False, default="")
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    actor = db.relationship("User")
    session = db.relationship("Session")
