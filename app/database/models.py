from uuid import uuid4

from sqlalchemy import Column, DateTime, Float, Integer, Text, func
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class Record(Base):
    __tablename__ = "verification_logs"
    id = Column(Text, primary_key=True, default=lambda: str(uuid4()))
    timestamp = Column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), index=True
    )
    experiment_id = Column(Text)
    pair_id = Column(Text)
    model_type = Column(Text, nullable=False)
    similarity_score = Column(Float, nullable=False)
    threshold = Column(Float, nullable=False)
    ground_truth = Column(Integer)
    decision = Column(Text, nullable=False)
    inference_latency_ms = Column(Float, nullable=False)
    is_correct = Column(Integer)
