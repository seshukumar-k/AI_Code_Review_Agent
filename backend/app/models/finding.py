from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class Finding(Base):
    __tablename__ = "findings"

    id = Column(Integer, primary_key=True, index=True)

    review_id = Column(
        Integer,
        ForeignKey("reviews.id"),
        nullable=False
    )

    category = Column(String, nullable=False)
    severity = Column(String, nullable=False)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)

    file_path = Column(String, nullable=True)
    line_number = Column(Integer, nullable=True)
    suggestion = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    review = relationship("Review", back_populates="findings")