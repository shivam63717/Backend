from __future__ import annotations

from dataclasses import dataclass
from math import ceil

from fastapi import HTTPException, Query, status

from app.core.config import get_settings

settings = get_settings()


@dataclass(slots=True)
class Pagination:
    page: int
    page_size: int
    total: int

    @property
    def pages(self) -> int:
        if self.total == 0:
            return 0
        return ceil(self.total / self.page_size)

    def meta(self) -> dict[str, int]:
        return {"page": self.page, "page_size": self.page_size, "pages": self.pages, "total": self.total}


def pagination_params(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=settings.default_page_size, ge=1, le=settings.max_page_size, description="Items per page"),
) -> tuple[int, int]:
    if page_size > settings.max_page_size:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "errors": [
                    {
                        "code": "VALIDATION_ERROR",
                        "field": "page_size",
                        "message": f"Max page size is {settings.max_page_size}",
                    }
                ],
                "data": None,
                "meta": {},
            },
        )
    return page, page_size

