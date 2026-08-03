from typing import Optional
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from app.core.database import DatabaseAdapter, get_db
from app.core.security import create_access_token, get_password_hash, verify_password
from app.schemas.auth import Token, UserCreate, UserOut

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


def get_current_user(
    token: Optional[str] = Depends(oauth2_scheme),
    token_query: Optional[str] = Query(None, alias="token"),
    db: DatabaseAdapter = Depends(get_db)
) -> dict:
    from app.core.security import decode_access_token

    actual_token = token or token_query
    if not actual_token:
        raise HTTPException(status_code=401, detail="Not authenticated")

    try:
        payload = decode_access_token(actual_token)
        email = payload.get("sub")
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Invalid token") from exc

    user = db.find_one("users", {"email": email})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user



@router.post("/register", response_model=UserOut)
def register(user: UserCreate, db: DatabaseAdapter = Depends(get_db)):
    existing = db.find_one("users", {"email": str(user.email)})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    db_user = {
        "name": user.name,
        "email": str(user.email),
        "password_hash": get_password_hash(user.password),
        "role": user.role,
    }
    created = db.insert_one("users", db_user)
    return {"id": created["id"], "name": created["name"], "email": created["email"], "role": created["role"]}


@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: DatabaseAdapter = Depends(get_db)):
    user = db.find_one("users", {"email": form_data.username})
    if not user or not verify_password(form_data.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    access_token = create_access_token(subject=user["email"], expires_delta=timedelta(days=1))
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/profile", response_model=UserOut)
def profile(current_user: dict = Depends(get_current_user)):
    return current_user
