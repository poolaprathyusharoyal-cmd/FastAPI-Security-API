# FastAPI Security API

## Project Overview

This project demonstrates a simple security implementation using FastAPI and HTTP Basic Authentication.

It provides public and protected API endpoints and validates user credentials before allowing access to protected resources.

## Technologies Used

- Python
- FastAPI
- HTTP Basic Authentication
- Uvicorn
- Swagger UI

## Features

- HTTP Basic Authentication
- Username and password validation
- Protected API endpoints
- Dependency Injection using `Depends()`
- HTTP 401 Unauthorized handling
- Secure credential comparison using `secrets.compare_digest()`

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Public welcome endpoint |
| GET | `/login` | Authenticate user |
| GET | `/profile` | Protected user profile |
| GET | `/dashboard` | Protected dashboard |

## Demo Credentials

- Username: `admin`
- Password: `admin123`

## Installation

Clone the repository:

```bash
git clone https://github.com/poolaprathyusharoyal-cmd/FastAPI-Security-API.git
```

Navigate to the project:

```bash
cd FastAPI-Security-API
```

Install dependencies:

```bash
pip install fastapi uvicorn
```

## Run the Application

```bash
uvicorn main:app --reload
```

## Swagger UI

Open the following URL in your browser:

http://127.0.0.1:8000/docs

Use the Authorize option in Swagger UI to enter the demo credentials and test protected endpoints.

## Expected Responses

- Valid credentials: `200 OK`
- Invalid credentials: `401 Unauthorized`
- Missing credentials: `401 Unauthorized`

## Learning Outcomes

- Understanding FastAPI security.
- Implementing HTTP Basic Authentication.
- Protecting API endpoints.
- Using FastAPI dependencies.
- Testing authentication through Swagger UI.

## Author

Poola Prathyusha

GitHub: https://github.com/poolaprathyusharoyal-cmd
