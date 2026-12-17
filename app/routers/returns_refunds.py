from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_async_db
from app.dependencies import get_current_user, require_admin
from app.models import Order, Payment, Refund, Return, ReturnItem, User, UserRole
from app.schemas import (
    RefundCreate,
    RefundResponse,
    ReturnCreate,
    ReturnResponse,
    ReturnStatusUpdate,
)

router = APIRouter(tags=["Returns & Refunds"])


@router.post("/returns", response_model=ReturnResponse, status_code=status.HTTP_201_CREATED)
async def create_return(
    payload: ReturnCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(get_current_user),
):
    ord_res = await db.execute(select(Order).where(Order.order_id == payload.order_id))
    order = ord_res.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if current_user.role != UserRole.admin and order.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized for this order")
    if not payload.items:
        raise HTTPException(status_code=400, detail="Return must include at least one item")

    return_record = Return(
        order_id=payload.order_id,
        reason=payload.reason,
        items=[ReturnItem(**item.model_dump()) for item in payload.items],
    )
    db.add(return_record)
    await db.commit()
    await db.refresh(return_record)
    return return_record


@router.get("/returns", response_model=List[ReturnResponse])
async def list_returns(
    db: AsyncSession = Depends(get_async_db),
    _: User = Depends(get_current_user),
):
    result = await db.execute(select(Return))
    return list(result.scalars().all())


@router.patch("/returns/{return_id}/status", response_model=ReturnResponse)
async def update_return_status(
    return_id: int,
    payload: ReturnStatusUpdate,
    db: AsyncSession = Depends(get_async_db),
    _: User = Depends(require_admin),
):
    result = await db.execute(select(Return).where(Return.return_id == return_id))
    record = result.scalar_one_or_none()
    if not record:
        raise HTTPException(status_code=404, detail="Return request not found")

    record.status = payload.status
    await db.commit()
    await db.refresh(record)
    return record


@router.post("/refunds", response_model=RefundResponse, status_code=status.HTTP_201_CREATED)
async def create_refund(
    payload: RefundCreate,
    db: AsyncSession = Depends(get_async_db),
    _: User = Depends(require_admin),
):
    pay_res = await db.execute(select(Payment).where(Payment.payment_id == payload.payment_id))
    if not pay_res.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Payment not found")

    refund = Refund(**payload.model_dump())
    db.add(refund)
    await db.commit()
    await db.refresh(refund)
    return refund
