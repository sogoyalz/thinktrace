"""Generate approved audio clips with a hard credit cap.

Dry-run by default: without --execute nothing touches the network.

    python -m tools.audio.generate --priority P0 --limit 8 --max-credits 1500            # dry run
    python -m tools.audio.generate --priority P0 --limit 8 --max-credits 1500 --execute  # paid

The API key is read only from the ELEVENLABS_API_KEY environment variable.
"""

from __future__ import annotations

import argparse
import math
import os
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .audiofile import looks_like_mp3, sha256_file
from .ledger import Ledger
from .scripts import (
    PRIORITIES,
    REPO_ROOT,
    Asset,
    Group,
    ScriptError,
    canonical_digest,
    execution_blockers,
    load_config,
    load_groups,
    request_payload,
)

DEFAULT_LEDGER = REPO_ROOT / "private" / "ledger.jsonl"
DEFAULT_OUT = REPO_ROOT / "private" / "audio"
MAX_RATE_LIMIT_RETRIES = 2
MIN_AUDIO_BYTES = 1024

EXIT_OK, EXIT_BLOCKED, EXIT_STOPPED = 0, 2, 3


@dataclass
class Response:
    status: int
    headers: dict[str, str]
    body: bytes


class TransportError(Exception):
    def __init__(self, message: str, maybe_sent: bool):
        super().__init__(message)
        self.maybe_sent = maybe_sent


Transport = Callable[[str, dict[str, str], bytes, float, int], Response]


def urllib_transport(url: str, headers: dict[str, Any], body: bytes, timeout: float, max_bytes: int) -> Response:
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = resp.read(max_bytes + 1)
            return Response(resp.status, {k.lower(): v for k, v in resp.headers.items()}, data)
    except urllib.error.HTTPError as exc:
        data = exc.read(4096) if exc.fp else b""
        return Response(exc.code, {k.lower(): v for k, v in (exc.headers or {}).items()}, data)
    except urllib.error.URLError as exc:
        reason = exc.reason
        not_sent = isinstance(reason, (socket.gaierror, ConnectionRefusedError))
        raise TransportError(f"connection error: {type(reason).__name__}", maybe_sent=not not_sent) from None
    except (TimeoutError, OSError) as exc:
        raise TransportError(f"connection error: {type(exc).__name__}", maybe_sent=True) from None


@dataclass
class Planned:
    asset: Asset
    digest: str | None
    estimate: int
    cached_path: str | None = None


@dataclass
class Plan:
    rate: float
    todo: list[Planned] = field(default_factory=list)
    cached: list[Planned] = field(default_factory=list)
    skipped_groups: list[tuple[str, str]] = field(default_factory=list)

    @property
    def todo_credits(self) -> int:
        return sum(p.estimate for p in self.todo)


def estimate_credits(chars: int, rate: float) -> int:
    return math.ceil(chars * rate)


def build_plan(
    groups: list[Group],
    config: dict[str, Any],
    ledger: Ledger,
    out_dir: Path,
    max_credits: float | None,
    limit: int | None,
) -> Plan:
    rate = config.get("credits_per_char")
    if not isinstance(rate, (int, float)) or rate <= 0:
        rate = max(config.get("planning_rates") or [1.0])
    plan = Plan(rate=float(rate))
    remaining = math.inf if max_credits is None else max_credits - ledger.spent()
    for group in groups:
        items: list[Planned] = []
        for asset in group.assets:
            payload = request_payload(asset, config)
            digest = canonical_digest(payload) if payload else None
            p = Planned(asset, digest, estimate_credits(asset.chars, plan.rate))
            if digest:
                hit = ledger.generated_for(digest)
                if hit and hit.get("path"):
                    path = REPO_ROOT / hit["path"] if not Path(hit["path"]).is_absolute() else Path(hit["path"])
                    if path.exists() and sha256_file(path) == hit.get("sha256"):
                        p.cached_path = str(path)
                        plan.cached.append(p)
                        continue
            items.append(p)
        if not items:
            continue
        slots = math.inf if limit is None else limit - len(plan.todo)
        if slots <= 0:
            plan.skipped_groups.append((group.group_id, "limit reached"))
            continue
        cost = sum(p.estimate for p in items)
        partial_ok = group.allow_partial or limit is not None
        if cost <= remaining and len(items) <= slots:
            plan.todo.extend(items)
            remaining -= cost
            continue
        if not partial_ok:
            plan.skipped_groups.append((group.group_id, f"needs {cost} credits, {max(remaining, 0):.0f} left in cap"))
            continue
        taken = 0
        for p in items:
            if taken >= slots or p.estimate > remaining:
                break
            plan.todo.append(p)
            remaining -= p.estimate
            taken += 1
        if taken < len(items):
            plan.skipped_groups.append((group.group_id, f"partial: {taken}/{len(items)} clips fit"))
    return plan


