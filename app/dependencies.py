from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.database import get_db
from app import crud
from app.auth import decode_token
from app.models import UserRole

security = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    token = credentials.credentials
    payload = decode_token(token)
    user_id = payload.get("sub")
    
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
    
    user = crud.get_user(db, int(user_id))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
    
    return user


def get_current_active_user(current_user = Depends(get_current_user)):
    return current_user


def check_owner_or_admin(current_user, resource_user_id):
    if current_user.role == UserRole.ADMIN.value:
        return True
    return current_user.id == resource_user_id


def check_ad_owner_or_admin(current_user, advertisement):
    if current_user.role == UserRole.ADMIN.value:
        return True
    return current_user.id == advertisement.user_id