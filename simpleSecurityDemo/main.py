import secrets

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

app = FastAPI(title="Simple Security API")
security = HTTPBasic()


def authenticate(credentials: HTTPBasicCredentials = Depends(security)) -> str:
    username_matches = secrets.compare_digest(
        credentials.username.encode("utf-8"), b"admin"
    )
    password_matches = secrets.compare_digest(
        credentials.password.encode("utf-8"), b"admin123"
    )

    if not (username_matches and password_matches):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Basic"},
        )

    return credentials.username


@app.get("/")
def welcome():
    return {"message": "Welcome to the Simple Security API!"}


@app.get("/login")
def login(username: str = Depends(authenticate)):
    return {"message": "Login successful", "username": username}


@app.get("/profile")
def profile(username: str = Depends(authenticate)):
    return {"username": username, "role": "admin"}


@app.get("/dashboard")
def dashboard(username: str = Depends(authenticate)):
    return {"message": f"Welcome to your dashboard, {username}!"}