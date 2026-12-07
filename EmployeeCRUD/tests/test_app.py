import base64
import json
import os
import sys
import unittest
import uuid
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import main


BASE_URL = os.getenv("TEST_BASE_URL", "http://127.0.0.1:8000")


class ApplicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.username = f"test_{uuid.uuid4().hex[:16]}"
        cls.password = uuid.uuid4().hex
        cls.user = {"full_name": "API Verification User", "username": cls.username, "password": cls.password}
        cls.employee_ids = []

    @classmethod
    def tearDownClass(cls):
        with main.database_connection() as (connection, cursor):
            for employee_id in cls.employee_ids:
                cursor.execute("DELETE FROM employees WHERE id = %s", (employee_id,))
            cursor.execute("DELETE FROM users WHERE username = %s", (cls.username,))
            connection.commit()

    def request_api(self, path, method="GET", body=None, auth=None):
        headers = {}
        if body is not None:
            headers["Content-Type"] = "application/json"
        if auth:
            encoded = base64.b64encode(f"{auth[0]}:{auth[1]}".encode("ascii")).decode("ascii")
            headers["Authorization"] = f"Basic {encoded}"
        request = Request(BASE_URL + path, data=json.dumps(body).encode() if body is not None else None, headers=headers, method=method)
        try:
            response = urlopen(request)
        except HTTPError as error:
            response = error
        with response:
            content = response.read()
            return response.status, json.loads(content) if content else None

    def test_01_registration_and_mysql_storage(self):
        code, data = self.request_api("/register", "POST", self.user)
        self.assertEqual(code, 201)
        self.assertEqual(data["message"], "Registration successful. Please login.")
        with main.database_connection() as (_, cursor):
            cursor.execute("SELECT full_name, username, password FROM users WHERE username = %s", (self.username,))
            self.assertEqual(cursor.fetchone(), self.user)

    def test_02_duplicate_username(self):
        code, data = self.request_api("/register", "POST", self.user)
        self.assertEqual(code, 409)
        self.assertEqual(data["detail"], "Username already registered")

    def test_03_registration_validation(self):
        for field in ("full_name", "username", "password"):
            with self.subTest(field=field):
                code, _ = self.request_api("/register", "POST", {**self.user, field: ""})
                self.assertEqual(code, 422)
        code, _ = self.request_api("/register", "POST", {**self.user, "full_name": "   "})
        self.assertEqual(code, 422)

    def test_04_registered_login(self):
        code, data = self.request_api("/employees", auth=(self.username, self.password))
        self.assertEqual(code, 200)
        self.assertIsInstance(data, list)

    def test_05_unregistered_username(self):
        code, data = self.request_api("/employees", auth=(f"missing_{uuid.uuid4().hex[:12]}", self.password))
        self.assertEqual(code, 401)
        self.assertEqual(data["detail"], "Invalid credentials")

    def test_06_incorrect_password(self):
        code, data = self.request_api("/employees", auth=(self.username, "incorrect_password"))
        self.assertEqual(code, 401)
        self.assertEqual(data["detail"], "Invalid credentials")

    def test_07_all_crud_routes_require_authentication(self):
        employee = {"name": "Test", "age": 28, "designation": "Tester", "salary": 42000, "email": "test@example.com"}
        for method, path, body in [("GET", "/employees", None), ("GET", "/employees/1", None), ("POST", "/employees", employee), ("PUT", "/employees/1", employee), ("DELETE", "/employees/1", None)]:
            with self.subTest(method=method, path=path):
                for auth in (None, (self.username, "incorrect_password")):
                    code, _ = self.request_api(path, method, body, auth)
                    self.assertEqual(code, 401)

    def test_08_employee_crud(self):
        auth = (self.username, self.password)
        employee = {"name": "API Test Employee", "age": 28, "designation": "QA Engineer", "salary": 54000.5, "email": f"{self.username}@example.com"}
        code, created = self.request_api("/employees", "POST", employee, auth)
        self.assertEqual(code, 201)
        employee_id = created["id"]
        self.employee_ids.append(employee_id)
        code, fetched = self.request_api(f"/employees/{employee_id}", auth=auth)
        self.assertEqual((code, fetched), (200, created))
        code, listed = self.request_api("/employees", auth=auth)
        self.assertEqual(code, 200)
        self.assertTrue(any(record["id"] == employee_id for record in listed))
        code, _ = self.request_api("/employees", "POST", employee, auth)
        self.assertEqual(code, 409)
        code, updated = self.request_api(f"/employees/{employee_id}", "PUT", {**employee, "designation": "Senior QA Engineer"}, auth)
        self.assertEqual(code, 200)
        self.assertEqual(updated["designation"], "Senior QA Engineer")
        code, _ = self.request_api(f"/employees/{employee_id}", "DELETE", auth=auth)
        self.assertEqual(code, 204)
        code, _ = self.request_api(f"/employees/{employee_id}", auth=auth)
        self.assertEqual(code, 404)

    def test_09_invalid_employee(self):
        employee = {"name": " ", "age": 0, "designation": "Tester", "salary": -1, "email": "invalid"}
        code, _ = self.request_api("/employees", "POST", employee, (self.username, self.password))
        self.assertEqual(code, 422)

    def test_10_sql_injection_does_not_authenticate(self):
        code, _ = self.request_api("/employees", auth=("' OR 1=1 --", "anything"))
        self.assertEqual(code, 401)


if __name__ == "__main__":
    unittest.main(verbosity=2)