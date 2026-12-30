"""Estimate context use from the current Codex chat's latest local usage event."""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID


TAIL_BYTES = 2 * 1024 * 1024
HEADER_BYTES = 256 * 1024
MAX_AGE_SECONDS = 15 * 60


def unknown(reason):
    return {"status": "unknown", "reason": reason, "source": "local_rollout"}


def estimate(record, payload):
    info = payload.get("info")
    if not isinstance(info, dict):
        return unknown("usage_missing")
    last = info.get("last_token_usage")
    used = last.get("total_tokens") if isinstance(last, dict) else None
    window = info.get("model_context_window")
    if type(used) is not int or type(window) is not int or not 0 < used <= window:
        return unknown("invalid_usage")

    timestamp = record.get("timestamp")
    if not isinstance(timestamp, str):
        return unknown("invalid_timestamp")
    try:
        sample_time = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        if sample_time.tzinfo is None:
            return unknown("invalid_timestamp")
        age = (datetime.now(timezone.utc) - sample_time).total_seconds()
    except (ValueError, OverflowError):
        return unknown("invalid_timestamp")
    if age < -60 or age > MAX_AGE_SECONDS:
        return unknown("stale_sample")
    return {
        "status": "estimate",
        "percent_used": round(100 * used / window, 2),
        "sampled_at": sample_time.isoformat(),
        "source": "local_rollout",
    }


def latest_sample(path, thread_id):
    with path.open("rb") as stream:
        first_line = stream.readline(HEADER_BYTES)
        if not first_line.endswith(b"\n"):
            return unknown("invalid_header")
        try:
            first = json.loads(first_line)
        except (ValueError, RecursionError):
            return unknown("invalid_header")
        meta = first.get("payload") if isinstance(first, dict) else None
        if not isinstance(meta, dict) or first.get("type") != "session_meta" or meta.get("id") != thread_id:
            return unknown("invalid_header")
        end = stream.seek(0, os.SEEK_END)
        start = max(0, end - TAIL_BYTES)
        stream.seek(start)
        data = stream.read(end - start)
    if len(data) != end - start or (data and not data.endswith(b"\n")):
        return unknown("incomplete_tail")
    # Starting midway through the file can cut the first JSON line in half.
    if start:
        data = data.partition(b"\n")[2]
    lines = data.splitlines()
    if meta.get("forked_from_id") or meta.get("parent_thread_id"):
        # Forks may replay parent usage. An ordinal can be applied only if we
        # have the start of the file. Be conservative for unknown fork formats.
        ordinal = meta.get("subagent_history_start_ordinal")
        if start or type(ordinal) is not int or ordinal < 0:
            return unknown("fork_boundary_unknown")
        lines = lines[ordinal + 1:]
    for line in reversed(lines):
        try:
            entry = json.loads(line)
        except (ValueError, RecursionError):
            return unknown("invalid_record")
        if not isinstance(entry, dict):
            return unknown("invalid_record")
        kind = entry.get("type")
        if kind in ("compacted", "turn_context", "session_meta"):
            return unknown("context_changed")
        if kind == "event_msg":
            payload = entry.get("payload")
            if not isinstance(payload, dict):
                return unknown("invalid_record")
            event = payload.get("type")
            if event == "token_count":
                return estimate(entry, payload)
            if event in (
                "context_compacted", "thread_rolled_back", "model_reroute",
                "task_started", "turn_started",
            ):
                return unknown("context_changed")
    return unknown("no_recent_sample")


def current_usage():
    raw_id = os.environ.get("CODEX_THREAD_ID", "")
    try:
        thread_id = str(UUID(raw_id))
    except ValueError:
        return unknown("no_current_chat")
    root = os.environ.get("CODEX_HOME")
    sessions = (Path(root) if root else Path.home() / ".codex") / "sessions"
    # Match only the exact current ID across dated folders; never open other chats.
    matches = list(sessions.glob(f"*/*/*/rollout-*-{thread_id}.jsonl"))
    if len(matches) != 1:
        return unknown("rollout_unavailable")
    return latest_sample(matches[0], thread_id)


if __name__ == "__main__":
    try:
        result = current_usage()
    except OSError:
        result = unknown("rollout_unavailable")
    print(json.dumps(result, separators=(",", ":")))
