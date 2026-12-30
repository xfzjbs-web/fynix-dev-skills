"""Read-only SHA-256 check of the files listed in the private backup manifest."""
import hashlib
import re
from pathlib import Path


def main():
    root = Path(__file__).resolve().parent
    manifest = (root / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    files = set()
    for line in manifest:
        match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
        if not match:
            raise ValueError("校验清单格式不符")
        digest, name = match.groups()
        path = (root / name).resolve()
        if not path.is_relative_to(root) or path in files or ".git" in path.relative_to(root).parts:
            raise ValueError("重复或越界的校验路径")
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("缺失或已更改的快照文件 " + name)
        files.add(path)
    required = ("README.md", "scripts/task_rules.py", "scripts/fynix_hooks.py",
                "skills/fynix-dev-start/SKILL.md", "skills/vibe-error-sync/SKILL.md",
                "经验索引.md", "Vibe Coding 实操规则.md")
    if any(root / name not in files for name in required):
        raise ValueError("校验清单缺少关键文件")
    print(f"已核对清单内 {len(files)} 个文件，全部一致。")


if __name__ == "__main__":
    main()
