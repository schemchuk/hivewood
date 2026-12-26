"""The service unit (T97)."""

from pathlib import Path

UNIT = Path(__file__).parents[1] / "deploy" / "hivewood.service"


def test_service_leaves_the_desktop_usable() -> None:
    lines = UNIT.read_text(encoding="utf-8").splitlines()
    assert {"Nice=10", "CPUWeight=50", "CPUQuota=800%"} <= set(lines)
