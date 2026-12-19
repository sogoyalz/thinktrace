"""A small e-mail server for tests and for scripts/rehearse.sh. It encrypts, asks for a password,
and keeps what it is given instead of delivering it. It is not for real use."""

from __future__ import annotations

import argparse
import base64
import socketserver
import ssl
from pathlib import Path
from typing import cast


class SmtpServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(
        self,
        address: tuple[str, int],
        *,
        username: str,
        password: str,
        context: ssl.SSLContext,
        encrypted_from_start: bool = False,
        offer_starttls: bool = True,
        folder: Path | None = None,
    ) -> None:
        super().__init__(address, _Conversation)
        self.login = f"\0{username}\0{password}".encode()
        self.context = context
        self.encrypted_from_start = encrypted_from_start
        self.offer_starttls = offer_starttls
        self.folder = folder
        self.messages: list[bytes] = []
        self.passwords_seen_unencrypted = 0

    def keep(self, message: bytes) -> None:
        self.messages.append(message)
        if self.folder is not None:
            (self.folder / f"{len(self.messages):04}.eml").write_bytes(message)


class _Conversation(socketserver.StreamRequestHandler):
    def _say(self, *lines: str) -> None:
        self.wfile.write("".join(f"{line}\r\n" for line in lines).encode())

    def _encrypt(self, server: SmtpServer) -> None:
        self.request = server.context.wrap_socket(self.request, server_side=True)
        self.rfile = self.request.makefile("rb")
        self.wfile = self.request.makefile("wb", buffering=0)

    def handle(self) -> None:
        try:
            self._talk(cast(SmtpServer, self.server))
        except OSError:
            pass  # The other side hung up, for example because it does not trust the certificate.

    def _talk(self, server: SmtpServer) -> None:
        encrypted = signed_in = False
        if server.encrypted_from_start:
            self._encrypt(server)
            encrypted = True
        self._say("220 test")
        while line := self.rfile.readline():
            command = line.decode().strip()
            word = command.split(" ", 1)[0].upper()
            if word == "EHLO":
                offers = ["AUTH PLAIN"] if encrypted or not server.offer_starttls else ["STARTTLS"]
                self._say("250-test", *(f"250 {offer}" for offer in offers))
            elif word == "STARTTLS" and server.offer_starttls:
                self._say("220 go on")
                self._encrypt(server)
                encrypted = True
            elif word == "AUTH":
                server.passwords_seen_unencrypted += not encrypted
                signed_in = base64.b64decode(command.rsplit(" ", 1)[1]) == server.login
                self._say("235 welcome" if signed_in else "535 wrong password")
            elif word in {"MAIL", "RCPT", "RSET"}:
                self._say("250 ok" if signed_in else "530 sign in first")
            elif word == "DATA" and signed_in:
                self._say("354 go on")
                body = b""
                while (part := self.rfile.readline()) not in {b".\r\n", b""}:
                    body += part
                server.keep(body)
                self._say("250 kept")
            elif word == "QUIT":
                self._say("221 bye")
                return
            else:
                self._say("502 not here")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=587)
    parser.add_argument("--cert", type=Path, required=True)
    parser.add_argument("--key", type=Path, required=True)
    parser.add_argument("--folder", type=Path, required=True)
    parser.add_argument("--username", required=True)
    parser.add_argument("--password", required=True)
    given = parser.parse_args()
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(given.cert, given.key)
    everywhere = "0.0.0.0"  # noqa: S104  (inside a container, on a private network)
    with SmtpServer(
        (everywhere, given.port),
        username=given.username,
        password=given.password,
        context=context,
        folder=given.folder,
    ) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
