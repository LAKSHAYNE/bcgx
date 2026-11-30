from pydantic import BaseModel
from datetime import datetime

class PermissionCreate(BaseModel):
    user_id: int
    permission_name: str

class PermissionOut(BaseModel):
    id: int
    user_id: int
    permission_name: str
    created_at: datetime

    class Config:
        orm_mode = True
