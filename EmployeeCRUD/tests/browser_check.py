import os
import struct
import sys
import uuid
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import main


BASE_URL = os.getenv("TEST_BASE_URL", "http://127.0.0.1:8000")
EVIDENCE = Path(__file__).resolve().parents[1] / "evidence"


def run():
    suffix = uuid.uuid4().hex[:8]
    username = f"alex.morgan.{suffix}"
    password = uuid.uuid4().hex
    employee_ids = []
    errors = []
    screenshots = []

    def capture(page, name):
        path = EVIDENCE / name
        page.screenshot(path=str(path), full_page=True, animations="disabled")
        content = path.read_bytes()
        assert content[:8] == b"\x89PNG\r\n\x1a\n"
        width, height = struct.unpack(">II", content[16:24])
        assert width > 300 and height > 300 and len(content) > 10000
        screenshots.append(name)

    def fill_registration(page, confirmation=None):
        page.get_by_label("Full name", exact=True).fill("Alex Morgan")
        page.get_by_label("Username", exact=True).fill(username)
        page.get_by_label("Password", exact=True).fill(password)
        page.get_by_label("Confirm password", exact=True).fill(confirmation or password)

    def fill_login(page, name, secret):
        page.get_by_label("Username", exact=True).fill(name)
        page.get_by_label("Password", exact=True).fill(secret)

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
            page = context.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(BASE_URL + "/register.html")
            page.evaluate("document.fonts.ready")
            expect(page.locator(".auth-visual")).to_be_visible()
            assert page.evaluate("() => document.documentElement.scrollWidth <= innerWidth")
            capture(page, "01_register_page.png")
            page.get_by_role("button", name="Register", exact=True).click()
            expect(page.locator("#full-name:invalid")).to_have_count(1)
            fill_registration(page, "different_password")
            page.get_by_role("button", name="Register", exact=True).click()
            expect(page.get_by_role("status")).to_have_text("Passwords do not match")
            fill_registration(page)
            with page.expect_response(lambda response: response.url.endswith("/register") and response.request.method == "POST") as response:
                page.get_by_role("button", name="Register", exact=True).click()
            assert response.value.status == 201
            expect(page.get_by_role("status")).to_have_text("Registration successful. Please login.")
            capture(page, "02_registration_success.png")
            with main.database_connection() as (_, cursor):
                cursor.execute("SELECT full_name, password FROM users WHERE username = %s", (username,))
                assert cursor.fetchone() == {"full_name": "Alex Morgan", "password": password}
            page.wait_for_url("**/index.html")
            print("PASS: required fields, password confirmation, registration, MySQL persistence, login redirect")

            page.get_by_role("link", name="Create an account").click()
            fill_registration(page)
            with page.expect_response(lambda response: response.url.endswith("/register")) as response:
                page.get_by_role("button", name="Register", exact=True).click()
            assert response.value.status == 409
            expect(page.get_by_role("status")).to_have_text("Username already registered")
            capture(page, "03_duplicate_username.png")
            page.get_by_role("link", name="Sign in").click()
            capture(page, "04_login_page.png")
            fill_login(page, f"unregistered.{suffix}", password)
            with page.expect_response(lambda response: response.url.endswith("/employees")) as response:
                page.get_by_role("button", name="Sign in", exact=True).click()
            assert response.value.status == 401
            expect(page.get_by_role("status")).to_have_text("Invalid credentials")
            fill_login(page, username, "incorrect_password")
            with page.expect_response(lambda response: response.url.endswith("/employees")) as response:
                page.get_by_role("button", name="Sign in", exact=True).click()
            assert response.value.status == 401
            expect(page.get_by_role("status")).to_have_text("Invalid credentials")
            capture(page, "05_invalid_login.png")
            print("PASS: duplicate username rejected; unknown username and incorrect password return 401 in browser")

            fill_login(page, username, password)
            with page.expect_response(lambda response: response.url.endswith("/employees")) as response:
                page.get_by_role("button", name="Sign in", exact=True).click()
            assert response.value.status == 200
            page.wait_for_url("**/dashboard.html")
            expect(page.locator("#welcome")).to_have_text(f"Welcome back, {username}")
            initial_count = int(page.locator("#total-count").inner_text())
            assert page.evaluate("() => localStorage.length === 0 && sessionStorage.length === 0")
            assert not context.cookies()

            fixtures = [
                ("Alex Morgan", "Product Designer", 29, 78000),
                ("Priya Sharma", "Software Engineer", 27, 92000),
                ("Daniel Kim", "People Operations", 32, 68000),
            ]
            for index, (name, designation, age, salary) in enumerate(fixtures):
                page.get_by_role("button", name="Add employee", exact=True).first.click()
                dialog = page.locator("#employee-dialog")
                dialog.get_by_label("Full name", exact=True).fill(name)
                dialog.get_by_label("Email address").fill(f"browser.{suffix}.{index}@example.com")
                dialog.get_by_label("Designation").fill(designation)
                dialog.get_by_label("Age", exact=True).fill(str(age))
                dialog.get_by_label("Salary ($)").fill(str(salary))
                if index == 0:
                    capture(page, "07_add_employee.png")
                with page.expect_response(lambda response: response.url.endswith("/employees") and response.request.method == "POST") as response:
                    dialog.get_by_role("button", name="Add employee", exact=True).click()
                assert response.value.status == 201
                employee_ids.append(response.value.json()["id"])
                expect(dialog).not_to_be_visible()
                expect(page.locator("#total-count")).to_have_text(str(initial_count + index + 1))
            capture(page, "06_employee_dashboard.png")
            page.get_by_label("Search employees").fill("Priya Sharma")
            expect(page.locator("#employee-rows tr")).to_have_count(1)
            page.get_by_label("Search employees").fill("no-such-person-" + suffix)
            expect(page.get_by_text("No matching employees", exact=True)).to_be_visible()
            page.get_by_label("Search employees").fill("")
            with page.expect_response(lambda response: response.url.endswith("/employees")) as response:
                page.get_by_role("button", name="Refresh", exact=True).click()
            assert response.value.status == 200
            expect(page.locator("#employee-rows tr")).to_have_count(initial_count + 3)
            capture(page, "08_employee_list.png")
            print("PASS: registered login, dashboard, memory-only credentials, create, list, search and refresh")

            with page.expect_response(lambda response: response.url.endswith(f"/employees/{employee_ids[0]}")) as response:
                page.get_by_role("button", name="Edit Alex Morgan", exact=True).click()
            assert response.value.status == 200
            page.locator("#employee-dialog").get_by_label("Designation").fill("Senior Product Designer")
            capture(page, "09_edit_employee.png")
            with page.expect_response(lambda response: response.request.method == "PUT") as response:
                page.get_by_role("button", name="Save changes", exact=True).click()
            assert response.value.status == 200
            expect(page.get_by_text("Employee updated successfully.")).to_be_visible()
            expect(page.get_by_text("Senior Product Designer", exact=True)).to_be_visible()
            page.get_by_role("button", name="Delete Daniel Kim", exact=True).click()
            expect(page.get_by_text("Delete employee?", exact=True)).to_be_visible()
            with page.expect_response(lambda response: response.request.method == "DELETE") as response:
                page.locator("#confirm-delete").click()
            assert response.value.status == 204
            expect(page.get_by_text("Employee deleted successfully.")).to_be_visible()
            expect(page.locator("#total-count")).to_have_text(str(initial_count + 2))
            capture(page, "10_delete_employee.png")
            print("PASS: fetch employee by ID, edit, delete confirmation and deletion")

            page.set_viewport_size({"width": 390, "height": 844})
            expect(page.get_by_role("button", name="Add employee", exact=True).first).to_be_visible()
            assert page.evaluate("() => document.documentElement.scrollWidth <= innerWidth")
            page.screenshot(path=str(EVIDENCE / "mobile_dashboard.png"), full_page=True)
            page.get_by_role("button", name="Add employee", exact=True).first.click()
            expect(page.locator("#employee-dialog")).to_be_visible()
            bounds = page.locator("#employee-dialog").bounding_box()
            assert bounds["x"] >= 0 and bounds["x"] + bounds["width"] <= 390
            page.locator("#employee-dialog").get_by_role("button", name="Cancel", exact=True).click()
            page.get_by_role("button", name="Log out", exact=True).click()
            page.wait_for_url("**/index.html")
            expect(page.get_by_role("status")).to_have_text("You have been logged out.")
            expect(page.get_by_label("Password", exact=True)).to_have_value("")
            assert page.evaluate("() => localStorage.length === 0 && sessionStorage.length === 0")
            page.go_back()
            page.wait_for_url("**/index.html")
            page.goto(BASE_URL + "/dashboard.html")
            page.wait_for_url("**/index.html")
            expect(page.locator(".workspace")).to_have_count(0)
            print("PASS: mobile dashboard and dialog, logout clears credentials, back/direct dashboard access blocked")

            fill_login(page, username, password)
            page.get_by_role("button", name="Sign in", exact=True).click()
            page.wait_for_url("**/dashboard.html")
            with main.database_connection() as (connection, cursor):
                cursor.execute("DELETE FROM users WHERE username = %s", (username,))
                connection.commit()
            page.get_by_role("button", name="Refresh", exact=True).click()
            page.wait_for_url("**/index.html")
            expect(page.get_by_role("status")).to_contain_text("Invalid credentials")
            page.get_by_role("link", name="Create an account").click()
            assert page.evaluate("() => document.documentElement.scrollWidth <= innerWidth")
            page.screenshot(path=str(EVIDENCE / "mobile_register.png"), full_page=True)
            page.goto(BASE_URL + "/dashboard.html")
            page.wait_for_url("**/index.html")
            assert not errors, errors
            print("PASS: revoked database user forces logout on 401; mobile registration; no JavaScript errors")
            browser.close()
        assert len(screenshots) == 10
        print("PASS: all 10 required PNG screenshots saved and verified")
    finally:
        with main.database_connection() as (connection, cursor):
            for employee_id in employee_ids:
                cursor.execute("DELETE FROM employees WHERE id = %s", (employee_id,))
            cursor.execute("DELETE FROM users WHERE username = %s", (username,))
            connection.commit()
        print("Cleanup: browser-created records removed; pre-existing records preserved")


if __name__ == "__main__":
    run()