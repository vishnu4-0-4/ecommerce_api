from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, UserProfile, Address
from app.schemas import (
    UserCreate,
    UserUpdate,
    UserResponse,
    UserProfileCreate,
    UserProfileResponse,
    AddressCreate,
    AddressUpdate,
    AddressResponse,
)

router = APIRouter(prefix="/users", tags=["Users & Addresses"])


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(payload: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    # TODO: replace with real password hashing (e.g. passlib / pwdlib) when adding auth
    fake_hash = f"hashed::{payload.password}"
    user = User(
        name=payload.name,
        email=payload.email,
        password_hash=fake_hash,
        phone=payload.phone,
        role=payload.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.get("/", response_model=List[UserResponse])
def list_users(skip: int = 0, limit: int = 20, db: Session = Depends(get_db)):
    # TODO: restrict to admin via Depends(require_admin)
    return db.query(User).offset(skip).limit(limit).all()


@router.get("/{user_id}", response_model=UserResponse)
def get_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.patch("/{user_id}", response_model=UserResponse)
def update_user(user_id: int, payload: UserUpdate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return user


@router.put("/{user_id}/profile", response_model=UserProfileResponse)
def upsert_user_profile(user_id: int, payload: UserProfileCreate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
    if profile:
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(profile, field, value)
    else:
        profile = UserProfile(user_id=user_id, **payload.model_dump())
        db.add(profile)

    db.commit()
    db.refresh(profile)
    return profile


@router.post("/{user_id}/addresses", response_model=AddressResponse, status_code=status.HTTP_201_CREATED)
def create_address(user_id: int, payload: AddressCreate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if payload.is_default:
        db.query(Address).filter(Address.user_id == user_id).update({"is_default": False})

    address = Address(user_id=user_id, **payload.model_dump())
    db.add(address)
    db.commit()
    db.refresh(address)
    return address


@router.get("/{user_id}/addresses", response_model=List[AddressResponse])
def list_addresses(user_id: int, db: Session = Depends(get_db)):
    return db.query(Address).filter(Address.user_id == user_id).all()


@router.patch("/{user_id}/addresses/{address_id}", response_model=AddressResponse)
def update_address(user_id: int, address_id: int, payload: AddressUpdate, db: Session = Depends(get_db)):
    address = (
        db.query(Address)
        .filter(Address.address_id == address_id, Address.user_id == user_id)
        .first()
    )
    if not address:
        raise HTTPException(status_code=404, detail="Address not found")

    data = payload.model_dump(exclude_unset=True)
    if data.get("is_default"):
        db.query(Address).filter(Address.user_id == user_id).update({"is_default": False})

    for field, value in data.items():
        setattr(address, field, value)
    db.commit()
    db.refresh(address)
    return address


@router.delete("/{user_id}/addresses/{address_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_address(user_id: int, address_id: int, db: Session = Depends(get_db)):
    address = (
        db.query(Address)
        .filter(Address.address_id == address_id, Address.user_id == user_id)
        .first()
    )
    if not address:
        raise HTTPException(status_code=404, detail="Address not found")
    db.delete(address)
    db.commit()
