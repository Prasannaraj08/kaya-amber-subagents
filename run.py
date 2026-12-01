"""Unified cross-platform task runner (Windows / macOS / Linux).

Usage:
    python run.py setup
    python run.py test
    python run.py demo
    python run.py eval
    python run.py lint
"""

import subprocess
import sys


def run_cmd(cmd: list[str]) -> int:
    print(f"[RUN] {' '.join(cmd)}")
    return subprocess.run(cmd, check=False).returncode


def main():
    if len(sys.argv) < 2:
        print("Usage: python run.py [setup|test|demo|eval|lint]")
        sys.exit(1)

    action = sys.argv[1].lower()

    if action == "setup":
        code = run_cmd(["uv", "sync", "--extra", "dev"])
    elif action == "test":
        code = run_cmd(["uv", "run", "pytest", "tests/", "-v"])
    elif action == "demo":
        code = run_cmd(["uv", "run", "python", "src/conductor.py"])
    elif action == "eval":
        code = run_cmd(["uv", "run", "python", "eval/scorer.py"])
    elif action == "lint":
        code = run_cmd(["uv", "run", "ruff", "check", "."])
    else:
        print(f"Unknown action: {action}")
        sys.exit(1)

    sys.exit(code)


if __name__ == "__main__":
    main()
