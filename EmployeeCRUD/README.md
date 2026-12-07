# EmployeeCRUD

A complete employee management application with registration, login and an employee dashboard. The frontend uses HTML, CSS, JavaScript and Fetch; the existing FastAPI backend uses MySQL and HTTP Basic Authentication. No React, Angular, JWT or password hashing is used.

## MySQL setup

Install and start MySQL. Use a MySQL account with permission to create a database and tables, alter the users table, and read and write records. The existing environment configuration is unchanged. On startup, the application creates `employee_db` and the `users` and `employees` tables if needed. It adds a `full_name` column to an existing users table if that column is missing. Existing users and employee data are preserved.

Startup no longer creates demo credentials. Any user left over from an earlier version remains a database user; there is no hardcoded login bypass.

On Ubuntu, install and start the service with:

```bash
sudo apt install mysql-server
sudo systemctl enable --now mysql
```

Use `sudo mysql` for local MySQL administration. Configure a separate database account for the application.

## Installation and configuration

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Edit `.env` using `.env.example` as a guide. Set `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, and `DB_NAME` for your local MySQL server. Keep `.env` private and do not commit it.

## Run

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/ for login or http://127.0.0.1:8000/register.html to register. Swagger remains at http://127.0.0.1:8000/docs. If port 8000 is occupied, use `--port 8001` instead. MySQL must be reachable at startup. Serve the frontend through FastAPI, not by opening the HTML files directly.

## Using the application

1. Register with a full name, a unique username, and matching passwords.
2. Sign in with that registered username and password.
3. Add employees with name, email, designation, age and salary. Search the directory, refresh it, or use the edit and delete controls on each row. Salary is displayed in USD.
4. Log out using the icon next to your username.

All fields are required. Usernames allow letters, numbers, dots, underscores and hyphens, up to 50 characters. Passwords allow visible ASCII characters without spaces, up to 100 characters, compatible with FastAPI HTTP Basic decoding. Full names allow up to 100 characters. Duplicate usernames return 409 and display `Username already registered`. Successful registration displays `Registration successful. Please login.` and redirects to login.

## Authentication

Login validates credentials by making an authenticated `GET /employees` request. Every employee endpoint checks credentials directly against the MySQL `users` table using parameterized SQL. Missing credentials, unknown users and incorrect passwords return 401. The login page displays `Invalid credentials` for authentication failures. In Swagger, select **Authorize** and enter credentials for a user stored in your database.

Credentials exist only in the JavaScript closure while the page is running. Navigation uses Fetch and the History API so login and dashboard share the same in-memory session. No password or authorization token is written to localStorage, sessionStorage, cookies or URLs. Logout clears credentials and employee data. Closing, refreshing or fully navigating away from the page ends the session; opening the dashboard directly redirects to login. Dashboard HTML is a public shell with no employee data; all actual employee access is protected by the backend. A 401 from an employee API clears the session and returns to login.

**Learning project only:** passwords are stored and compared directly in MySQL as requested. HTTP Basic uses Base64 encoding, not encryption. Use HTTPS even for Basic authentication; do not deploy plaintext password storage as a production authentication system.

## Endpoints

| Method | Path | Description |
| --- | --- | --- |
| POST | `/register` | Register a user (201); duplicate username (409) |
| POST | `/employees` | Create an employee (201) |
| GET | `/employees` | List employees |
| GET | `/employees/{employee_id}` | Get an employee |
| PUT | `/employees/{employee_id}` | Replace employee details |
| DELETE | `/employees/{employee_id}` | Delete an employee (204) |
| GET | `/health/database` | Check the MySQL connection |

POST and PUT accept `name`, `age`, `designation`, `salary`, and `email`. Missing records return 404, duplicate emails return 409, and invalid input returns 422.

Registration accepts:

```json
{
	"full_name": "Alex Morgan",
	"username": "alex.morgan",
	"password": "choose-your-own-password"
}
```

Password confirmation is validated in the browser; it is not stored in the database.

## Project structure

```text
EmployeeCRUD/
	main.py
	requirements.txt
	requirements-dev.txt
	README.md
	.env
	.env.example
	.gitignore
	frontend/
		index.html
		register.html
		dashboard.html
		style.css
		script.js
		assets/
			office.jpg
			lucide.min.js
	tests/
		test_app.py
		browser_check.py
	evidence/
		01_register_page.png
		02_registration_success.png
		03_duplicate_username.png
		04_login_page.png
		05_invalid_login.png
		06_employee_dashboard.png
		07_add_employee.png
		08_employee_list.png
		09_edit_employee.png
		10_delete_employee.png
		mobile_dashboard.png
		mobile_register.png
		TEST_RESULTS.md
```

The existing virtual environment, generated caches and earlier evidence files may also be present. All backend application logic stays in `main.py`.

## Tests

Start the application and keep it running in one terminal. In another terminal, with the virtual environment active:

```bash
python -m unittest discover -s tests -v
```

This runs 10 integration tests against the live API and actual MySQL database, including a direct database check of registration. It verifies duplicate rejection, all protected routes, valid and invalid authentication, full employee CRUD, input validation and SQL injection rejection.

For browser tests and fresh screenshot evidence:

```bash
pip install -r requirements-dev.txt
python -m playwright install chromium
python tests/browser_check.py
```

On Linux, if Playwright reports missing system libraries, follow its installation instructions with your system administrator. Set `TEST_BASE_URL` when running the tests against another local port, for example `TEST_BASE_URL=http://127.0.0.1:8001 python tests/browser_check.py`.

Browser tests cover registration validation, duplicate registration, invalid logins, dashboard access, every CRUD operation, search, refresh, mobile layout, logout, back-button/direct access protection, and session revocation in MySQL. Both suites create uniquely named test records and remove only those records afterward; existing data is not deleted. Use a local development database. Browser runs replace the numbered screenshots with fresh evidence.

## Screenshot evidence

All ten requested PNG files have been captured from real Chromium interactions with this application and MySQL. Two additional mobile screenshots are included. `evidence/TEST_RESULTS.md` records the tested behavior. The numbered screenshot names match the requested registration, login and employee workflows. Screenshots do not expose passwords. Demonstration records visible in the screenshots were real database records during testing and were cleaned up afterward.

The office photograph is downloaded from [Unsplash](https://unsplash.com/photos/1497366754035-f200968a6e72). Icons use [Lucide](https://lucide.dev/) 0.468.0, downloaded locally. Typography uses Google Fonts (DM Sans and Manrope), with sans-serif fallback when offline.