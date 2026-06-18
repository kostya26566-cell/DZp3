from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from app.database import get_db
from app.schemas import (
    AdvertisementCreate,
    AdvertisementUpdate,
    AdvertisementResponse,
    AdvertisementSearchParams
)
from app.crud import AdvertisementCRUD

router = APIRouter(prefix="/advertisement", tags=["advertisements"])

@router.post("/", response_model=AdvertisementResponse, status_code=status.HTTP_201_CREATED)
async def create_advertisement(
    ad_data: AdvertisementCreate,
    db: AsyncSession = Depends(get_db)
):
    return await AdvertisementCRUD.create(db, ad_data)

@router.patch("/{advertisement_id}", response_model=AdvertisementResponse)
async def update_advertisement(
    advertisement_id: int,
    ad_data: AdvertisementUpdate,
    db: AsyncSession = Depends(get_db)
):
    updated_ad = await AdvertisementCRUD.update(db, advertisement_id, ad_data)
    if not updated_ad:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    return updated_ad

@router.delete("/{advertisement_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_advertisement(
    advertisement_id: int,
    db: AsyncSession = Depends(get_db)
):
    deleted = await AdvertisementCRUD.delete(db, advertisement_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Advertisement not found")

@router.get("/{advertisement_id}", response_model=AdvertisementResponse)
async def get_advertisement(
    advertisement_id: int,
    db: AsyncSession = Depends(get_db)
):
    ad = await AdvertisementCRUD.get(db, advertisement_id)
    if not ad:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    return ad

@router.get("/", response_model=list[AdvertisementResponse])
async def search_advertisements(
    title: Optional[str] = Query(None),
    author: Optional[str] = Query(None),
    min_price: Optional[float] = Query(None, ge=0),
    max_price: Optional[float] = Query(None, ge=0),
    db: AsyncSession = Depends(get_db)
):
    params = AdvertisementSearchParams(
        title=title,
        author=author,
        min_price=min_price,
        max_price=max_price
    )
    return await AdvertisementCRUD.search(db, params)