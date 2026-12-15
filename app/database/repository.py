from sqlalchemy import case, func, select

from app.database.connection import Session
from app.database.models import Record as R


def save(values):
    with Session.begin() as db:
        row = R(**values)
        db.add(row)
        db.flush()
        return row


def history(page, size, model, decision):
    conditions = []
    if model:
        conditions.append(R.model_type == model)
    if decision:
        conditions.append(R.decision == decision)
    with Session() as db:
        total = db.scalar(select(func.count()).select_from(R).where(*conditions))
        items = db.scalars(
            select(R)
            .where(*conditions)
            .order_by(R.timestamp.desc(), R.id)
            .limit(size)
            .offset((page - 1) * size)
        ).all()
        return dict(total=total, items=items)


def summary():
    stmt = select(
        func.count().label("attempts"),
        func.count(R.is_correct).label("labeled"),
        func.avg(case((R.decision == "VERIFIED", 1), else_=0)).label("acceptance_rate"),
        func.avg(R.is_correct).label("accuracy"),
        func.avg(R.inference_latency_ms).label("mean_ms"),
    ).select_from(R)
    with Session() as db:
        return dict(db.execute(stmt).mappings().one())
