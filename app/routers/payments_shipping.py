from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_async_db

from app.models import Payment, Shipment, Order
from app.schemas import (
    PaymentCreate,
    PaymentResponse,
    ShipmentCreate,
    ShipmentUpdate,
    ShipmentResponse,
)

router = APIRouter(tags=["Payments & Shipping"])


@router.post("/payments", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
def create_payment(payload: PaymentCreate, db: Session = Depends(get_async_db)):
    if not db.query(Order).filter(Order.order_id == payload.order_id).first():
        raise HTTPException(status_code=404, detail="Order not found")
    payment = Payment(**payload.model_dump())
    db.add(payment)
    db.commit()
    db.refresh(payment)
    return payment


@router.get("/payments/{payment_id}", response_model=PaymentResponse)
def get_payment(payment_id: int, db: Session = Depends(get_async_db)):
    payment = db.query(Payment).filter(Payment.payment_id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    return payment


@router.post("/shipments", response_model=ShipmentResponse, status_code=status.HTTP_201_CREATED)
def create_shipment(payload: ShipmentCreate, db: Session = Depends(get_async_db)):
    # TODO: require_admin
    if not db.query(Order).filter(Order.order_id == payload.order_id).first():
        raise HTTPException(status_code=404, detail="Order not found")
    if db.query(Shipment).filter(Shipment.order_id == payload.order_id).first():
        raise HTTPException(status_code=400, detail="Shipment already exists for this order")
    shipment = Shipment(**payload.model_dump())
    db.add(shipment)
    db.commit()
    db.refresh(shipment)
    return shipment


@router.patch("/shipments/{shipment_id}", response_model=ShipmentResponse)
def update_shipment(shipment_id: int, payload: ShipmentUpdate, db: Session = Depends(get_async_db)):
    # TODO: require_admin
    shipment = db.query(Shipment).filter(Shipment.shipment_id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(shipment, field, value)
    db.commit()
    db.refresh(shipment)
    return shipment