def _rel(path: Path) -> str:
    try:
        return str(path.relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def _call_once(
    p: Planned,
    config: dict[str, Any],
    ledger: Ledger,
    out_dir: Path,
    api_key: str,
    transport: Transport,
) -> tuple[str, Response | None]:
    """One HTTP attempt. Returns (outcome, response) with outcome in
    generated / rate_limited / failed / ambiguous. Always records the ledger."""
    payload = request_payload(p.asset, config)
    assert payload is not None and p.digest is not None
    attempt_id = uuid.uuid4().hex
    base = dict(attempt_id=attempt_id, asset_id=p.asset.asset_id, digest=p.digest)
    ledger.append(event="reserved", estimated_credits=p.estimate, chars=p.asset.chars,
                  model_id=payload["model_id"], voice_id=payload["voice_id"], **base)
    query = urllib.parse.urlencode({"output_format": payload["output_format"]})
    url = f"{config['api_base'].rstrip('/')}/v1/text-to-speech/{urllib.parse.quote(payload['voice_id'])}?{query}"
    body = {"text": payload["text"], "model_id": payload["model_id"]}
    if payload["voice_settings"]:
        body["voice_settings"] = payload["voice_settings"]
    import json as _json

    headers = {"xi-api-key": api_key, "Content-Type": "application/json", "Accept": "audio/mpeg"}
    max_bytes = int(config.get("max_response_bytes", 20_000_000))
    try:
        resp = transport(url, headers, _json.dumps(body).encode("utf-8"),
                         float(config.get("request_timeout_s", 90)), max_bytes)
    except TransportError as exc:
        if exc.maybe_sent:
            ledger.append(event="ambiguous", error=str(exc), **base)
            return "ambiguous", None
        ledger.append(event="failed", error=str(exc), actual_credits=0, **base)
        return "failed", None

    request_id = resp.headers.get("request-id")
    cost_hdr = resp.headers.get("character-cost")
    actual = int(cost_hdr) if cost_hdr and cost_hdr.isdigit() else None
    if resp.status == 429:
        ledger.append(event="rate_limited", http_status=429, request_id=request_id, **base)
        return "rate_limited", resp
    if resp.status != 200:
        snippet = resp.body[:300].decode("utf-8", "replace")
        ledger.append(event="failed", http_status=resp.status, request_id=request_id,
                      actual_credits=actual, error=snippet, **base)
        return "failed", resp

    ctype = resp.headers.get("content-type", "")
    data = resp.body
    problem = None
    if len(data) > max_bytes:
        problem = "response exceeded max_response_bytes"
    elif not ctype.startswith("audio/"):
        problem = f"unexpected content-type {ctype!r}"
    elif len(data) < MIN_AUDIO_BYTES or not looks_like_mp3(data):
        problem = f"response is not a plausible MP3 ({len(data)} bytes)"
    if problem:
        ledger.append(event="failed", http_status=200, request_id=request_id,
                      actual_credits=actual, error=problem, **base)
        return "failed", resp

    out_dir.mkdir(parents=True, exist_ok=True)
    final = out_dir / f"{p.asset.asset_id}.{p.digest[:12]}.mp3"
    tmp = final.with_suffix(".mp3.tmp")
    with tmp.open("wb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, final)
    ledger.append(event="generated", http_status=200, request_id=request_id, actual_credits=actual,
                  path=_rel(final), sha256=sha256_file(final), bytes=len(data), **base)
    return "generated", resp


def run(
    groups: list[Group],
    config: dict[str, Any],
    *,
    ledger: Ledger,
    out_dir: Path,
    max_credits: float | None,
    execute: bool,
    api_key: str | None,
    transport: Transport = urllib_transport,
    sleep: Callable[[float], None] = time.sleep,
    limit: int | None = None,
    acknowledge_ambiguous: bool = False,
    out: Callable[[str], None] = print,
) -> int:
    if execute:
        blockers = execution_blockers(config, groups)
        if max_credits is None or max_credits <= 0:
            blockers.append("--max-credits is required with --execute")
        if not api_key:
            blockers.append("ELEVENLABS_API_KEY is not set in the environment")
        for g in groups:
            if not g.approved:
                blockers.append(f"group {g.group_id!r} is {g.review_status}, not approved")
        if ledger.unresolved() and not acknowledge_ambiguous:
            ids = ", ".join(e["asset_id"] for e in ledger.unresolved())
            blockers.append(f"unresolved possibly-charged requests: {ids}. Check ElevenLabs history, "
                            "then rerun with --acknowledge-ambiguous")
        if blockers:
            out("BLOCKED, no requests sent:")
            for b in blockers:
                out(f"  - {b}")
            return EXIT_BLOCKED
        if acknowledge_ambiguous:
            n = ledger.acknowledge_unresolved()
            if n:
                out(f"acknowledged {n} ambiguous attempt(s); counted at estimate")

    plan = build_plan(groups, config, ledger, out_dir, max_credits, limit)
    spent = ledger.spent()
    out(f"mode: {'EXECUTE (paid)' if execute else 'dry-run (no network)'}")
    out(f"rate used for estimates: {plan.rate} credits/char"
        + ("" if config.get("credits_per_char") else " (UNVERIFIED planning rate)"))
    out(f"ledger spent so far: {spent:.0f} credits; cap: {max_credits if max_credits is not None else 'none'}")
    out(f"cached (no request needed): {len(plan.cached)} clips")
    out(f"to generate: {len(plan.todo)} clips, ~{plan.todo_credits} credits")
    for gid, why in plan.skipped_groups:
        out(f"  skipped {gid}: {why}")
    if not execute:
        for p in plan.todo:
            out(f"  would generate {p.asset.asset_id:<22} {p.asset.speaker_role:<11} {p.asset.chars:>4} chars ~{p.estimate} cr")
        return EXIT_OK

    assert api_key is not None and max_credits is not None
    done = 0
    for p in plan.todo:
        if ledger.spent() + p.estimate > max_credits:
            out(f"STOP: {p.asset.asset_id} would exceed the cap")
            return EXIT_STOPPED
        retries = 0
        while True:
            outcome, resp = _call_once(p, config, ledger, out_dir, api_key, transport)
            if outcome != "rate_limited":
                break
            if retries >= MAX_RATE_LIMIT_RETRIES:
                out(f"STOP: still rate limited on {p.asset.asset_id} after {retries} retries")
                return EXIT_STOPPED
            retries += 1
            ra = (resp.headers.get("retry-after") if resp else None) or ""
            wait = min(float(ra), 60.0) if ra.replace(".", "", 1).isdigit() else 5.0 * 2 ** (retries - 1)
            out(f"  429 on {p.asset.asset_id}; waiting {wait:.0f}s (retry {retries})")
            sleep(wait)
        if outcome == "generated":
            done += 1
            out(f"  ok {p.asset.asset_id}")
            continue
        if outcome == "ambiguous":
            out(f"STOP: {p.asset.asset_id} may have been charged (timeout/connection loss). "
                "Check ElevenLabs history before resuming with --acknowledge-ambiguous.")
        else:
            status = resp.status if resp else "n/a"
            out(f"STOP: {p.asset.asset_id} failed (HTTP {status}); see ledger")
        out(f"generated {done} clip(s) this run; ledger spent {ledger.spent():.0f}")
        return EXIT_STOPPED
    out(f"generated {done} clip(s) this run; ledger spent {ledger.spent():.0f}")
    return EXIT_OK


def select_groups(groups: list[Group], priority: str | None, names: list[str] | None) -> list[Group]:
    out = groups
    if priority:
        out = [g for g in out if g.priority == priority]
    if names:
        known = {g.group_id for g in groups}
        missing = [n for n in names if n not in known]
        if missing:
            raise SystemExit(f"unknown group(s): {', '.join(missing)}")
        out = [g for g in out if g.group_id in names]
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--priority", choices=PRIORITIES)
    ap.add_argument("--group", action="append", help="limit to these group ids (repeatable)")
    ap.add_argument("--limit", type=int, help="max clips this run (pilot); allows partial groups")
    ap.add_argument("--max-credits", type=float, help="cumulative cap for this ledger, required with --execute")
    ap.add_argument("--execute", action="store_true", help="actually call the paid API")
    ap.add_argument("--acknowledge-ambiguous", action="store_true")
    ap.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args(argv)
    config = load_config()
    try:
        groups = load_groups(max_chars=int(config.get("max_chars_per_request", 2500)))
    except ScriptError as exc:
        print(f"script validation failed:\n{exc}", file=sys.stderr)
        return EXIT_BLOCKED
    groups = select_groups(groups, args.priority, args.group)
    return run(
        groups,
        config,
        ledger=Ledger(args.ledger),
        out_dir=args.out_dir,
        max_credits=args.max_credits,
        execute=args.execute,
        api_key=os.environ.get("ELEVENLABS_API_KEY") if args.execute else None,
        limit=args.limit,
        acknowledge_ambiguous=args.acknowledge_ambiguous,
    )


if __name__ == "__main__":
    raise SystemExit(main())
