"""Exercise quickstart-stop against a fake Workshop CLI."""

import fcntl
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/quickstart-stop.sh"

WORKSHOP = r"""#!/usr/bin/python3
import os
import sys
from pathlib import Path

state = Path(os.environ["FAKE_STATE"])
args = sys.argv[3:]
with (state / "workshop").open("a") as out:
    out.write(" ".join(args) + "\n")
if any(key.startswith(("OS_", "SWIFT_MCP_")) for key in os.environ):
    sys.exit(2)
if args[0] == "connections":
    print((state / "connections").read_text(), end="")
elif args[0] == "list":
    print(f"swift-mcp-quickstart  {(state / 'status').read_text()}  -")
"""

CONNECTED = (
    "mount   swift-mcp-quickstart/copilot:copilot-config  swift-mcp-quickstart/system:mount  -\n"
    "secret  swift-mcp-quickstart/copilot:github-token  "
    "swift-mcp-quickstart/system:copilot-token  manual\n"
    "tunnel  swift-mcp-quickstart/copilot:swift-mcp  "
    "swift-mcp-quickstart/system:swift-mcp  manual\n"
)


@pytest.fixture
def stop_script(tmp_path):
    (tmp_path / "quickstart").mkdir()
    script = tmp_path / "scripts" / SCRIPT.name
    script.parent.mkdir()
    shutil.copyfile(SCRIPT, script)
    return script


def run_stop(script, connections, status):
    tmp_path = script.parents[1]
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    command = bin_dir / "workshop"
    command.write_text(WORKSHOP)
    command.chmod(0o755)
    (tmp_path / "connections").write_text(connections)
    (tmp_path / "status").write_text(status)
    env = {
        "PATH": f"{bin_dir}:/usr/bin:/bin",
        "FAKE_STATE": str(tmp_path),
        "OS_PASSWORD": "private-test-password",
        "SWIFT_MCP_CONTAINERS": '["cloud-images"]',
    }
    result = subprocess.run(
        ["bash", str(script)], env=env, capture_output=True, text=True, check=False
    )
    log = tmp_path / "workshop"
    return result, log.read_text().splitlines() if log.exists() else []


def test_disconnects_quickstart_connections_and_stops_workshop(stop_script):
    result, calls = run_stop(stop_script, CONNECTED, "Ready")

    assert result.returncode == 0, result.stderr
    assert calls == [
        "connections --no-headers",
        "disconnect swift-mcp-quickstart/copilot:github-token",
        "disconnect swift-mcp-quickstart/copilot:swift-mcp",
        "list --no-headers",
        "stop swift-mcp-quickstart",
    ]


def test_already_stopped_workshop_needs_no_changes(stop_script):
    result, calls = run_stop(stop_script, CONNECTED.splitlines(keepends=True)[0], "Stopped")

    assert result.returncode == 0, result.stderr
    assert calls == ["connections --no-headers", "list --no-headers"]


def test_refuses_while_guided_quickstart_holds_the_lock(stop_script):
    fd = os.open(stop_script.parents[1] / "quickstart", os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        result, calls = run_stop(stop_script, CONNECTED, "Ready")
    finally:
        os.close(fd)

    assert result.returncode == 1
    assert "guided quickstart is running" in result.stderr
    assert calls == []
