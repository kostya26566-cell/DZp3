from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from typing import Optional, List
from app.models import Advertisement
from app.schemas import AdvertisementCreate, AdvertisementUpdate, AdvertisementSearchParams

class AdvertisementCRUD:
    @staticmethod
    async def create(db: AsyncSession, ad_data: AdvertisementCreate) -> Advertisement:
        db_ad = Advertisement(**ad_data.model_dump())
        db.add(db_ad)
        await db.commit()
        await db.refresh(db_ad)
        return db_ad

    @staticmethod
    async def get(db: AsyncSession, ad_id: int) -> Optional[Advertisement]:
        result = await db.execute(select(Advertisement).where(Advertisement.id == ad_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def update(db: AsyncSession, ad_id: int, ad_data: AdvertisementUpdate) -> Optional[Advertisement]:
        db_ad = await AdvertisementCRUD.get(db, ad_id)
        if not db_ad:
            return None
        
        update_data = ad_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_ad, field, value)
        
        await db.commit()
        await db.refresh(db_ad)
        return db_ad

    @staticmethod
    async def delete(db: AsyncSession, ad_id: int) -> bool:
        db_ad = await AdvertisementCRUD.get(db, ad_id)
        if not db_ad:
            return False
        
        await db.delete(db_ad)
        await db.commit()
        return True

    @staticmethod
    async def search(db: AsyncSession, params: AdvertisementSearchParams) -> List[Advertisement]:
        query = select(Advertisement)
        conditions = []
        
        if params.title:
            conditions.append(Advertisement.title.ilike(f"%{params.title}%"))
        if params.author:
            conditions.append(Advertisement.author.ilike(f"%{params.author}%"))
        if params.min_price is not None:
            conditions.append(Advertisement.price >= params.min_price)
        if params.max_price is not None:
            conditions.append(Advertisement.price <= params.max_price)
        
        if conditions:
            query = query.where(and_(*conditions))
        
        result = await db.execute(query.order_by(Advertisement.created_at.desc()))
        return result.scalars().all()