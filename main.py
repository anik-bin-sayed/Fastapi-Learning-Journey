from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from database import Base, engine
from passlib.context import CryptContext
from jose import jwt, JWTError

from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from typing import List

from database import get_db
from crud import (
    get_user_by_username,
    create_user,
    get_all_user,
    get_user as get_single_user,
    create_post as create_new_post,
    get_all_post,
    get_post as get_single_post,
    update_post as update_single_post,
    delete_post as delete_single_post,
)
from schemas import (
    UserResponse,
    UserCreate,
    PostResponse,
    PostCreate,
    PostUpdate,
    UserLogin,
)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Blog API")

SECRET_KEY = "SECRET_KEY"
ALGORITHM = "HS256"
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def create_token(data: dict):
    to_encode = data.copy()
    to_encode["exp"] = datetime.utcnow() + timedelta(minutes=30)
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

    user = get_user_by_username(db, username)
    if not user:
        raise HTTPException(status_code=401, detail="User not found!")
    return user


# auth route


@app.post("/auth/register", response_model=UserResponse, status_code=201)
def register(user: UserCreate, db: Session = Depends(get_db)):
    return create_user(db, user)


@app.post(
    "/auth/login",
)
def login(login_data: UserLogin, db: Session = Depends(get_db)):
    user = get_user_by_username(db, login_data.username)

    if not user or not pwd_context.verify(login_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Wrong credentials")

    token = create_token({"sub": user.username, "role": user.role})

    return {"access_token": token, "token_type": "bearer"}


@app.get("/users/me", response_model=UserResponse)
def get_me(current_user=Depends(get_current_user)):
    return current_user


@app.get("/users", response_model=List[UserResponse])
def get_users(skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    return get_all_user(db, skip, limit)


@app.get("/users/{user_id}", response_model=UserResponse)
def get_user(user_id: int, db: Session = Depends(get_db)):
    return get_single_user(db, user_id)


# post
@app.post("/post", response_model=PostResponse, status_code=201)
def create_post(
    post: PostCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return create_new_post(db, post, current_user.id)


@app.get("/posts", response_model=List[PostResponse])
def get_posts(
    skip: int = 0,
    limit: int = 10,
    published_only: bool = False,
    db: Session = Depends(get_db),
):
    return get_all_post(db, skip, limit, publish_only=published_only)


@app.get("/post", response_model=PostResponse)
def get_post(post_id: int, db: Session = Depends(get_db)):
    return get_single_post(db, post_id)


@app.patch("/posts/{post_id}", response_model=PostResponse)
def update_post(
    post_id: int,
    post: PostUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return update_single_post(db, post_id, post, current_user.id)


@app.delete("/posts/{post_id}", status_code=204)
def delete_post(
    post_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)
):
    delete_single_post(db, post_id, current_user.id)
