# Simple Security API

A beginner-friendly FastAPI example using HTTP Basic authentication.

## Run the application

From this directory, create and activate a virtual environment, then install the dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Open http://127.0.0.1:8000/docs for the interactive Swagger UI. The API documentation and OpenAPI schema are public so you can use Swagger UI.

## Try the endpoints

- `GET /` is public and returns a welcome message.
- `GET /login` checks your credentials.
- `GET /profile` returns the authenticated user's profile.
- `GET /dashboard` returns a dashboard welcome message.

In Swagger UI, click **Authorize**, enter username `admin` and password `admin123`, and use **Try it out** and **Execute** on a protected endpoint. Incorrect or missing credentials return HTTP 401 with a `WWW-Authenticate: Basic` header. The public endpoint does not require credentials.

## How authentication works

`HTTPBasic` reads the username and password from the request. FastAPI's `Depends()` runs the shared `authenticate` function before each protected endpoint. The function uses `secrets.compare_digest()` to compare the provided credentials with the demo credentials, and returns a 401 error when they do not match.

These hard-coded credentials are only for demonstration. HTTP Basic sends credentials with each request; use HTTPS and a proper user store for a real application.