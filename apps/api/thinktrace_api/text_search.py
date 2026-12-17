"""Search helpers: Postgres full-text queries, safe ILIKE patterns and highlighted snippets.

User text goes through `websearch_to_tsquery`, which accepts anything (quotes, OR, -word) and
never raises a syntax error. Snippets come from `ts_headline` with control characters as the
highlight markers, and are returned as a list of parts, so the client never renders HTML from
the server.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel
from sqlalchemy import ColumnElement, Text, func, literal_column

MAX_QUERY_LENGTH = 200
# The text-search configuration, as a regconfig literal (a bound string parameter would be
# sent as varchar, which these functions do not accept).
TS_CONFIG: ColumnElement[Any] = literal_column("'english'::regconfig")

_START = "\x02"
_STOP = "\x03"
HEADLINE_OPTIONS = f"StartSel={_START}, StopSel={_STOP}, MaxWords=30, MinWords=12, MaxFragments=2"


class SnippetPart(BaseModel):
    text: str
    match: bool


def ts_query(q: str) -> ColumnElement[Any]:
    return func.websearch_to_tsquery(TS_CONFIG, q)


def ts_vector(document: ColumnElement[Any]) -> ColumnElement[Any]:
    return func.to_tsvector(TS_CONFIG, document)


def like_pattern(q: str) -> str:
    """`%q%` for ILIKE, with the wildcard characters in `q` matched literally (escape '\\')."""
    escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def headline(document: ColumnElement[Any], q: str) -> ColumnElement[str]:
    return func.ts_headline(TS_CONFIG, document, ts_query(q), HEADLINE_OPTIONS, type_=Text)


# Every phrase (a string with a space in it) inside the item's JSON body, joined. This covers
# the text the importer indexed, so the words that matched are in it, and leaves out ids, kinds
# and other one-word values that would only clutter a snippet. The title is shown on its own.
_ITEM_TEXT = (
    "coalesce((SELECT string_agg(v #>> '{}', ' ') "
    "FROM jsonb_path_query(content_items.body, 'strict $.**') AS v "
    "WHERE jsonb_typeof(v) = 'string' AND (v #>> '{}') LIKE '% %'), content_items.title)"
)


def item_text() -> ColumnElement[str]:
    return literal_column(_ITEM_TEXT, type_=Text)


def snippet_parts(raw: str | None) -> list[SnippetPart]:
    parts: list[SnippetPart] = []
    for i, chunk in enumerate((raw or "").split(_START)):
        if i == 0:
            matched, rest = "", chunk
        else:
            matched, _, rest = chunk.partition(_STOP)
        if matched:
            parts.append(SnippetPart(text=matched, match=True))
        if rest:
            parts.append(SnippetPart(text=rest, match=False))
    return parts
