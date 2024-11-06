import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_billing.db")

import pytest
from fastapi.testclient import TestClient

from app.db import Base, engine
from app.main import app


