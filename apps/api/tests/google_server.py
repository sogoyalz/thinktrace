"""A stand-in for Google's sign-in, for tests. It asks no password: you say who you are.

GET /auth is the page Google would show, and POST /token swaps the code for an ID token. It is as
strict as Google about what the app sends: the client's id and secret, the registered address to
come back to, PKCE, and codes that work once. A test can also make it lie (`claims`, `answer`).

It is only for this computer. The API uses it when GOOGLE_STAND_IN is set, which staging and
production refuse.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import html
import json
import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, cast
from urllib.parse import parse_qs, urlencode, urlsplit

CLIENT_ID = "stand-in.apps.example"
CLIENT_SECRET = "a stand-in for the secret"


def subject_for(email: str) -> str:
    """The number of an account: always the same for one address."""
    return str(int(hashlib.sha256(email.lower().encode()).hexdigest(), 16))[:21]


def unsigned_token(claims: dict[str, Any]) -> str:
    """Shaped like an ID token. The signature is not a real one: the API does not rely on it,
    because the token comes straight from the address it asked."""

    def part(value: dict[str, Any]) -> str:
        return base64.urlsafe_b64encode(json.dumps(value).encode()).decode().rstrip("=")

    return f"{part({'alg': 'RS256', 'typ': 'JWT'})}.{part(claims)}.c3RhbmQtaW4"


@dataclass
class Person:
    email: str = "asha@gmail.com"
    name: str = "Asha Learner"
    verified: bool = True
    subject: str | None = None
    # The company or school that runs the account at Google, if any.
    hosted_domain: str | None = None


@dataclass
class Code:
    person: Person
    query: dict[str, str]


@dataclass
class StandIn:
    redirect_uris: frozenset[str]
    codes: dict[str, Code] = field(default_factory=dict)
    # What the app sent to swap a code, for tests to look at.
    asked: list[dict[str, str]] = field(default_factory=list)
    # Changes what the ID token says, or the whole answer.
    claims: Callable[[dict[str, Any]], dict[str, Any]] = staticmethod(lambda claims: claims)
    answer: tuple[int, bytes] | None = None

    def agree(self, query: dict[str, str], person: Person) -> str:
        """The person chose their account: the address Google sends the browser back to."""
        assert query["client_id"] == CLIENT_ID
        assert query["redirect_uri"] in self.redirect_uris
        assert query["response_type"] == "code"
        assert query["code_challenge_method"] == "S256"
        assert set(query["scope"].split()) == {"openid", "email", "profile"}
        code = f"4/{secrets.token_urlsafe(24)}"
        self.codes[code] = Code(person, query)
        return f"{query['redirect_uri']}?{urlencode({'state': query['state'], 'code': code, 'scope': query['scope']})}"

    def swap(self, form: dict[str, str]) -> tuple[int, bytes]:
        self.asked.append(form)
        if self.answer is not None:
            return self.answer
        if (form.get("client_id"), form.get("client_secret")) != (CLIENT_ID, CLIENT_SECRET):
            return 401, b'{"error": "invalid_client"}'
        known = self.codes.pop(form.get("code", ""), None)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(form.get("code_verifier", "").encode()).digest())
        if (
            known is None
            or form.get("grant_type") != "authorization_code"
            or known.query["redirect_uri"] != form.get("redirect_uri")
            or known.query["code_challenge"] != challenge.decode().rstrip("=")
        ):
            return 400, b'{"error": "invalid_grant"}'
        person = known.person
        now = int(time.time())
        claims: dict[str, Any] = {
            "iss": "https://accounts.google.com",
            "azp": CLIENT_ID,
            "aud": CLIENT_ID,
            "sub": person.subject or subject_for(person.email),
            "email": person.email,
            "email_verified": person.verified,
            "name": person.name,
            "nonce": known.query["nonce"],
            "iat": now,
            "exp": now + 3600,
        }
        if person.hosted_domain is not None:
            claims["hd"] = person.hosted_domain
        body = {"access_token": "not used", "token_type": "Bearer", "id_token": unsigned_token(self.claims(claims))}
        return 200, json.dumps(body).encode()


class GoogleServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port: int, redirect_uris: frozenset[str]) -> None:
        super().__init__(("127.0.0.1", port), _Pages)
        self.stand_in = StandIn(redirect_uris)

    @property
    def address(self) -> str:
        return f"http://127.0.0.1:{self.server_address[1]}"


PAGE = """<!doctype html><html lang="en"><title>Stand-in for Google</title>
<h1>Stand-in for Google</h1>
<form action="/choose">{hidden}
<p><label>E-mail <input name="as_email" type="email" required></label></p>
<p><label>Name <input name="as_name"></label></p>
<p><label><input name="as_unverified" type="checkbox"> Google has not checked this address</label></p>
<p><button>Continue</button></p></form>
<p><a href="{cancel}">Cancel</a></p></html>"""


class _Pages(BaseHTTPRequestHandler):
    def _answer(self, status: int, body: bytes, kind: str, **headers: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802  (the name http.server calls)
        address = urlsplit(self.path)
        query = {name: values[0] for name, values in parse_qs(address.query).items()}
        if address.path == "/auth":
            fields = "".join(
                f'<input type="hidden" name="{html.escape(name)}" value="{html.escape(value)}">'
                for name, value in query.items()
            )
            back = urlencode({"error": "access_denied", "state": query["state"]})
            page = PAGE.format(hidden=fields, cancel=html.escape(f"{query['redirect_uri']}?{back}"))
            self._answer(200, page.encode(), "text/html; charset=utf-8")
        elif address.path == "/choose":
            person = Person(query["as_email"], query.get("as_name", ""), "as_unverified" not in query)
            back = cast(GoogleServer, self.server).stand_in.agree(query, person)
            self._answer(302, b"", "text/plain", Location=back)
        else:
            self._answer(200, b"ready", "text/plain")

    def do_POST(self) -> None:  # noqa: N802
        sent = self.rfile.read(int(self.headers.get("Content-Length", "0"))).decode()
        form = {name: values[0] for name, values in parse_qs(sent).items()}
        status, body = cast(GoogleServer, self.server).stand_in.swap(form)
        self._answer(status, body, "application/json")

    def log_message(self, format: str, *args: object) -> None:
        """Say nothing: the addresses hold codes."""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--redirect-uri", action="append", required=True)
    given = parser.parse_args()
    with GoogleServer(given.port, frozenset(given.redirect_uri)) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
