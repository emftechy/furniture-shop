from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

OrderStatus = Literal["pending", "paid", "shipped", "delivered", "cancelled"]


# ---------- Users and auth ----------
class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=64)

    @field_validator("password")
    @classmethod
    def password_fits_bcrypt(cls, value: str) -> str:
        # bcrypt only reads the first 72 bytes, and unicode characters can use several bytes each.
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password is too long")
        return value


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    is_admin: bool


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Categories ----------
class CategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    description: str = Field(default="", max_length=1000)


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    description: str


# ---------- Products ----------
class ProductCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=5000)
    price_pence: int = Field(gt=0, description="Price in pence, e.g. 32900 means 329.00 GBP")
    stock: int = Field(default=0, ge=0)
    category_id: int
    image_url: Optional[str] = Field(default=None, max_length=500)
    material: Optional[str] = Field(default=None, max_length=100)
    colour: Optional[str] = Field(default=None, max_length=60)
    width_cm: Optional[int] = Field(default=None, gt=0)
    depth_cm: Optional[int] = Field(default=None, gt=0)
    height_cm: Optional[int] = Field(default=None, gt=0)


class ProductUpdate(BaseModel):
    """Every field is optional. Only the fields you send are changed."""

    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    description: Optional[str] = Field(default=None, max_length=5000)
    price_pence: Optional[int] = Field(default=None, gt=0)
    stock: Optional[int] = Field(default=None, ge=0)
    category_id: Optional[int] = None
    image_url: Optional[str] = Field(default=None, max_length=500)
    material: Optional[str] = Field(default=None, max_length=100)
    colour: Optional[str] = Field(default=None, max_length=60)
    width_cm: Optional[int] = Field(default=None, gt=0)
    depth_cm: Optional[int] = Field(default=None, gt=0)
    height_cm: Optional[int] = Field(default=None, gt=0)


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    description: str
    price_pence: int
    stock: int
    image_url: Optional[str]
    material: Optional[str]
    colour: Optional[str]
    width_cm: Optional[int]
    depth_cm: Optional[int]
    height_cm: Optional[int]
    category: CategoryOut


class ProductPage(BaseModel):
    items: List[ProductOut]
    total: int
    page: int
    page_size: int


# ---------- Cart ----------
class CartItemIn(BaseModel):
    product_id: int
    quantity: int = Field(default=1, ge=1, le=99)


class CartItemUpdate(BaseModel):
    quantity: int = Field(ge=1, le=99)


class CartItemOut(BaseModel):
    product: ProductOut
    quantity: int
    line_total_pence: int


class CartOut(BaseModel):
    items: List[CartItemOut]
    item_count: int
    total_pence: int


# ---------- Orders ----------
class OrderCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    address_line1: str = Field(min_length=3, max_length=200)
    address_line2: Optional[str] = Field(default=None, max_length=200)
    city: str = Field(min_length=2, max_length=100)
    postcode: str = Field(min_length=3, max_length=20)
    country: str = Field(default="GB", min_length=2, max_length=2)
    phone: Optional[str] = Field(default=None, max_length=30)


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_id: Optional[int]
    product_name: str
    unit_price_pence: int
    quantity: int


class OrderOut(OrderCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: OrderStatus
    total_pence: int
    paid_at: Optional[datetime] = None
    created_at: datetime
    items: List[OrderItemOut]


class CheckoutSessionOut(BaseModel):
    checkout_url: str


class OrderStatusUpdate(BaseModel):
    status: OrderStatus


class UploadOut(BaseModel):
    url: str


class ForgotPassword(BaseModel):
    email: EmailStr


class ResetPassword(BaseModel):
    token: str = Field(min_length=10, max_length=2000)
    password: str = Field(min_length=8, max_length=64)

    @field_validator("password")
    @classmethod
    def password_fits_bcrypt(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password is too long")
        return value


class MessageOut(BaseModel):
    message: str
