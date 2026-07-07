from fastapi import FastAPI, HTTPException, Depends, Query, status
from sqlalchemy.orm import Session
from typing import Optional
from app import crud, schemas, models
from app.database import engine, get_db
from app.auth import create_access_token, verify_password
from app.dependencies import (
    get_current_user,
    get_current_active_user,
    check_owner_or_admin,
    check_ad_owner_or_admin
)
from app.models import UserRole

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Advertisement Service API", version="2.0.0")


@app.post("/login", response_model=schemas.TokenResponse)
def login(login_data: schemas.LoginRequest, db: Session = Depends(get_db)):
    user = crud.get_user_by_username(db, login_data.username)
    if not user or not verify_password(login_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )
    
    access_token = create_access_token(data={"sub": str(user.id)})
    return schemas.TokenResponse(access_token=access_token)


@app.post("/user", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    if user.role == UserRole.ADMIN.value:
        existing_admin = db.query(models.User).filter(
            models.User.role == UserRole.ADMIN.value
        ).first()
        
        if existing_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only admin can create another admin. First admin must be created manually."
            )
    
    if crud.get_user_by_username(db, user.username):
        raise HTTPException(status_code=400, detail="Username already exists")
    if crud.get_user_by_email(db, user.email):
        raise HTTPException(status_code=400, detail="Email already exists")
    
    return crud.create_user(db, user)


@app.get("/user", response_model=list[schemas.UserResponse])
def get_all_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user)
):
    if current_user.role != UserRole.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin rights required"
        )
    return crud.get_all_users(db, skip=skip, limit=limit)


@app.get("/user/{user_id}", response_model=schemas.UserResponse)
def get_user(user_id: int, db: Session = Depends(get_db)):
    user = crud.get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@app.patch("/user/{user_id}", response_model=schemas.UserResponse)
def update_user(
    user_id: int,
    user_update: schemas.UserUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user)
):
    if current_user.id != user_id and current_user.role != UserRole.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    user = crud.get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if user_update.username and user_update.username != user.username:
        if crud.get_user_by_username(db, user_update.username):
            raise HTTPException(status_code=400, detail="Username already taken")
    
    if user_update.email and user_update.email != user.email:
        if crud.get_user_by_email(db, user_update.email):
            raise HTTPException(status_code=400, detail="Email already registered")
    
    if user_update.role:
        if current_user.role != UserRole.ADMIN.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only admin can change role"
            )
        if current_user.id == user_id and user_update.role != UserRole.ADMIN.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Admin cannot downgrade own role"
            )
    
    return crud.update_user(db, user_id, user_update)


@app.delete("/user/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user)
):
    if not check_owner_or_admin(current_user, user_id):
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    user = crud.get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    crud.delete_user(db, user_id)
    return None


@app.post("/advertisement", response_model=schemas.AdvertisementResponse, status_code=status.HTTP_201_CREATED)
def create_advertisement(
    advertisement: schemas.AdvertisementCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user)
):
    return crud.create_advertisement(db, advertisement, current_user.id)


@app.get("/advertisement/{advertisement_id}", response_model=schemas.AdvertisementResponse)
def get_advertisement(advertisement_id: int, db: Session = Depends(get_db)):
    db_advertisement = crud.get_advertisement(db, advertisement_id)
    if not db_advertisement:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    return db_advertisement


@app.patch("/advertisement/{advertisement_id}", response_model=schemas.AdvertisementResponse)
def update_advertisement(
    advertisement_id: int,
    advertisement_update: schemas.AdvertisementUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user)
):
    db_advertisement = crud.get_advertisement(db, advertisement_id)
    if not db_advertisement:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    
    if not check_ad_owner_or_admin(current_user, db_advertisement):
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    return crud.update_advertisement(db, advertisement_id, advertisement_update)


@app.delete("/advertisement/{advertisement_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_advertisement(
    advertisement_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user)
):
    db_advertisement = crud.get_advertisement(db, advertisement_id)
    if not db_advertisement:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    
    if not check_ad_owner_or_admin(current_user, db_advertisement):
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    crud.delete_advertisement(db, advertisement_id)
    return None


@app.get("/advertisement", response_model=list[schemas.AdvertisementResponse])
def search_advertisements(
    title: Optional[str] = Query(None, description="Поиск по заголовку"),
    author: Optional[str] = Query(None, description="Поиск по автору"),
    min_price: Optional[float] = Query(None, gt=0, description="Минимальная цена"),
    max_price: Optional[float] = Query(None, gt=0, description="Максимальная цена"),
    skip: int = Query(0, ge=0, description="Количество пропускаемых записей"),
    limit: int = Query(20, ge=1, le=100, description="Максимальное количество записей"),
    db: Session = Depends(get_db)
):
    search_params = schemas.AdvertisementSearchParams(
        title=title,
        author=author,
        min_price=min_price,
        max_price=max_price,
        skip=skip,
        limit=limit
    )
    return crud.search_advertisements(db, search_params)