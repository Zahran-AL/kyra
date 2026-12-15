from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings

engine = create_engine(str(settings.database_url), pool_pre_ping=True)
Session = sessionmaker(engine, expire_on_commit=False)
