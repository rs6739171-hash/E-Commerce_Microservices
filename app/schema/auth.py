from pydantic import BaseModel, Field


class GoogleLoginRequest(BaseModel):
    credential: str = Field(description="Google Identity Services ID token (JWT)")
