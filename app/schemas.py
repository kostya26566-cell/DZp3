from pydantic import BaseModel, Field, EmailStr, validator
from datetime import datetime
from typing import Optional
from app.models import UserRole


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6)
    role: Optional[str] = "user"
    
    @validator('role')
    def validate_role(cls, v):
        if v and v not in [UserRole.USER.value, UserRole.ADMIN.value]:
            raise ValueError(f'Role must be "user" or "admin"')
        return v


class UserUpdate(BaseModel):
    username: Optional[str] = Field(None, min_length=3, max_length=100)
    email: Optional[EmailStr] = None
    password: Optional[str] = Field(None, min_length=6)
    role: Optional[str] = None
    
    @validator('role')
    def validate_role(cls, v):
        if v and v not in [UserRole.USER.value, UserRole.ADMIN.value]:
            raise ValueError(f'Role must be "user" or "admin"')
        return v


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class AdvertisementCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1)
    price: float = Field(..., gt=0)


class AdvertisementUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, min_length=1)
    price: Optional[float] = Field(None, gt=0)


class AdvertisementResponse(BaseModel):
    id: int
    title: str
    description: str
    price: float
    user_id: int
    created_at: datetime
    
    class Config:
        from_attributes = True


class AdvertisementSearchParams(BaseModel):
    title: Optional[str] = None
    author: Optional[str] = None
    min_price: Optional[float] = Field(None, gt=0)
    max_price: Optional[float] = Field(None, gt=0)
    skip: int = 0
    limit: int = 20