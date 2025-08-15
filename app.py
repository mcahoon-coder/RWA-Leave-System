from flask import Flask, render_template, redirect, url_for, flash, request, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import json, webbrowser

from config import Config
from models import Base, User, Role, LeaveRequest, RequestStatus, RequestMode
from forms import LoginForm, NewRequestForm
from utils import workdays_between, get_holidays_list

app = Flask(__name__)
app.config.from_object(Config)

engine = create_engine(app.config["SQLALCHEMY_DATABASE_URI"], future=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False, future=True)
Base.metadata.create_all(engine)

login_manager = LoginManager(app)
login_manager.login_view = "login"

@login_manager.user_loader
def load_user(user_id):
    with SessionLocal() as db:
        return db.get(User, int(user_id))

@app.before_first_request
def open_browser():
    try:
        webbrowser.open("http://127.0.0.1:5000/login")
    except Exception:
        pass

@app.route("/login", methods=["GET","POST"])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        with SessionLocal() as db:
            user = db.scalar(select(User).where(User.username==form.username.data.strip()))
            if user and check_password_hash(user.password_hash, form.password.data):
                from flask_login import login_user
                login_user(user)
                flash("Logged in.", "success")
                return redirect(url_for("dashboard"))
        flash("Invalid username or password.", "danger")
    return render_template("login.html", form=form)

@app.get("/logout")
@login_required
def logout():
    from flask_login import logout_user
    logout_user()
    return redirect(url_for("login"))

@app.get("/")
@login_required
def dashboard():
    with SessionLocal() as db:
        me = db.get(User, current_user.id)
        workday = float(app.config.get("WORKDAY_HOURS", 8))
        annual_days = me.annual_hours / workday
        sick_days = me.sick_hours / workday
        recent = db.scalars(select(LeaveRequest).where(LeaveRequest.user_id==me.id).order_by(LeaveRequest.created_at.desc()).limit(5)).all()
    return render_template("dashboard.html", me=me, workday=workday, annual_days=annual_days, sick_days=sick_days, recent=recent)

@app.route("/request/new", methods=["GET","POST"])
@login_required
def new_request():
    form = NewRequestForm()
    if form.validate_on_submit():
        sd, ed = form.start_date.data, form.end_date.data
        mode = RequestMode(form.mode.data)
        workday = float(app.config.get("WORKDAY_HOURS", 8))
        capacity_hours = workdays_between(sd, ed) * workday
        if capacity_hours <= 0:
            flash("No working days in the selected range (weekends/holidays excluded).", "warning")
            return render_template("new_request.html", form=form)

        if mode == RequestMode.hourly:
            hours = float(form.hours.data or 0)
        else:
            wd = workdays_between(sd, ed)
            hours = float(form.hours.data) if form.hours.data else (wd * workday)

        if hours <= 0:
            flash("Requested hours must be greater than zero.", "warning")
            return render_template("new_request.html", form=form)

        if hours > capacity_hours:
            flash(f"Requested {hours:.2f}h exceeds capacity {capacity_hours:.2f}h for that range.", "warning")
            return render_template("new_request.html", form=form)

        with SessionLocal() as db:
            req = LeaveRequest(
                user_id=current_user.id,
                kind=form.kind.data,
                mode=mode,
                start_date=sd,
                end_date=ed,
                hours=hours,
                reason=form.reason.data or ""
            )
            db.add(req); db.commit()
        flash("Request submitted.", "success")
        return redirect(url_for("my_requests"))
    return render_template("new_request.html", form=form)

