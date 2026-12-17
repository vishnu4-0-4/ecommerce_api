from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Return, ReturnItem, Refund, Order, Payment
from app.schemas import (
    ReturnCreate,
    ReturnStatusUpdate,
    ReturnResponse,
    RefundCreate,
    RefundResponse,
)

router = APIRouter(tags=["Returns & Refunds"])


@router.post("/returns", response_model=ReturnResponse, status_code=status.HTTP_201_CREATED)
def create_return(payload: ReturnCreate, db: Session = Depends(get_db)):
    if not db.query(Order).filter(Order.order_id == payload.order_id).first():
        raise HTTPException(status_code=404, detail="Order not found")
    if not payload.items:
        raise HTTPException(status_code=400, detail="Return must include at least one item")

    return_record = Return(
        order_id=payload.order_id,
        reason=payload.reason,
        items=[ReturnItem(**item.model_dump()) for item in payload.items],
    )
    db.add(return_record)
    db.commit()
    db.refresh(return_record)
    return return_record


@router.get("/returns", response_model=List[ReturnResponse])
def list_returns(db: Session = Depends(get_db)):
    return db.query(Return).all()


@router.patch("/returns/{return_id}/status", response_model=ReturnResponse)
def update_return_status(return_id: int, payload: ReturnStatusUpdate, db: Session = Depends(get_db)):
    # TODO: require_admin
    record = db.query(Return).filter(Return.return_id == return_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Return request not found")
    record.status = payload.status
    db.commit()
    db.refresh(record)
    return record


@router.post("/refunds", response_model=RefundResponse, status_code=status.HTTP_201_CREATED)
def create_refund(payload: RefundCreate, db: Session = Depends(get_db)):
    # TODO: require_admin
    if not db.query(Payment).filter(Payment.payment_id == payload.payment_id).first():
        raise HTTPException(status_code=404, detail="Payment not found")
    refund = Refund(**payload.model_dump())
    db.add(refund)
    db.commit()
    db.refresh(refund)
    return refund
