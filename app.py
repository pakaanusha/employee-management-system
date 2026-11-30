"""
Employee Management System
A Flask web application with role based login (admin and employee),
CRUD pages for employee records and a REST API.
"""
import csv
import os
from datetime import date
from functools import wraps

from flask import (Flask, flash, jsonify, redirect, render_template, request,
                   session, url_for)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEPARTMENTS = ["Engineering", "Testing", "Support", "HR", "Finance", "Sales"]


# ---------------- Database models ----------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="employee")  # admin or employee
    employee_id = db.Column(db.Integer, db.ForeignKey("employee.id"), nullable=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Employee(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    emp_code = db.Column(db.String(20), unique=True, nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20))
    department = db.Column(db.String(50), nullable=False)
    designation = db.Column(db.String(80), nullable=False)
    salary = db.Column(db.Integer, nullable=False)
    join_date = db.Column(db.Date, nullable=False)
    city = db.Column(db.String(50))

    def to_dict(self):
        return {
            "id": self.id,
            "emp_code": self.emp_code,
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "department": self.department,
            "designation": self.designation,
            "salary": self.salary,
            "join_date": self.join_date.isoformat(),
            "city": self.city,
        }


# ---------------- Validation ----------------
REQUIRED_FIELDS = ["emp_code", "full_name", "email", "department", "designation", "salary", "join_date"]


def validate_employee(data, existing_id=None):
    """Return a list of error messages. An empty list means the data is valid."""
    errors = []
    for field in REQUIRED_FIELDS:
        if not str(data.get(field, "")).strip():
            errors.append(f"{field} is required")
    if errors:
        return errors
    if "@" not in data["email"]:
        errors.append("email is not valid")
    try:
        if int(data["salary"]) <= 0:
            errors.append("salary must be a positive number")
    except (TypeError, ValueError):
        errors.append("salary must be a number")
    try:
        date.fromisoformat(str(data["join_date"]))
    except ValueError:
        errors.append("join_date must be in YYYY-MM-DD format")
    if data["department"] not in DEPARTMENTS:
        errors.append("department must be one of " + ", ".join(DEPARTMENTS))
    same_email = Employee.query.filter_by(email=data["email"]).first()
    if same_email and same_email.id != existing_id:
        errors.append("email already exists")
    same_code = Employee.query.filter_by(emp_code=data["emp_code"]).first()
    if same_code and same_code.id != existing_id:
        errors.append("emp_code already exists")
    return errors


def apply_employee_data(emp, data):
    emp.emp_code = data["emp_code"].strip()
    emp.full_name = data["full_name"].strip()
    emp.email = data["email"].strip().lower()
    emp.phone = data.get("phone", "").strip()
    emp.department = data["department"]
    emp.designation = data["designation"].strip()
    emp.salary = int(data["salary"])
    emp.join_date = date.fromisoformat(str(data["join_date"]))
    emp.city = data.get("city", "").strip()


# ---------------- Sample data ----------------
def seed_database():
    """Load sample employees from data/employees.csv and create demo logins."""
    if Employee.query.first():
        return
    csv_path = os.path.join(BASE_DIR, "data", "employees.csv")
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            emp = Employee()
            apply_employee_data(emp, row)
            db.session.add(emp)
    db.session.commit()

    admin = User(username="admin", role="admin")
    admin.set_password("admin123")
    db.session.add(admin)
    first_emp = Employee.query.order_by(Employee.id).first()
    staff = User(username="employee", role="employee", employee_id=first_emp.id)
    staff.set_password("employee123")
    db.session.add(staff)
    db.session.commit()


# ---------------- App factory ----------------
def create_app(test_config=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-in-production")
    # Uses SQLite by default. Set DATABASE_URL to use MySQL, for example:
    # mysql+pymysql://root:password@localhost/employee_db
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        "DATABASE_URL", "sqlite:///" + os.path.join(BASE_DIR, "employees.db"))
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    with app.app_context():
        db.create_all()
        seed_database()

    register_routes(app)
    return app


def current_user():
    uid = session.get("user_id")
    return db.session.get(User, uid) if uid else None


def login_required(role=None):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            user = current_user()
            if not user:
                return redirect(url_for("login"))
            if role and user.role != role:
                flash("You do not have permission to open that page.", "danger")
                return redirect(url_for("home"))
            return view(*args, **kwargs)
        return wrapped
    return decorator


def api_auth_required(view):
    """API calls use HTTP Basic Auth with an admin account (easy to test in Postman)."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        auth = request.authorization
        user = User.query.filter_by(username=auth.username).first() if auth else None
        if not user or not user.check_password(auth.password):
            return jsonify({"error": "authentication required"}), 401
        if user.role != "admin":
            return jsonify({"error": "admin access required"}), 403
        return view(*args, **kwargs)
    return wrapped


def register_routes(app):

    @app.context_processor
    def inject_user():
        return {"user": current_user()}

    # ----- Login and logout -----
    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            user = User.query.filter_by(username=request.form["username"].strip()).first()
            if user and user.check_password(request.form["password"]):
                session["user_id"] = user.id
                return redirect(url_for("home"))
            flash("Invalid username or password.", "danger")
        return render_template("login.html")

    @app.route("/logout")
    def logout():
        session.clear()
        return redirect(url_for("login"))

    @app.route("/")
    @login_required()
    def home():
        if current_user().role == "admin":
            return redirect(url_for("employee_list"))
        return redirect(url_for("my_profile"))

    # ----- Admin pages -----
    @app.route("/employees")
    @login_required(role="admin")
    def employee_list():
        q = request.args.get("q", "").strip()
        dept = request.args.get("department", "")
        query = Employee.query
        if q:
            like = f"%{q}%"
            query = query.filter(db.or_(Employee.full_name.ilike(like),
                                        Employee.emp_code.ilike(like),
                                        Employee.email.ilike(like)))
        if dept:
            query = query.filter_by(department=dept)
        employees = query.order_by(Employee.emp_code).all()
        stats = {
            "total": Employee.query.count(),
            "departments": len({e.department for e in Employee.query.all()}),
        }
        return render_template("employees.html", employees=employees, q=q, dept=dept,
                               departments=DEPARTMENTS, stats=stats)

    @app.route("/employees/new", methods=["GET", "POST"])
    @login_required(role="admin")
    def employee_create():
        if request.method == "POST":
            errors = validate_employee(request.form)
            if not errors:
                emp = Employee()
                apply_employee_data(emp, request.form)
                db.session.add(emp)
                db.session.commit()
                flash(f"Employee {emp.full_name} added.", "success")
                return redirect(url_for("employee_list"))
            for e in errors:
                flash(e, "danger")
        return render_template("employee_form.html", emp=request.form, departments=DEPARTMENTS,
                               title="Add Employee")

    @app.route("/employees/<int:emp_id>/edit", methods=["GET", "POST"])
    @login_required(role="admin")
    def employee_edit(emp_id):
        emp = db.get_or_404(Employee, emp_id)
        if request.method == "POST":
            errors = validate_employee(request.form, existing_id=emp.id)
            if not errors:
                apply_employee_data(emp, request.form)
                db.session.commit()
                flash("Employee updated.", "success")
                return redirect(url_for("employee_list"))
            for e in errors:
                flash(e, "danger")
            return render_template("employee_form.html", emp=request.form, departments=DEPARTMENTS,
                                   title="Edit Employee")
        return render_template("employee_form.html", emp=emp.to_dict(), departments=DEPARTMENTS,
                               title="Edit Employee")

    @app.route("/employees/<int:emp_id>/delete", methods=["POST"])
    @login_required(role="admin")
    def employee_delete(emp_id):
        emp = db.get_or_404(Employee, emp_id)
        User.query.filter_by(employee_id=emp.id).update({"employee_id": None})
        db.session.delete(emp)
        db.session.commit()
        flash("Employee deleted.", "success")
        return redirect(url_for("employee_list"))

    # ----- Employee page -----
    @app.route("/me")
    @login_required()
    def my_profile():
        user = current_user()
        emp = db.session.get(Employee, user.employee_id) if user.employee_id else None
        return render_template("profile.html", emp=emp)

    # ----- REST API -----
    @app.get("/api/employees")
    @api_auth_required
    def api_list():
        dept = request.args.get("department")
        query = Employee.query.filter_by(department=dept) if dept else Employee.query
        return jsonify([e.to_dict() for e in query.order_by(Employee.id).all()])

    @app.get("/api/employees/<int:emp_id>")
    @api_auth_required
    def api_get(emp_id):
        emp = db.session.get(Employee, emp_id)
        if not emp:
            return jsonify({"error": "employee not found"}), 404
        return jsonify(emp.to_dict())

    @app.post("/api/employees")
    @api_auth_required
    def api_create():
        data = request.get_json(silent=True) or {}
        errors = validate_employee(data)
        if errors:
            return jsonify({"errors": errors}), 400
        emp = Employee()
        apply_employee_data(emp, data)
        db.session.add(emp)
        db.session.commit()
        return jsonify(emp.to_dict()), 201

    @app.put("/api/employees/<int:emp_id>")
    @api_auth_required
    def api_update(emp_id):
        emp = db.session.get(Employee, emp_id)
        if not emp:
            return jsonify({"error": "employee not found"}), 404
        data = {**emp.to_dict(), **(request.get_json(silent=True) or {})}
        errors = validate_employee(data, existing_id=emp.id)
        if errors:
            return jsonify({"errors": errors}), 400
        apply_employee_data(emp, data)
        db.session.commit()
        return jsonify(emp.to_dict())

    @app.delete("/api/employees/<int:emp_id>")
    @api_auth_required
    def api_delete(emp_id):
        emp = db.session.get(Employee, emp_id)
        if not emp:
            return jsonify({"error": "employee not found"}), 404
        User.query.filter_by(employee_id=emp.id).update({"employee_id": None})
        db.session.delete(emp)
        db.session.commit()
        return jsonify({"message": "employee deleted"})


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
