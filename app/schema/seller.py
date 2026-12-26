from pydantic import BaseModel, EmailStr

class BaseSeller(BaseModel):
    name:str
    email:EmailStr
    zip_code:int | None = None
    address : str | None = None

class SellerCreate(BaseSeller):
    password:str

class SellerRead(BaseSeller):
    pass