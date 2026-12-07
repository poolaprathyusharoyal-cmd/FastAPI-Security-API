import os
import re
from contextlib import asynccontextmanager, contextmanager
from pathlib import Path
from typing import Annotated

import mysql.connector
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Response, status
from fastapi.responses import FileResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from mysql.connector import Error, IntegrityError
from pydantic import BaseModel, ConfigDict, Field

load_dotenv()

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "employee_db")

if not re.fullmatch(r"[A-Za-z0-9_]+", DB_NAME):
    raise ValueError("DB_NAME may contain only letters, numbers, and underscores")


@contextmanager
def database_connection(use_database=True):
    connection = None
    cursor = None
    try:
        connection = mysql.connector.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME if use_database else None,
        )
        cursor = connection.cursor(dictionary=True)
        yield connection, cursor
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()


def initialize_database():
    with database_connection(use_database=False) as (connection, cursor):
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}`")
        cursor.execute(f"USE `{DB_NAME}`")
        cursor.execute(
            """CREATE TABLE IF NOT EXISTS users (
                id INT PRIMARY KEY AUTO_INCREMENT,
                username VARCHAR(50) NOT NULL UNIQUE,
                password VARCHAR(100) NOT NULL
            )"""
        )
        cursor.execute(
            """CREATE TABLE IF NOT EXISTS employees (
                id INT PRIMARY KEY AUTO_INCREMENT,
                name VARCHAR(100) NOT NULL,
                age INT NOT NULL,
                designation VARCHAR(100) NOT NULL,
                salary FLOAT NOT NULL,
                email VARCHAR(100) NOT NULL UNIQUE
            )"""
        )
        cursor.execute("SHOW COLUMNS FROM users LIKE 'full_name'")
        if cursor.fetchone() is None:
            cursor.execute("ALTER TABLE users ADD COLUMN full_name VARCHAR(100) NOT NULL DEFAULT ''")
        connection.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    yield


app = FastAPI(title="Employee CRUD API", lifespan=lifespan)
security = HTTPBasic()
FRONTEND_DIR = Path(__file__).resolve().parent / "frontend"


class Registration(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=False)

    full_name: str = Field(min_length=1, max_length=100)
    username: str = Field(min_length=1, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(min_length=1, max_length=100, pattern=r"^[\x21-\x7e]+$")


@app.post("/register", status_code=201)
def register_user(registration: Registration):
    full_name = registration.full_name.strip()
    if not full_name:
        raise HTTPException(status_code=422, detail="Full name is required")
    try:
        with database_connection() as (connection, cursor):
            cursor.execute("SELECT id FROM users WHERE username = %s", (registration.username,))
            if cursor.fetchone() is not None:
                raise HTTPException(status_code=409, detail="Username already registered")
            cursor.execute(
                "INSERT INTO users (full_name, username, password) VALUES (%s, %s, %s)",
                (full_name, registration.username, registration.password),
            )
            connection.commit()
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Username already registered")
    except Error:
        raise HTTPException(status_code=503, detail="Database unavailable")
    return {"message": "Registration successful. Please login."}


class Employee(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    age: int = Field(ge=1, le=150)
    designation: str = Field(min_length=1, max_length=100)
    salary: float = Field(ge=0, allow_inf_nan=False)
    email: str = Field(min_length=3, max_length=100, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


class EmployeeRecord(Employee):
    id: int


def authenticate(credentials: Annotated[HTTPBasicCredentials, Depends(security)]):
    try:
        with database_connection() as (_, cursor):
            cursor.execute(
                "SELECT id FROM users WHERE BINARY username = %s AND BINARY password = %s",
                (credentials.username, credentials.password),
            )
            user = cursor.fetchone()
    except Error:
        raise HTTPException(status_code=503, detail="Database unavailable")
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username


Authenticated = Annotated[str, Depends(authenticate)]


@app.get("/health/database")
def database_health():
    try:
        with database_connection() as (_, cursor):
            cursor.execute("SELECT DATABASE() AS database_name, VERSION() AS mysql_version")
            return {"status": "connected", **cursor.fetchone()}
    except Error:
        raise HTTPException(status_code=503, detail="Database unavailable")


@app.post("/employees", response_model=EmployeeRecord, status_code=201)
def create_employee(employee: Employee, username: Authenticated):
    try:
        with database_connection() as (connection, cursor):
            cursor.execute(
                "INSERT INTO employees (name, age, designation, salary, email) VALUES (%s, %s, %s, %s, %s)",
                (employee.name, employee.age, employee.designation, employee.salary, employee.email),
            )
            employee_id = cursor.lastrowid
            connection.commit()
            cursor.execute("SELECT * FROM employees WHERE id = %s", (employee_id,))
            return cursor.fetchone()
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Employee email already exists")
    except Error:
        raise HTTPException(status_code=503, detail="Database unavailable")


@app.get("/employees", response_model=list[EmployeeRecord])
def get_employees(username: Authenticated):
    try:
        with database_connection() as (_, cursor):
            cursor.execute("SELECT * FROM employees ORDER BY id")
            return cursor.fetchall()
    except Error:
        raise HTTPException(status_code=503, detail="Database unavailable")


@app.get("/employees/{employee_id}", response_model=EmployeeRecord)
def get_employee(employee_id: int, username: Authenticated):
    try:
        with database_connection() as (_, cursor):
            cursor.execute("SELECT * FROM employees WHERE id = %s", (employee_id,))
            employee = cursor.fetchone()
    except Error:
        raise HTTPException(status_code=503, detail="Database unavailable")
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    return employee


@app.put("/employees/{employee_id}", response_model=EmployeeRecord)
def update_employee(employee_id: int, employee: Employee, username: Authenticated):
    try:
        with database_connection() as (connection, cursor):
            cursor.execute("SELECT id FROM employees WHERE id = %s", (employee_id,))
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404, detail="Employee not found")
            cursor.execute(
                "UPDATE employees SET name = %s, age = %s, designation = %s, salary = %s, email = %s WHERE id = %s",
                (employee.name, employee.age, employee.designation, employee.salary, employee.email, employee_id),
            )
            connection.commit()
            cursor.execute("SELECT * FROM employees WHERE id = %s", (employee_id,))
            return cursor.fetchone()
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Employee email already exists")
    except Error:
        raise HTTPException(status_code=503, detail="Database unavailable")


@app.delete("/employees/{employee_id}", status_code=204)
def delete_employee(employee_id: int, username: Authenticated):
    try:
        with database_connection() as (connection, cursor):
            cursor.execute("DELETE FROM employees WHERE id = %s", (employee_id,))
            if cursor.rowcount == 0:
                raise HTTPException(status_code=404, detail="Employee not found")
            connection.commit()
    except Error:
        raise HTTPException(status_code=503, detail="Database unavailable")
    return Response(status_code=204)


@app.get("/", include_in_schema=False)
@app.get("/index.html", include_in_schema=False)
def login_page():
    return FileResponse(FRONTEND_DIR / "index.html", headers={"Cache-Control": "no-store"})


@app.get("/register.html", include_in_schema=False)
def registration_page():
    return FileResponse(FRONTEND_DIR / "register.html", headers={"Cache-Control": "no-store"})


@app.get("/dashboard.html", include_in_schema=False)
def dashboard_page():
    return FileResponse(FRONTEND_DIR / "dashboard.html", headers={"Cache-Control": "no-store"})


app.mount("/static", StaticFiles(directory=FRONTEND_DIR, check_dir=False), name="static")