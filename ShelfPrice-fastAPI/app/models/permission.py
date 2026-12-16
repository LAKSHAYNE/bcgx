from sqlalchemy import Column, BigInteger, String, TIMESTAMP, ForeignKey, func
from app.database import Base

class Permission(Base):
    __tablename__ = "permissions"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    permission_name = Column(String(255), nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())
