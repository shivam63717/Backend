from __future__ import annotations

from typing import Any

from sqlalchemy.orm import DeclarativeBase, Mapped, declared_attr


class Base(DeclarativeBase):
    """SQLAlchemy declarative base with automatic schema naming."""

    __abstract__ = True

    @declared_attr.directive
    def __tablename__(cls) -> str:
        return cls.__name__.lower()

    __allow_unmapped__ = False

    def as_dict(self) -> dict[str, Any]:
        """Utility for debugging and JSON serialization."""
        return {c.key: getattr(self, c.key) for c in self.__mapper__.columns}