@app.get("/requests")
@login_required
def my_requests():
    filt = request.args.get("status","all")
    sort = request.args.get("sort","created_desc")

    with SessionLocal() as db:
        if current_user.role == Role.admin:
            admin = db.get(User, current_user.id)
            prefs = json.loads(admin.prefs_json or "{}")
            prefs["filter_status"] = filt
            prefs["sort"] = sort
            admin.prefs_json = json.dumps(prefs)
            db.commit()

            q = select(LeaveRequest)
            if filt != "all":
                q = q.where(LeaveRequest.status==filt)
            q = q.order_by(LeaveRequest.created_at.asc() if sort=="created_asc" else LeaveRequest.created_at.desc())
            reqs = db.scalars(q).all()
        else:
            q = select(LeaveRequest).where(LeaveRequest.user_id==current_user.id)
            q = q.order_by(LeaveRequest.created_at.asc() if sort=="created_asc" else LeaveRequest.created_at.desc())
            reqs = db.scalars(q).all()

    return render_template("requests.html", reqs=reqs, filt=filt, sort=sort, is_admin=(current_user.role==Role.admin))

@app.post("/requests/<int:req_id>/approve")
@login_required
def approve(req_id):
    if current_user.role != Role.admin:
        flash("Only admin can approve.", "warning")
        return redirect(url_for("my_requests"))
    with SessionLocal() as db:
        r = db.get(LeaveRequest, req_id)
        from models import RequestStatus
        if not r or r.status != RequestStatus.pending:
            flash("Invalid request.", "danger"); return redirect(url_for("my_requests"))
        u = db.get(User, r.user_id)
        if r.kind == "annual":
            if u.annual_hours < r.hours:
                flash("Insufficient annual balance.", "danger"); return redirect(url_for("my_requests"))
            u.annual_hours -= r.hours
        else:
            if u.sick_hours < r.hours:
                flash("Insufficient sick balance.", "danger"); return redirect(url_for("my_requests"))
            u.sick_hours -= r.hours
        r.status = RequestStatus.approved
        r.decided_at = datetime.utcnow()
        db.commit()
        flash("Approved.", "success")
    return redirect(url_for("my_requests"))

@app.post("/requests/<int:req_id>/disapprove")
@login_required
def disapprove(req_id):
    if current_user.role != Role.admin:
        flash("Only admin can disapprove.", "warning")
        return redirect(url_for("my_requests"))
    with SessionLocal() as db:
        r = db.get(LeaveRequest, req_id)
        from models import RequestStatus
        if not r or r.status != RequestStatus.pending:
            flash("Invalid request.", "danger"); return redirect(url_for("my_requests"))
        r.status = RequestStatus.disapproved
        r.decided_at = datetime.utcnow()
        db.commit()
        flash("Disapproved.", "info")
    return redirect(url_for("my_requests"))

@app.post("/requests/<int:req_id>/cancel")
@login_required
def cancel(req_id):
    with SessionLocal() as db:
        r = db.get(LeaveRequest, req_id)
        from models import RequestStatus
        if not r or r.user_id != current_user.id:
            flash("Invalid request.", "danger"); return redirect(url_for("my_requests"))
        if r.status == RequestStatus.approved:
            u = db.get(User, r.user_id)
            if r.kind == "annual":
                u.annual_hours += r.hours
            else:
                u.sick_hours += r.hours
        r.status = RequestStatus.cancelled
        r.decided_at = datetime.utcnow()
        db.commit()
        flash("Cancelled.", "secondary")
    return redirect(url_for("my_requests"))

@app.get("/calendar")
@login_required
def calendar():
    return render_template("calendar.html")

@app.get("/calendar-data")
@login_required
def calendar_data():
    with SessionLocal() as db:
        rows = db.scalars(select(LeaveRequest).where(LeaveRequest.status=="approved")).all()
        events = [{
            "title": f"{db.get(User, r.user_id).username} ({r.kind} {r.hours}h)",
            "start": r.start_date.isoformat(),
            "end": r.end_date.isoformat()
        } for r in rows]
    return jsonify(events)

@app.get("/holiday-data")
@login_required
def holiday_data():
    holidays = [d.isoformat() for d in get_holidays_list()]
    events = [{
        "start": d,
        "end": d,
        "display": "background",
        "overlap": False
    } for d in holidays]
    return jsonify(events)

if __name__ == "__main__":
    print("\n==== RWA Leave System ====")
    print("Admin login:   admin / admin123")
    print("Employee login: jdoe / password123")
    print("===========================\n")
    app.run(debug=True)
