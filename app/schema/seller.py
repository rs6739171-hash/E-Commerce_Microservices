from pydantic import BaseModel, EmailStr, Field

class BaseSeller(BaseModel):
    name: str = Field(description="Seller display name", examples=["Acme Electronics"])
    email: EmailStr = Field(description="Seller contact and login email", examples=["seller@example.com"])
    zip_code: int | None = Field(default=None, description="Warehouse zip code", examples=[11001])
    address: str | None = Field(default=None, description="Warehouse street address", examples=["123 Market St"])

class SellerCreate(BaseSeller):
    password: str = Field(description="Account password", min_length=6, examples=["StrongPass123!"])

class SellerRead(BaseSeller):
    pass