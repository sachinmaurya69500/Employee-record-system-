# Employee Record System

A full-stack Employee Record System built with Flask, MongoDB Atlas, and Bootstrap 5.

## Features

- Authentication with Register/Login using Flask-Login and Werkzeug password hashing
- Protected employee routes using `@login_required`
- Employee CRUD with fields:
  - Full Name
  - Email
  - Department
  - Job Title
  - Salary
  - Date of Joining
  - Profile Picture URL (optional)
- Search by employee name or department
- Responsive modern dashboard with sidebar navigation and Bootstrap modals
- Flash messages for success/error feedback
- Dashboard stats with MongoDB aggregation:
  - Total Employees
  - Average Salary
  - Departments Count
- CSV export for current employee list (including search filter)

## Tech Stack

- Backend: Flask, Flask-Login, PyMongo
- Database: MongoDB Atlas
- Frontend: HTML, CSS, JavaScript, Bootstrap 5

## Project Structure

```
.
|-- app.py
|-- requirements.txt
|-- .env.example
|-- templates/
|   |-- base.html
|   |-- login.html
|   |-- register.html
|   `-- dashboard.html
`-- static/
	 |-- css/
	 |   `-- style.css
	 `-- js/
		  `-- app.js
```

## Setup

1. Create and activate a virtual environment:

	```bash
	python3 -m venv .venv
	source .venv/bin/activate
	```

2. Install dependencies:

	```bash
	pip install -r requirements.txt
	```

3. Create your environment file:

	```bash
	cp .env.example .env
	```

4. Update `.env` with your MongoDB Atlas connection string and secret key:

	```env
	SECRET_KEY=your-strong-secret
	MONGO_URI=your-mongodb-atlas-uri
	DB_NAME=employee_record_system
	```

5. Run the app:

	```bash
	python app.py
	```

6. Open in browser:

	```
	http://127.0.0.1:5000
	```

## Notes

- The `users` collection stores authentication data.
- The `employees` collection stores employee records linked with `admin_id`.
- Data access is isolated per logged-in admin user.