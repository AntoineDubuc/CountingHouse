"""Billing data model.

NOTE: revenue-export reads the invoices, invoice_lines and payments tables
directly. If you rename or retype a column here, check jobs/revenue-export/export/queries.sql.
"""
from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


