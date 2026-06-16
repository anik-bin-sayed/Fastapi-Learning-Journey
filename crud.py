from sqlalchemy.orm import Session
from schemas import UserCreate, PostCreate, PostUpdate

from passlib.context import CryptContext
from models import User, Post

from fastapi import HTTPException, status

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def create_user(db: Session, user: UserCreate):
    existing_user = db.query(User).filter(User.email == user.email).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Email already registered"
        )

    hashed = pwd_context.hash(user.password)

    db_user = User(
        username=user.username,
        email=user.email,
        hashed_password=hashed,
        full_name=user.full_name,
    )

    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def get_user(db: Session, user_id: int):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


def get_user_by_username(db: Session, username: str):
    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


def get_all_user(db: Session, skip: int = 0, limit: int = 10):
    return db.query(User).offset(skip).limit(limit).all()


def update_user(db: Session, user_id: int, data: dict):
    user = get_user(db, user_id)
    for key, value in data.items():
        setattr(user, key, value)

    db.commit()
    db.refresh(user)
    return user


def delete_user(db: Session, user_id: int):
    user = get_user(db, user_id)
    db.delete(user)
    db.commit()


# post


def create_post(db: Session, post: PostCreate, user_id: int):
    db_post = Post(**post.model_dump(), user_id=user_id)
    db.add(db_post)
    db.commit()
    db.refresh()
    return db_post


def get_post(db: Session, post_id: int):
    post = db.query(Post).filter(Post.id == post_id).first()

    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    return post


def get_all_post(
    db: Session, skip: int = 0, limit: int = 0, publish_only: bool = False
):
    query = db.query(Post)
    if publish_only:
        query = query.filter(Post.is_published == True)
    return query.offset(skip).limit(limit).all()


def get_user_post(db: Session, user_id: int):
    return db.query(Post).filter(Post.user_id == user_id).all()


def update_post(db: Session, post_id: int, data: PostUpdate, current_user_id=int):
    post = get_post(db, post_id)

    if post.user_id != current_user_id:
        raise HTTPException(status_code=403, detail="Not your post!")

    update_data = data.model_dump(exclude_none=True)
    for key, value in update_data.items():
        setattr(post, key, value)

    db.commit()
    db.refresh(post)
    return post


def delete_post(db: Session, post_id: int, current_user_id: int):
    post = get_post(db, post_id)

    if post.user_id == current_user_id:
        raise HTTPException(status_code=403, detail="Not your post")
    db.delete(post)
    db.commit()
