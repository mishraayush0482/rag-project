from fastapi import APIRouter, HTTPException
from app.models.user import UserSignup, UserLogin
from app.database import users_collection
from app.auth.auth import hash_password, verify_password, create_access_token
from app.auth.dependencies import is_admin

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/signup")
def signup(user: UserSignup):

    existing = users_collection.find_one({"email": user.email})

    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    users_collection.insert_one({
        "name": user.name,
        "email": user.email,
        "password": hash_password(user.password),
        "role": "user",
    })

    return {"message": "User registered successfully"}


@router.post("/login")
def login(user: UserLogin):

    db_user = users_collection.find_one({"email": user.email})

    if not db_user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not verify_password(user.password, db_user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    role = "admin" if is_admin(db_user) else "user"

    token = create_access_token({
        "sub": str(db_user["_id"]),
        "email": db_user["email"],
        "role": role,
    })

    return {
        "access_token": token,
        "token_type": "bearer",
        "name": db_user["name"],
        "role": role,
    }
