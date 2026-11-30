from pydantic import BaseModel, EmailStr
from datetime import datetime


# Request schema — for creating a user
class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str


# Response schema — for sending user data back to client
class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True  # lets Pydantic work with SQLAlchemy objects
