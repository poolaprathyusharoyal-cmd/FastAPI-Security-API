# EmployeeCRUD Test Results

## Environment

- Application: http://127.0.0.1:8000
- Actual database: MySQL 8.0.46, employee_db, existing environment configuration.
- Browser: Playwright Chromium, real HTTP requests, no mocked API or database.
- Desktop viewport: 1440 x 1000.
- Mobile viewport: 390 x 844.

## API Tests

Command: `.venv/bin/python -m unittest discover -s tests -v`

Result: **10 tests passed**.

| Check | Result |
| --- | --- |
| Register a new user | 201; exact success message |
| Verify user directly in MySQL | Full name, username and plaintext password match |
| Register the same username again | 409; Username already registered |
| Validate blank registration fields | 422 |
| Login with registered credentials | 200 |
| Login with an unregistered username | 401; Invalid credentials |
| Login with an incorrect password | 401; Invalid credentials |
| All five employee APIs without credentials or with bad credentials | 401 |
| Create, list, fetch by ID, update and delete employee | 201 / 200 / 200 / 200 / 204 |
| Duplicate employee email | 409 |
| Fetch deleted employee | 404 |
| Invalid employee fields | 422 |
| SQL injection attempt in username | 401 |

## Browser Tests

Command: `.venv/bin/python tests/browser_check.py`

Result: **All browser workflow assertions passed**.

| Check | Result |
| --- | --- |
| Required fields and mismatched password confirmation | Rejected before registration |
| Successful registration and login redirect | Passed; directly verified saved user in MySQL |
| Duplicate registration | Exact message displayed; 409 |
| Unknown username and incorrect password | Exact Invalid credentials message; 401 |
| Registered login and personalized dashboard | Passed |
| Create three employees and display actual database data | Passed |
| Search, no-results state and refresh | Passed |
| Fetch by ID, prefilled edit form and successful update | Passed |
| Delete confirmation, successful deletion and updated count | Passed |
| No credentials in localStorage, sessionStorage or cookies | Passed |
| Logout clears password and prevents dashboard/back-button access | Passed |
| Remove logged-in user from MySQL, then refresh | 401 clears session and redirects to login |
| Mobile dashboard, employee dialog and registration | Passed; no document overflow |
| JavaScript runtime errors | None |
| Screenshot files | All 10 requested files verified by PNG signature, dimensions and nonzero size |

## Evidence

1. `01_register_page.png`: empty registration page.
2. `02_registration_success.png`: successful registration message before automatic redirect.
3. `03_duplicate_username.png`: duplicate username rejection.
4. `04_login_page.png`: login page.
5. `05_invalid_login.png`: failed login message.
6. `06_employee_dashboard.png`: authenticated dashboard with actual MySQL employee data.
7. `07_add_employee.png`: completed add-employee form before submission.
8. `08_employee_list.png`: refreshed employee list.
9. `09_edit_employee.png`: prefilled edit form with updated designation before saving.
10. `10_delete_employee.png`: deletion success and updated employee count.

Additional responsive captures: `mobile_dashboard.png` and `mobile_register.png`.

## Data Preservation

The database originally contained one user and zero employees. API and browser tests used unique usernames and employee emails and cleaned up their own records. The pre-existing user was preserved. Startup no longer seeds a demo user. The only required schema migration adds `users.full_name` if absent; employee schema and CRUD endpoints remain unchanged.

Refreshing the page intentionally ends the in-memory login session. Plaintext password storage is implemented only for this learning project's explicit requirement, not as production security guidance.