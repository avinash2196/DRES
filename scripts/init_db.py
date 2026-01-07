import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from db.models import Base
from db import engine

Base.metadata.create_all(bind=engine)
print("Database initialized")