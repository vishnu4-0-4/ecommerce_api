from contextlib import asynccontextmanager
from fastapi import FastAPI

from app import models  # noqa: F401
from app.database import Base, async_engine
from app.routers import (
    cart_wishlist,
    coupons,
    orders,
    payments_shipping,
    products,
    returns_refunds,
    reviews,
    users,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await async_engine.dispose()


app = FastAPI(title="E-Commerce API", version="0.2.0", lifespan=lifespan)


@app.get("/", tags=["Root"])
async def root():
    return {"message": "E-Commerce API is running", "docs": "/docs"}


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok"}


app.include_router(users.router)
app.include_router(products.router)
app.include_router(cart_wishlist.router)
app.include_router(coupons.router)
app.include_router(orders.router)
app.include_router(payments_shipping.router)
app.include_router(returns_refunds.router)
app.include_router(reviews.router)
