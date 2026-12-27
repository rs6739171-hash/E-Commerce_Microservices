from pydantic import BaseModel, Field


class AdminDashboardRead(BaseModel):
    admin_name: str = Field(description="Store manager name")
    admin_email: str = Field(description="Store manager email")
    total_products: int = Field(description="Total products in the store")
    total_sellers: int = Field(description="Total registered sellers")
    total_delivery_partners: int = Field(description="Total registered delivery partners")
    total_reviews: int = Field(description="Total customer reviews")
