from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_async_db
from app.dependencies import require_admin
from app.models import Coupon, CouponUsage, User
from app.schemas import CouponCreate, CouponResponse, CouponUsageResponse

router = APIRouter(prefix="/coupons", tags=["Coupons"])


@router.post("/", response_model=CouponResponse, status_code=status.HTTP_201_CREATED)
async def create_coupon(
    payload: CouponCreate,
    db: AsyncSession = Depends(get_async_db),
    _: User = Depends(require_admin),
):
    code = payload.code.upper()
    existing = await db.execute(select(Coupon).where(Coupon.code == code))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Coupon code already exists")

    data = payload.model_dump()
    data["code"] = code
    coupon = Coupon(**data)
    db.add(coupon)
    await db.commit()
    await db.refresh(coupon)
    return coupon


@router.get("/", response_model=List[CouponResponse])
async def list_coupons(db: AsyncSession = Depends(get_async_db)):
    result = await db.execute(select(Coupon))
    return list(result.scalars().all())


@router.get("/{coupon_id}/usages", response_model=List[CouponUsageResponse])
async def list_coupon_usages(
    coupon_id: int,
    db: AsyncSession = Depends(get_async_db),
    _: User = Depends(require_admin),
):
    result = await db.execute(select(CouponUsage).where(CouponUsage.coupon_id == coupon_id))
    return list(result.scalars().all())
