"""Offline scaffold. Never submits provider jobs, reads user credentials, or renders media."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from xml.sax.saxutils import escape


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, value):
    path.write_bytes(canonical(value) + b"\n")


def atomically_write(path, data):
    fd, name = tempfile.mkstemp(prefix=".entry-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


class FixtureCache:
    """Single-machine, single-owner cache on a local filesystem supporting flock."""
    def __init__(self, root):
        self.root = Path(root).resolve() / "fixture-v1"
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)

    def get_or_build(self, stage, inputs, build):
        key = digest(canonical({"tier": "fixture", "version": 1, "stage": stage,
                                "implementation": digest(Path(__file__).read_bytes()),
                                "inputs": inputs}))
        path = self.root / (key + ".json")
        with (self.root / (key + ".lock")).open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            try:
                row = json.loads(path.read_bytes())
                if row["key"] == key and row["sha256"] == digest(canonical(row["result"])):
                    return row["result"], {"key": key, "hit": True, "integrity": "verified"}
            except (OSError, ValueError, KeyError, TypeError):
                pass
            result = build()
            atomically_write(path, canonical({"key": key, "result": result,
                                              "sha256": digest(canonical(result))}))
            return result, {"key": key, "hit": False, "integrity": "built"}


def source_rows(path):
    data = json.loads(Path(path).read_text())
    rows = data["scenes"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 60:
        raise ValueError("expected 1–60 fixture scenes")
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"id", "objective", "label", "narration"}:
            raise ValueError("invalid fixture row")
        if any(not isinstance(v, str) or not v or len(v) > 400 for v in row.values()):
            raise ValueError("invalid fixture field")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", row["id"]) or row["id"] in seen:
            raise ValueError("duplicate or invalid scene ID")
        if any(ord(ch) < 32 for value in row.values() for ch in value):
            raise ValueError("control character in fixture field")
        seen.add(row["id"])
    return data


def render_svg(row):
    label = escape(row["label"])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720">'
            '<rect id="backdrop" width="1280" height="720" fill="#101b2d"/>'
            f'<text id="technical-label" x="80" y="350" fill="#fff" '
            f'font-size="28" font-family="sans-serif">{label}</text></svg>\n')


def worker(source, temp, cache):
    data = source_rows(source)
    private = Path(temp)
    for name in ("content", "storyboard", "svg", "narration", "qa"):
        (private / name).mkdir()
    write_json(private / "content/manifest.json", data)
    assets, cues, storyboard = {}, [], []
    for row in data["scenes"]:
        scene = row["id"]
        inputs = {k: row[k] for k in ("id", "label")}
        svg, record = cache.get_or_build("svg", inputs, lambda: render_svg(row))
        asset = private / "svg" / (scene + ".svg")
        asset.write_text(svg, encoding="utf-8")
        assets[scene] = {**record, "sha256": digest(asset.read_bytes())}
        cues.append({"id": scene + ":cue-1", "text": row["narration"], "timing": None})
        storyboard.append({"id": scene, "objective": row["objective"], "asset": "svg/" + asset.name})
    write_json(private / "storyboard/storyboard.json", storyboard)
    write_json(private / "narration/narration.json", {"timing": "not_generated", "cues": cues})
    write_json(private / "qa/acceptance.json", {"tier": "fixture", "production_qualification": False,
                                               "not_run": ["TTS", "MCP", "video", "final QA"]})
    write_json(private / "manifest.json", {"tier": "fixture", "status": "scaffold_fixture_only",
                                          "input_hash": digest(canonical(data)), "assets": assets,
                                          "live_evidence": False})


def transient(source, output, cache_root):
    output = Path(output).resolve()
    cache_root = Path(cache_root).resolve()
    if output == cache_root or output in cache_root.parents or cache_root in output.parents:
        raise ValueError("cache and run output must be separate")
    output.parent.mkdir(parents=True, exist_ok=True)
    lock_path = output.with_name("." + output.name + ".publish.lock")
    # Never unlink this inode: another publisher may already have opened it.
    # A leftover file is harmless; the kernel releases the lease on process death.
    with lock_path.open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise FileExistsError("another publisher is building this run") from exc
        if output.exists():
            raise FileExistsError("refusing to replace existing run")
        temporary = Path(tempfile.mkdtemp(prefix=".work-", dir=output.parent))
        try:
            subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "_worker",
                            str(Path(source).resolve()), str(temporary), str(cache_root)],
                           check=True, timeout=30, pass_fds=(lock.fileno(),),
                           env={"PATH": os.defpath, "PYTHONUTF8": "1"})
            if output.exists():
                raise FileExistsError("run directory appeared while building")
            temporary.rename(output)
        finally:
            if temporary.exists():
                shutil.rmtree(temporary)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor")
    f = commands.add_parser("fixture")
    f.add_argument("--input", required=True)
    f.add_argument("--output", required=True)
    f.add_argument("--cache", required=True)
    w = commands.add_parser("_worker", help=argparse.SUPPRESS)
    for name in ("source", "temp", "cache"):
        w.add_argument(name)
    args = p.parse_args(argv)
    if args.command == "_worker":
        worker(args.source, args.temp, FixtureCache(args.cache))
        return
    if args.command == "doctor":
        print(json.dumps({"local_python": sys.version.split()[0],
                          "ffmpeg_on_path": bool(shutil.which("ffmpeg")),
                          "ffprobe_on_path": bool(shutil.which("ffprobe")),
                          "comfyui_mcp": "unverified", "tts": "unverified",
                          "gpu_deployment": "unverified"}))
        return
    transient(args.input, args.output, args.cache)


if __name__ == "__main__":
    main()
