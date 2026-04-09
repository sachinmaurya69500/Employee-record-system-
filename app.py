import csv
import os
import re
from datetime import datetime
from io import StringIO

from bson import ObjectId
from dotenv import load_dotenv
from flask import Flask, Response, flash, redirect, render_template, request, url_for
from flask_login import (
    LoginManager,
    UserMixin,
    current_user,
    login_required,
    login_user,
    logout_user,
)
from pymongo import ASCENDING, DESCENDING, MongoClient
from werkzeug.security import check_password_hash, generate_password_hash

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-key")

mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017")
db_name = os.getenv("DB_NAME", "employee_record_system")

mongo_client = MongoClient(mongo_uri)
db = mongo_client[db_name]
users_collection = db["users"]
employees_collection = db["employees"]

# Keep auth unique and employee listings efficient.
users_collection.create_index([("email", ASCENDING)], unique=True)
employees_collection.create_index([("admin_id", ASCENDING), ("created_at", DESCENDING)])

login_manager = LoginManager()
login_manager.login_view = "login"
login_manager.login_message_category = "warning"
login_manager.init_app(app)


class User(UserMixin):
    def __init__(self, user_doc):
        self.id = str(user_doc["_id"])
        self.name = user_doc["name"]
        self.email = user_doc["email"]
        self.password_hash = user_doc["password_hash"]

    @staticmethod
    def get(user_id):
        if not ObjectId.is_valid(user_id):
            return None
        user_doc = users_collection.find_one({"_id": ObjectId(user_id)})
        return User(user_doc) if user_doc else None

    @staticmethod
    def get_by_email(email):
        user_doc = users_collection.find_one({"email": email.lower()})
        return User(user_doc) if user_doc else None


@login_manager.user_loader
def load_user(user_id):
    return User.get(user_id)


def is_valid_email(email):
    pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"
    return re.match(pattern, email) is not None


def build_employee_filter(search_query, admin_id):
    employee_filter = {"admin_id": ObjectId(admin_id)}
    if search_query:
        employee_filter["$or"] = [
            {"full_name": {"$regex": search_query, "$options": "i"}},
            {"department": {"$regex": search_query, "$options": "i"}},
        ]
    return employee_filter


def parse_employee_form(form_data):
    full_name = form_data.get("full_name", "").strip()
    email = form_data.get("email", "").strip().lower()
    department = form_data.get("department", "").strip()
    job_title = form_data.get("job_title", "").strip()
    salary_raw = form_data.get("salary", "").strip()
    date_of_joining = form_data.get("date_of_joining", "").strip()
    profile_picture_url = form_data.get("profile_picture_url", "").strip()

    if not all([full_name, email, department, job_title, salary_raw, date_of_joining]):
        return None, "Please fill in all required employee fields."

    if not is_valid_email(email):
        return None, "Please provide a valid employee email address."

    try:
        salary = float(salary_raw)
        if salary < 0:
            raise ValueError("salary must be positive")
    except ValueError:
        return None, "Salary must be a valid positive number."

    return {
        "full_name": full_name,
        "email": email,
        "department": department,
        "job_title": job_title,
        "salary": salary,
        "date_of_joining": date_of_joining,
        "profile_picture_url": profile_picture_url,
    }, None


def get_dashboard_stats(admin_id):
    pipeline = [
        {"$match": {"admin_id": ObjectId(admin_id)}},
        {
            "$group": {
                "_id": None,
                "total_employees": {"$sum": 1},
                "average_salary": {"$avg": "$salary"},
                "departments": {"$addToSet": "$department"},
            }
        },
        {
            "$project": {
                "_id": 0,
                "total_employees": 1,
                "average_salary": {"$round": ["$average_salary", 2]},
                "departments_count": {"$size": "$departments"},
            }
        },
    ]

    result = list(employees_collection.aggregate(pipeline))
    if not result:
        return {"total_employees": 0, "average_salary": 0, "departments_count": 0}
    return result[0]


