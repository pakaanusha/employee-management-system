# Employee Management System

A full stack web application to manage employee records, built with Python, Flask and SQL.

Live demo: (add your Render link here)

## Features
- Login with two roles: admin and employee
- Admin can add, view, search, filter, edit and delete employees
- Employee can view only their own profile
- REST API for all CRUD operations, protected with HTTP Basic Auth
- Server side and client side form validation
- Automated tests with PyTest
- Runs on SQLite by default and on MySQL by setting one environment variable

## Tech Stack
Python, Flask, Flask-SQLAlchemy, SQLite or MySQL, HTML, CSS, Bootstrap, JavaScript, PyTest, Git, Render

## Run on your computer
```bash
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # Mac or Linux
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000 and log in with admin / admin123 or employee / employee123.

## Use MySQL instead of SQLite
Create a database called employee_db in MySQL, then set:
```bash
set DATABASE_URL=mysql+pymysql://root:yourpassword@localhost/employee_db      # Windows
export DATABASE_URL=mysql+pymysql://root:yourpassword@localhost/employee_db   # Mac or Linux
python app.py
```

## REST API
All endpoints need Basic Auth with an admin account.

| Method | Endpoint | What it does |
| --- | --- | --- |
| GET | /api/employees | List all employees (optional ?department=HR) |
| GET | /api/employees/<id> | Get one employee |
| POST | /api/employees | Create an employee (JSON body) |
| PUT | /api/employees/<id> | Update an employee |
| DELETE | /api/employees/<id> | Delete an employee |

## Run the tests
```bash
pytest -v
```

## Screenshots
(add screenshots of the login page, employee list and Postman here)
