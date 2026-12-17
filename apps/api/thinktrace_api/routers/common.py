"""Parameters and response parts shared by the content routers."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any

from fastapi import Path, Query
from pydantic import BaseModel

from thinktrace_api.errors import AppError
from thinktrace_api.text_search import MAX_QUERY_LENGTH

SLUG_PATTERN = r"^[a-z0-9][a-z0-9._-]*$"
MAX_SLUG_LENGTH = 120

Slug = Annotated[str, Path(pattern=SLUG_PATTERN, max_length=MAX_SLUG_LENGTH)]
SearchText = Annotated[str | None, Query(min_length=1, max_length=MAX_QUERY_LENGTH, description="Words to look for.")]
SlugFilter = Annotated[str | None, Query(pattern=SLUG_PATTERN, max_length=MAX_SLUG_LENGTH)]

# Modules used behind the scenes, never listed to learners: coaching lines feed the feedback
# engine (section 5.1.1).
HIDDEN_MODULE_KINDS = ("coaching",)

NOT_FOUND_ERRORS: dict[int | str, dict[str, Any]] = {404: {"description": "Not found"}}


def not_found(what: str, code: str) -> AppError:
    return AppError(404, code, f"There is no {what} with that id.")


class ItemProgressOut(BaseModel):
    status: str
    attempts_count: int
    best_rating: int | None
    last_attempt_at: datetime | None
    next_review_at: datetime | None