@app.route("/")
def home():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not all([name, email, password, confirm_password]):
            flash("Please fill in all fields.", "danger")
            return redirect(url_for("register"))

        if not is_valid_email(email):
            flash("Please provide a valid email address.", "danger")
            return redirect(url_for("register"))

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return redirect(url_for("register"))

        if users_collection.find_one({"email": email}):
            flash("Email is already registered.", "warning")
            return redirect(url_for("register"))

        users_collection.insert_one(
            {
                "name": name,
                "email": email,
                "password_hash": generate_password_hash(password),
                "created_at": datetime.utcnow(),
            }
        )
        flash("Registration successful. Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.get_by_email(email)
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            flash("Welcome back!", "success")
            return redirect(url_for("dashboard"))

        flash("Invalid Login", "danger")
        return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    search_query = request.args.get("q", "").strip()
    employee_filter = build_employee_filter(search_query, current_user.id)

    employees = []
    for item in employees_collection.find(employee_filter).sort("created_at", DESCENDING):
        item["_id"] = str(item["_id"])
        employees.append(item)

    stats = get_dashboard_stats(current_user.id)

    return render_template(
        "dashboard.html",
        employees=employees,
        search_query=search_query,
        stats=stats,
    )


@app.route("/employees/add", methods=["POST"])
@login_required
def add_employee():
    employee_data, error = parse_employee_form(request.form)
    if error:
        flash(error, "danger")
        return redirect(url_for("dashboard"))

    employee_data["admin_id"] = ObjectId(current_user.id)
    employee_data["created_at"] = datetime.utcnow()
    employee_data["updated_at"] = datetime.utcnow()

    employees_collection.insert_one(employee_data)
    flash("Employee Added Successfully", "success")
    return redirect(url_for("dashboard"))


@app.route("/employees/<employee_id>/edit", methods=["POST"])
@login_required
def edit_employee(employee_id):
    if not ObjectId.is_valid(employee_id):
        flash("Employee not found.", "danger")
        return redirect(url_for("dashboard"))

    employee_data, error = parse_employee_form(request.form)
    if error:
        flash(error, "danger")
        return redirect(url_for("dashboard"))

    employee_data["updated_at"] = datetime.utcnow()

    result = employees_collection.update_one(
        {"_id": ObjectId(employee_id), "admin_id": ObjectId(current_user.id)},
        {"$set": employee_data},
    )

    if result.matched_count == 0:
        flash("Employee not found or unauthorized action.", "danger")
    else:
        flash("Employee Updated Successfully", "success")

    return redirect(url_for("dashboard"))


@app.route("/employees/<employee_id>/delete", methods=["POST"])
@login_required
def delete_employee(employee_id):
    if not ObjectId.is_valid(employee_id):
        flash("Employee not found.", "danger")
        return redirect(url_for("dashboard"))

    result = employees_collection.delete_one(
        {"_id": ObjectId(employee_id), "admin_id": ObjectId(current_user.id)}
    )

    if result.deleted_count == 0:
        flash("Employee not found or unauthorized action.", "danger")
    else:
        flash("Employee Deleted Successfully", "info")

    return redirect(url_for("dashboard"))


@app.route("/employees/export")
@login_required
def export_csv():
    search_query = request.args.get("q", "").strip()
    employee_filter = build_employee_filter(search_query, current_user.id)

    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Full Name",
            "Email",
            "Department",
            "Job Title",
            "Salary",
            "Date of Joining",
            "Profile Picture URL",
        ]
    )

    for employee in employees_collection.find(employee_filter).sort("created_at", DESCENDING):
        writer.writerow(
            [
                employee.get("full_name", ""),
                employee.get("email", ""),
                employee.get("department", ""),
                employee.get("job_title", ""),
                employee.get("salary", ""),
                employee.get("date_of_joining", ""),
                employee.get("profile_picture_url", ""),
            ]
        )

    csv_data = output.getvalue()
    output.close()

    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    filename = f"employees_{timestamp}.csv"

    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
