"""Read-only Codex hooks/list. Exit 0 ready, 1 inactive, 2 diagnostic failed."""
import json
from pathlib import Path
import subprocess
import threading


LABEL = "【fynix】开发提醒"
EVENTS = {"preToolUse": "PreToolUse", "postToolUse": "PostToolUse"}
TRUST = {"trusted": "已信任", "untrusted": "待信任", "modified": "已修改，需重新信任"}


def discover():
    """Use a fresh local stdio server. Never open a thread or submit a turn."""
    with subprocess.Popen(
        ["codex", "app-server", "--stdio"], stdin=subprocess.PIPE,
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ) as proc:
        def send(message):
            proc.stdin.write(json.dumps(message).encode("utf-8") + b"\n")
            proc.stdin.flush()

        def request(number, method, params):
            send({"id": number, "method": method, "params": params})
            for line in proc.stdout:
                reply = json.loads(line)
                if reply.get("id") == number and "method" not in reply:
                    return reply["result"]
            raise EOFError

        timer = threading.Timer(15, proc.kill)
        timer.start()
        try:
            request(0, "initialize", {
                "clientInfo": {"name": "fynix_hook_check", "version": "1.0"},
                "capabilities": {"experimentalApi": True},
            })
            send({"method": "initialized", "params": {}})
            result = request(1, "hooks/list", {"cwds": [str(Path.cwd())]})
            return result["data"][0]
        finally:
            timer.cancel()
            try:
                proc.stdin.close()
                proc.wait(timeout=2)
            except (OSError, subprocess.TimeoutExpired):
                proc.kill()
                proc.wait()


def report(group):
    hooks = [h for h in group["hooks"] if h.get("source") == "user"
             and h.get("statusMessage") == LABEL and Path(h["sourcePath"]).name == "hooks.json"]
    ready = True
    for event, name in EVENTS.items():
        found = [h for h in hooks if h.get("eventName") == event]
        if len(found) != 1:
            print(LABEL, name, "未找到" if not found else "发现重复配置")
            ready = False
            continue
        hook = found[0]
        enabled, trust = hook["enabled"] is True, hook["trustStatus"]
        print(LABEL, name, "已启用" if enabled else "已停用", TRUST.get(trust, "信任状态未知"))
        ready &= enabled and trust == "trusted"
    print("仅核对当前目录新加载的配置。已打开的会话是否收到提醒需另验。")
    return 0 if ready else 1


if __name__ == "__main__":
    try:
        raise SystemExit(report(discover()))
    except (OSError, EOFError, ValueError, TypeError, LookupError, AttributeError):
        print("无法读取 Codex 的 Hooks 状态。请检查本机 Codex 版本，或在 CLI 输入 /hooks 核对。")
        raise SystemExit(2)
