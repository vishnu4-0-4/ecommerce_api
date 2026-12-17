from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Coupon, CouponUsage
from app.schemas import CouponCreate, CouponResponse, CouponUsageResponse

router = APIRouter(prefix="/coupons", tags=["Coupons"])


@router.post("/", response_model=CouponResponse, status_code=status.HTTP_201_CREATED)
def create_coupon(payload: CouponCreate, db: Session = Depends(get_db)):
    # TODO: require_admin
    if db.query(Coupon).filter(Coupon.code == payload.code.upper()).first():
        raise HTTPException(status_code=400, detail="Coupon code already exists")
    data = payload.model_dump()
    data["code"] = data["code"].upper()
    coupon = Coupon(**data)
    db.add(coupon)
    db.commit()
    db.refresh(coupon)
    return coupon


@router.get("/", response_model=List[CouponResponse])
def list_coupons(db: Session = Depends(get_db)):
    return db.query(Coupon).all()


@router.get("/{coupon_id}/usages", response_model=List[CouponUsageResponse])
def list_coupon_usages(coupon_id: int, db: Session = Depends(get_db)):
    # TODO: require_admin
    return db.query(CouponUsage).filter(CouponUsage.coupon_id == coupon_id).all()
