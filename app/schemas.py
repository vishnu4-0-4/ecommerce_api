from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models import (
    UserRole,
    DiscountType,
    OrderStatus,
    PaymentStatus,
    ShipmentStatus,
    ReturnStatus,
    RefundStatus,
)


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"



# ===================== USERS =====================
class UserBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    email: EmailStr
    phone: Optional[str] = Field(None, max_length=20)
    role: UserRole = UserRole.customer


class UserCreate(UserBase):
    password: str = Field(..., min_length=8)


class UserUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=120)
    phone: Optional[str] = Field(None, max_length=20)


class UserResponse(ORMBase, UserBase):
    user_id: int
    created_at: datetime


class UserProfileBase(BaseModel):
    image_url: Optional[str] = None
    date_of_birth: Optional[date] = None
    gender: Optional[str] = None


class UserProfileCreate(UserProfileBase):
    pass


class UserProfileResponse(ORMBase, UserProfileBase):
    user_id: int


class AddressBase(BaseModel):
    full_name: str
    phone: str
    address_line: str
    city: str
    state: str
    postal_code: str
    country: str
    is_default: bool = False


class AddressCreate(AddressBase):
    pass


class AddressUpdate(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    address_line: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None
    is_default: Optional[bool] = None


class AddressResponse(ORMBase, AddressBase):
    address_id: int
    user_id: int


# ===================== PRODUCTS =====================
class CategoryBase(BaseModel):
    parent_category_id: Optional[int] = None
    name: str = Field(..., max_length=100)
    description: Optional[str] = None


class CategoryCreate(CategoryBase):
    pass


class CategoryResponse(ORMBase, CategoryBase):
    category_id: int


class ProductImageBase(BaseModel):
    variant_id: Optional[int] = None
    image_url: str
    is_primary: bool = False
    sort_order: int = 0


class ProductImageCreate(ProductImageBase):
    pass


class ProductImageResponse(ORMBase, ProductImageBase):
    image_id: int
    product_id: int


class ProductVariantBase(BaseModel):
    sku: str = Field(..., max_length=100)
    size: Optional[str] = None
    color: Optional[str] = None
    price: Decimal = Field(..., gt=0, decimal_places=2)
    stock: int = Field(0, ge=0)
    is_active: bool = True


class ProductVariantCreate(ProductVariantBase):
    pass


class ProductVariantUpdate(BaseModel):
    size: Optional[str] = None
    color: Optional[str] = None
    price: Optional[Decimal] = Field(None, gt=0, decimal_places=2)
    stock: Optional[int] = Field(None, ge=0)
    is_active: Optional[bool] = None


class ProductVariantResponse(ORMBase, ProductVariantBase):
    variant_id: int
    product_id: int


class ProductBase(BaseModel):
    category_id: int
    name: str = Field(..., max_length=200)
    description: Optional[str] = None
    brand: Optional[str] = None
    is_active: bool = True


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    category_id: Optional[int] = None
    name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    brand: Optional[str] = None
    is_active: Optional[bool] = None


class ProductResponse(ORMBase, ProductBase):
    product_id: int
    created_at: datetime
    updated_at: datetime
    variants: List[ProductVariantResponse] = []
    images: List[ProductImageResponse] = []


# ===================== CART AND WISHLIST =====================
class CartItemBase(BaseModel):
    variant_id: int
    quantity: int = Field(..., gt=0)


class CartItemCreate(CartItemBase):
    pass


class CartItemResponse(ORMBase, CartItemBase):
    cart_id: int


class CartResponse(ORMBase):
    cart_id: int
    user_id: int
    created_at: datetime
    updated_at: datetime
    items: List[CartItemResponse] = []


class WishlistCreate(BaseModel):
    product_id: int


class WishlistResponse(ORMBase):
    user_id: int
    product_id: int
    created_at: datetime


# ===================== COUPONS =====================
class CouponBase(BaseModel):
    code: str = Field(..., max_length=50)
    discount_type: DiscountType
    discount_value: Decimal = Field(..., gt=0, decimal_places=2)
    min_order_amount: Decimal = Field(Decimal("0.00"), ge=0, decimal_places=2)
    start_date: datetime
    expiry_date: datetime
    usage_limit: Optional[int] = Field(None, gt=0)
    per_user_limit: Optional[int] = Field(1, gt=0)
    is_active: bool = True


class CouponCreate(CouponBase):
    pass


class CouponResponse(ORMBase, CouponBase):
    coupon_id: int


class CouponUsageResponse(ORMBase):
    usage_id: int
    coupon_id: int
    user_id: int
    order_id: int
    used_at: datetime


# ===================== ORDERS =====================
class OrderItemCreate(BaseModel):
    variant_id: int
    quantity: int = Field(..., gt=0)


class OrderItemResponse(ORMBase):
    order_item_id: int
    order_id: int
    variant_id: int
    product_name: str
    size: Optional[str] = None
    color: Optional[str] = None
    quantity: int
    unit_price: Decimal


class OrderStatusHistoryResponse(ORMBase):
    history_id: int
    order_id: int
    status: OrderStatus
    note: Optional[str] = None
    changed_at: datetime


class OrderCreate(BaseModel):
    coupon_code: Optional[str] = None
    ship_full_name: str
    ship_phone: str
    ship_address_line: str
    ship_city: str
    ship_state: str
    ship_postal_code: str
    ship_country: str
    items: List[OrderItemCreate]


class OrderStatusUpdate(BaseModel):
    order_status: OrderStatus
    note: Optional[str] = None


class OrderResponse(ORMBase):
    order_id: int
    user_id: int
    coupon_id: Optional[int] = None
    subtotal: Decimal
    discount_amount: Decimal
    shipping_fee: Decimal
    tax: Decimal
    total_amount: Decimal
    order_status: OrderStatus
    ship_full_name: str
    ship_phone: str
    ship_address_line: str
    ship_city: str
    ship_state: str
    ship_postal_code: str
    ship_country: str
    created_at: datetime
    updated_at: datetime
    items: List[OrderItemResponse] = []
    status_history: List[OrderStatusHistoryResponse] = []


# ===================== PAYMENT AND SHIPPING =====================
class PaymentCreate(BaseModel):
    order_id: int
    method: str
    amount: Decimal = Field(..., gt=0, decimal_places=2)
    transaction_id: Optional[str] = None


class PaymentResponse(ORMBase):
    payment_id: int
    order_id: int
    method: str
    status: PaymentStatus
    transaction_id: Optional[str] = None
    amount: Decimal
    created_at: datetime


class ShipmentCreate(BaseModel):
    order_id: int
    tracking_number: Optional[str] = None


class ShipmentUpdate(BaseModel):
    tracking_number: Optional[str] = None
    status: Optional[ShipmentStatus] = None
    shipped_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None


class ShipmentResponse(ORMBase):
    shipment_id: int
    order_id: int
    tracking_number: Optional[str] = None
    status: ShipmentStatus
    shipped_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None


# ===================== RETURNS AND REFUNDS =====================
class ReturnItemCreate(BaseModel):
    order_item_id: int
    quantity: int = Field(..., gt=0)


class ReturnItemResponse(ORMBase, ReturnItemCreate):
    return_id: int


class ReturnCreate(BaseModel):
    order_id: int
    reason: str
    items: List[ReturnItemCreate]


class ReturnStatusUpdate(BaseModel):
    status: ReturnStatus


class ReturnResponse(ORMBase):
    return_id: int
    order_id: int
    reason: str
    status: ReturnStatus
    created_at: datetime
    updated_at: datetime
    items: List[ReturnItemResponse] = []


class RefundCreate(BaseModel):
    payment_id: int
    return_id: Optional[int] = None
    amount: Decimal = Field(..., gt=0, decimal_places=2)
    transaction_id: Optional[str] = None


class RefundResponse(ORMBase):
    refund_id: int
    payment_id: int
    return_id: Optional[int] = None
    amount: Decimal
    status: RefundStatus
    transaction_id: Optional[str] = None
    created_at: datetime


# ===================== REVIEWS =====================
class ReviewCreate(BaseModel):
    product_id: int
    rating: int = Field(..., ge=1, le=5)
    review_text: Optional[str] = None


class ReviewUpdate(BaseModel):
    rating: Optional[int] = Field(None, ge=1, le=5)
    review_text: Optional[str] = None


class ReviewResponse(ORMBase):
    review_id: int
    user_id: int
    product_id: int
    rating: int
    review_text: Optional[str] = None
    created_at: datetime
