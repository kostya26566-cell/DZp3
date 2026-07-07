from sqlalchemy.orm import Session
from app import models, schemas
from typing import Optional
from app.auth import get_password_hash


def create_user(db: Session, user: schemas.UserCreate):
    hashed_password = get_password_hash(user.password)
    db_user = models.User(
        username=user.username,
        email=user.email,
        password_hash=hashed_password,
        role=user.role or "user"
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def get_user(db: Session, user_id: int):
    return db.query(models.User).filter(models.User.id == user_id).first()


def get_all_users(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.User).offset(skip).limit(limit).all()


def get_user_by_username(db: Session, username: str):
    return db.query(models.User).filter(models.User.username == username).first()


def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(models.User.email == email).first()


def update_user(db: Session, user_id: int, user_update: schemas.UserUpdate):
    db_user = get_user(db, user_id)
    if not db_user:
        return None
    
    update_data = user_update.model_dump(exclude_unset=True)
    if "password" in update_data:
        update_data["password_hash"] = get_password_hash(update_data.pop("password"))
    
    for field, value in update_data.items():
        setattr(db_user, field, value)
    
    db.commit()
    db.refresh(db_user)
    return db_user


def delete_user(db: Session, user_id: int):
    db_user = get_user(db, user_id)
    if not db_user:
        return False
    
    db.delete(db_user)
    db.commit()
    return True


def create_advertisement(db: Session, advertisement: schemas.AdvertisementCreate, user_id: int):
    db_advertisement = models.Advertisement(
        **advertisement.model_dump(),
        user_id=user_id
    )
    db.add(db_advertisement)
    db.commit()
    db.refresh(db_advertisement)
    return db_advertisement


def get_advertisement(db: Session, advertisement_id: int):
    return db.query(models.Advertisement).filter(models.Advertisement.id == advertisement_id).first()


def update_advertisement(db: Session, advertisement_id: int, advertisement_update: schemas.AdvertisementUpdate):
    db_advertisement = get_advertisement(db, advertisement_id)
    if not db_advertisement:
        return None
    
    update_data = advertisement_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_advertisement, field, value)
    
    db.commit()
    db.refresh(db_advertisement)
    return db_advertisement


def delete_advertisement(db: Session, advertisement_id: int):
    db_advertisement = get_advertisement(db, advertisement_id)
    if not db_advertisement:
        return False
    
    db.delete(db_advertisement)
    db.commit()
    return True


def search_advertisements(db: Session, params: schemas.AdvertisementSearchParams):
    query = db.query(models.Advertisement)
    
    if params.title:
        query = query.filter(models.Advertisement.title.ilike(f"%{params.title}%"))
    
    if params.author:
        query = query.join(models.User).filter(models.User.username.ilike(f"%{params.author}%"))
    
    if params.min_price is not None:
        query = query.filter(models.Advertisement.price >= params.min_price)
    
    if params.max_price is not None:
        query = query.filter(models.Advertisement.price <= params.max_price)
    
    return query.order_by(models.Advertisement.created_at.desc()).offset(params.skip).limit(params.limit).all()