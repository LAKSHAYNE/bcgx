from sqlalchemy import Column, BigInteger, String, Text, Boolean, TIMESTAMP, ForeignKey, func
from app.database import Base


class Dashboard(Base):
    """A saved prompt dashboard. Stores the plan (titles, SQL, chart types), not the
    data: opening it re-runs the queries against ClickHouse, so numbers stay current."""
    __tablename__ = "dashboards"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    owner_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    prompt = Column(Text, nullable=False)
    spec = Column(Text, nullable=False)  # JSON
    shared = Column(Boolean, nullable=False, default=False)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
