"""Synthetic sounds through the real conversion code. Run in apps/api: uv run python ../../docs/audit/2026-12-30/evidence/media_probe.py"""
import os, subprocess, tempfile, time
from pathlib import Path
from thinktrace_api.recordings.media import NotPlayable, ToolMissing, make_playable
W, M = "audio/webm", "audio/mp4"
def ff(*a, pipe=False):
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *a], capture_output=True, check=True); return r.stdout
def tone(s, freq=300): return ("-f", "lavfi", "-i", f"sine=frequency={freq}:duration={s}")
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    def live(name, src, codec, fmt, *extra):  # to a pipe, as a browser streams: no length inside
        p = d / name; p.write_bytes(ff(*src, "-c:a", codec, *extra, "-f", fmt, "pipe:1")); return p
    frag = ("-movflags", "frag_keyframe+empty_moov")
    cases = []
    for s in (0.2, 1, 7.5, 60, 600, 1799):
        cases.append((f"webm opus {s} s", live(f"a{s}.webm", tone(s), "libopus", "webm"), W, s))
    for s in (1, 60): cases.append((f"mp4 aac {s} s (Safari)", live(f"a{s}.mp4", tone(s), "aac", "mp4", *frag), M, s))
    cases.append(("mp4 opus 5 s", live("o.mp4", tone(5), "libopus", "mp4", *frag), M, 5))
    cases.append(("silence 10 s", live("s.webm", ("-f", "lavfi", "-i", "anullsrc=d=10"), "libopus", "webm"), W, 10))
    cases.append(("over the limit, 1900 s", live("l.webm", tone(1900), "libopus", "webm"), W, 1830))
    whole = (d / "a60.webm").read_bytes(); cut = d / "cut.webm"; cut.write_bytes(whole[: len(whole) // 2]); cases.append(("cut off halfway, 60 s", cut, W, 30))
    m4 = (d / "a60.mp4").read_bytes(); c4 = d / "cut.mp4"; c4.write_bytes(m4[: len(m4) // 2]); cases.append(("mp4 cut off halfway, 60 s", c4, M, 30))
    v = d / "v.webm"; v.write_bytes(ff("-f", "lavfi", "-i", "testsrc=d=2:s=64x64", "-c:v", "libvpx", "-f", "webm", "pipe:1")); cases.append(("a film without sound", v, W, None))
    for n, b in (("empty file", b""), ("text", b"hello " * 500), ("random bytes", os.urandom(50000)), ("wav named webm", ff(*tone(2), "-f", "wav", "pipe:1"))):
        p = d / n.replace(" ", "_"); p.write_bytes(b); cases.append((n, p, W, None))
    cases.append(("mp4 said to be webm", d / "a1.mp4", W, None))
    bad = 0
    for name, path, mime, want in cases:
        t = time.perf_counter()
        try: got = make_playable(path, d / "out", mime) / 1000
        except NotPlayable: got = None
        ok = (got is None) == (want is None) and (want is None or abs(got - want) <= max(0.15, want * (0.06 if 'cut off' in name else 0.03))  # half the bytes is not exactly half the time, and an unfinished last fragment goes
               ); bad += not ok
        print(f"{'ok ' if ok else 'BAD'} {name:28} wanted {want} got {got}  {time.perf_counter() - t:.2f} s")
    os.environ["PATH"] = "/nonexistent"
    try: make_playable(cases[0][1], d / "out", W); print("BAD no tool"); bad += 1
    except ToolMissing as e: print("ok  without the tools: ToolMissing", e)
    print("wrong:", bad)
