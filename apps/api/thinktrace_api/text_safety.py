"""Text that PostgreSQL can store.

A JSON body may carry two things that are valid JSON but that PostgreSQL refuses: the null
character (U+0000), and half of a surrogate pair (U+D800 to U+DFFF on its own, which is not a
character at all and cannot be written as UTF-8). A program can print either, and a cut in the
middle of an emoji makes the second. Refusing the whole request would lose the rest of what
the learner wrote, so each one is replaced by U+FFFD, the character that means "something
unreadable was here". Names, addresses and passwords are different: they must be exactly what
was typed, so there the request is refused.

- `StorableTextMiddleware` does this to every JSON body, so no route can forget it, and refuses
  addresses with a null character in them.
- Practice events are cleaned by sessions/events.py instead, because the hash of a code
  snapshot has to be checked against the code as the browser sent it.
- Text that does not come from a request (speech recognition) goes through `storable`.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from typing import Any

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from thinktrace_api.errors import DEFAULT_CODES, AppError, error_response

REPLACEMENT = "\ufffd"
_UNSTORABLE = re.compile("[\x00\ud800-\udfff]")
# What a JSON body must contain before it is worth parsing here: an escaped null or surrogate,
# a raw null (a body in UTF-16), or a surrogate written as three bytes.
_SUSPECT = re.compile(rb"\\u(?:0000|[dD][89a-fA-F])|\x00|\xed[\xa0-\xbf]")


def storable(text: str) -> str:
    """The text, with each null character and lone surrogate replaced. The length is the same."""
    return _UNSTORABLE.sub(REPLACEMENT, text)


def storable_code(source: str) -> str:
    """Code to store. Null characters are taken out rather than replaced, so that the code never
    becomes larger than what was checked against the size limit. Python refuses them anyway."""
    return storable(source.replace("\x00", ""))


def storable_json(value: Any) -> Any:
    """The same for every string and key inside a parsed JSON value."""
    if isinstance(value, str):
        return storable(value)
    if isinstance(value, list):
        return [storable_json(item) for item in value]
    if isinstance(value, dict):
        return {storable(key): storable_json(item) for key, item in value.items()}
    return value


def _is_json(content_type: str) -> bool:
    kind = content_type.partition(";")[0].strip().lower()
    # No type at all: FastAPI reads that as JSON too.
    return kind == "" or kind == "application/json" or kind.endswith("+json")


class StorableTextMiddleware:
    """Clean JSON bodies before a route reads them. `leave` names paths that do it themselves,
    and `refuse` those where such text is an error."""

    def __init__(
        self, app: ASGIApp, *, leave: Iterable[re.Pattern[str]] = (), refuse: Iterable[re.Pattern[str]] = ()
    ) -> None:
        self.app = app
        self.refuse = tuple(refuse)
        self.leave = tuple(leave)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        if "\x00" in scope["path"] or b"%00" in scope["query_string"] or b"\x00" in scope["query_string"]:
            message = "The address has a null character in it."
            await error_response(422, DEFAULT_CODES[422], message)(scope, receive, send)
            return
        if (
            scope["method"] in ("GET", "HEAD", "OPTIONS")
            or not _is_json(Headers(scope=scope).get("content-type", ""))
            or any(pattern.fullmatch(scope["path"]) for pattern in self.leave)
        ):
            await self.app(scope, receive, send)
            return

        # BodySizeLimitMiddleware is outside this one, so the body is never larger than its limit.
        body = bytearray()
        while True:
            try:
                message_in = await receive()
            except AppError as error:  # over the size limit
                await error_response(error.status, error.code, error.message)(scope, receive, send)
                return
            if message_in["type"] != "http.request":  # the browser went away
                return
            body += message_in.get("body", b"")
            if not message_in.get("more_body", False):
                break
        clean = bytes(body)
        if _SUSPECT.search(clean):
            try:
                sent_value = json.loads(clean)
                clean_value = storable_json(sent_value)
                if clean_value != sent_value and any(p.fullmatch(scope["path"]) for p in self.refuse):
                    message = "Some text has a character in it that cannot be used."
                    await error_response(422, DEFAULT_CODES[422], message)(scope, receive, send)
                    return
                clean = json.dumps(clean_value).encode()
            except RecursionError:
                message = "The request is nested too deeply."
                await error_response(400, DEFAULT_CODES[400], message)(scope, receive, send)
                return
            except ValueError:
                pass  # not JSON: the route says so in its usual words
        if len(clean) != len(body):
            headers = MutableHeaders(scope=scope)
            headers["content-length"] = str(len(clean))
        sent = False

        async def replay() -> Message:
            nonlocal sent
            if sent:
                return await receive()
            sent = True
            return {"type": "http.request", "body": clean, "more_body": False}

        await self.app(scope, replay, send)
