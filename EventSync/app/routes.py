from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, abort
from flask_login import login_required, current_user
from sqlalchemy.exc import IntegrityError
from app import db
from app.models import Event, Session, Checkin, AuditEntry

main_bp = Blueprint("main", __name__)

def organizer_required():
    if current_user.role != "organizer":
        abort(403)

def audit(action, details="", session_id=None):
    db.session.add(AuditEntry(actor_id=current_user.id, session_id=session_id, action=action, details=details[:255]))

@main_bp.get("/")
def index():
    return render_template("index.html")

@main_bp.get("/dashboard")
@login_required
def dashboard():
    sessions = Session.query.order_by(Session.starts_at.asc()).all()
    return render_template("dashboard.html", sessions=sessions)

@main_bp.route("/organizer/events/new", methods=["GET", "POST"])
@login_required
def create_event():
    organizer_required()
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        venue = request.form.get("venue", "").strip()
        description = request.form.get("description", "").strip()
        session_title = request.form.get("session_title", "").strip()
        starts_at = request.form.get("starts_at", "").strip()
        ends_at = request.form.get("ends_at", "").strip()
        code = request.form.get("access_code", "").strip().upper()
        try:
            capacity = int(request.form.get("capacity", "0"))
            start_dt = datetime.fromisoformat(starts_at)
            end_dt = datetime.fromisoformat(ends_at)
            valid = bool(title and venue and session_title and code and capacity > 0 and end_dt > start_dt)
        except (ValueError, TypeError):
            valid = False
        if not valid:
            flash("Check all fields. Capacity must be positive and the end must be after the start.", "error")
        elif Session.query.filter_by(access_code=code).first():
            flash("That session code is already in use. Choose another.", "error")
        else:
            event = Event(title=title, venue=venue, description=description)
            db.session.add(event)
            db.session.flush()
            session = Session(event_id=event.id, title=session_title, starts_at=starts_at, ends_at=ends_at, capacity=capacity, access_code=code)
            db.session.add(session)
            audit("Created event/session", title, session_id=None)
            db.session.commit()
            flash("Event and session published.", "success")
            return redirect(url_for("main.dashboard"))
    return render_template("create_event.html")

@main_bp.post("/check-in")
@login_required
def checkin():
    code = request.form.get("access_code", "").strip().upper()
    session = Session.query.filter_by(access_code=code).with_for_update().first()
    if not session:
        flash("Session code was not found.", "error")
        return redirect(url_for("main.dashboard"))
    now = datetime.now()
    try:
        start = datetime.fromisoformat(session.starts_at)
        end = datetime.fromisoformat(session.ends_at)
    except ValueError:
        flash("This session has an invalid schedule. Contact the organizer.", "error")
        return redirect(url_for("main.dashboard"))
    if now < start or now > end:
        flash("Check-in is only available during the session time.", "error")
        return redirect(url_for("main.dashboard"))
    if Checkin.query.filter_by(session_id=session.id, participant_id=current_user.id, status="accepted").first():
        flash("You are already checked in. This scan was not counted again.", "error")
        return redirect(url_for("main.dashboard"))
    if session.attendance_count >= session.capacity:
        flash("This session has reached its seat capacity.", "error")
        return redirect(url_for("main.dashboard"))
    entry = Checkin(session_id=session.id, participant_id=current_user.id)
    db.session.add(entry)
    audit("Check-in accepted", current_user.name, session_id=session.id)
    try:
        db.session.commit()
        flash("Check-in successful.", "success")
    except IntegrityError:
        db.session.rollback()
        flash("A check-in already exists for this session. Duplicate prevented.", "error")
    return redirect(url_for("main.dashboard"))

@main_bp.get("/api/sessions")
@login_required
def session_data():
    rows = []
    for s in Session.query.order_by(Session.id.desc()).all():
        rows.append({"id": s.id, "event": s.event.title, "session": s.title, "attendance": s.attendance_count, "capacity": s.capacity, "remaining": s.remaining_seats, "updated": datetime.utcnow().isoformat(timespec="seconds") + "Z"})
    return jsonify(rows)

@main_bp.get("/sessions/<int:session_id>")
@login_required
def session_detail(session_id):
    session = Session.query.get_or_404(session_id)
    checkins = Checkin.query.filter_by(session_id=session.id, status="accepted").order_by(Checkin.checked_in_at.desc()).all()
    return render_template("session.html", session=session, checkins=checkins)

@main_bp.get("/audit")
@login_required
def audit_history():
    if current_user.role != "organizer":
        abort(403)
    entries = AuditEntry.query.order_by(AuditEntry.created_at.desc()).limit(200).all()
    return render_template("audit.html", entries=entries)
