"""T32: assembly's clone, contract majors and CLI, with a fake `uv` (CI has no clone)."""

import json
import stat

import pytest

from hivewood.assembly import Assembly, AssemblyError, Capabilities, assembly_home
from hivewood.cli import main

CAPS = {
    "adapter": "remotion-2d",
    "sizes": ["wide", "medium", "close"],
    "angles": ["eye", "high", "low"],
    "moves": ["static", "pan"],
    "transitions": ["cut", "fade", "end"],
    "poses": ["idle", "talking", "point", "shrug", "laugh"],
}


def clone(tmp_path, schemas=("assets.v1.json", "render.v1.json")):
    home = tmp_path / "assembly"
    (home / "schema").mkdir(parents=True)
    (home / "pyproject.toml").write_text("[project]\nname = 'assembly'\n")
    for name in schemas:
        (home / "schema" / name).write_text("{}")
    return home


def fake_uv(tmp_path, out="", code=0, err=""):
    """A `uv` that records its arguments and answers like the assembly CLI would."""
    path = tmp_path / "uv"
    (tmp_path / "out.txt").write_text(out)
    (tmp_path / "err.txt").write_text(err)
    path.write_text(
        "#!/bin/sh\n"
        f'echo "$@" > "{tmp_path}/args.txt"\n'
        f'cat "{tmp_path}/out.txt"\n'
        f'cat "{tmp_path}/err.txt" >&2\n'
        f"exit {code}\n"
    )
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return str(path)


def test_home_defaults_and_env(monkeypatch, tmp_path):
    monkeypatch.delenv("ASSEMBLY_HOME", raising=False)
    assert assembly_home().name == "assembly"
    assert str(assembly_home()).endswith(".local/share/assembly")
    monkeypatch.setenv("ASSEMBLY_HOME", str(tmp_path))
    assert assembly_home() == tmp_path


def test_missing_clone_fails_by_name(tmp_path):
    with pytest.raises(AssemblyError, match="no assembly clone at .*git clone"):
        Assembly(home=tmp_path / "nowhere", uv="uv")


def test_wrong_contract_major_fails_by_name(tmp_path):
    home = clone(tmp_path, schemas=("assets.v2.json", "render.v1.json"))
    with pytest.raises(AssemblyError, match=r"speaks assets: assets/v2; hivewood speaks assets/v1"):
        Assembly(home=home, uv="uv")


def test_missing_contract_fails_by_name(tmp_path):
    home = clone(tmp_path, schemas=("assets.v1.json",))
    with pytest.raises(AssemblyError, match=r"speaks render: none; hivewood speaks render/v1"):
        Assembly(home=home, uv="uv")


def test_newer_major_beside_ours_is_fine(tmp_path):
    home = clone(tmp_path, schemas=("assets.v1.json", "assets.v2.json", "render.v1.json"))
    Assembly(home=home, uv="uv")


def test_capabilities_read(tmp_path):
    home = clone(tmp_path)
    uv = fake_uv(tmp_path, out=json.dumps(CAPS))
    caps = Assembly(home=home, uv=uv).capabilities()
    assert caps == Capabilities(
        adapter="remotion-2d",
        sizes=("wide", "medium", "close"),
        angles=("eye", "high", "low"),
        moves=("static", "pan"),
        transitions=("cut", "fade", "end"),
        poses=("idle", "talking", "point", "shrug", "laugh"),
    )
    args = (tmp_path / "args.txt").read_text().split()
    assert args == ["run", "--quiet", "--project", str(home), "assembly", "capabilities", "--json"]


def test_movements_are_read_when_assembly_lists_them(tmp_path):
    uv = fake_uv(tmp_path, out=json.dumps({**CAPS, "movements": ["walk"]}))
    assert Assembly(home=clone(tmp_path), uv=uv).capabilities().movements == ("walk",)


def test_failing_cli_fails_by_name(tmp_path):
    uv = fake_uv(tmp_path, code=2, err="error: engine not installed")
    with pytest.raises(AssemblyError, match=r"assembly capabilities --json: exit 2: error: engine"):
        Assembly(home=clone(tmp_path), uv=uv).capabilities()


def test_not_json_fails_by_name(tmp_path):
    uv = fake_uv(tmp_path, out="hello")
    with pytest.raises(AssemblyError, match="not JSON"):
        Assembly(home=clone(tmp_path), uv=uv).capabilities()


def test_missing_list_fails_by_name(tmp_path):
    uv = fake_uv(tmp_path, out=json.dumps({k: v for k, v in CAPS.items() if k != "poses"}))
    with pytest.raises(AssemblyError, match="no poses"):
        Assembly(home=clone(tmp_path), uv=uv).capabilities()


def test_cli_step_prints_capabilities(tmp_path, monkeypatch, capsys):
    home = clone(tmp_path)
    monkeypatch.setenv("ASSEMBLY_HOME", str(home))
    monkeypatch.setattr("shutil.which", lambda _: fake_uv(tmp_path, out=json.dumps(CAPS)))
    assert main(["assembly"]) == 0
    out = capsys.readouterr().out
    assert "adapter remotion-2d" in out
    assert "poses: idle, talking, point, shrug, laugh" in out


def test_cli_step_fails_without_clone(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("ASSEMBLY_HOME", str(tmp_path / "nowhere"))
    assert main(["assembly"]) == 1
    assert "hivewood assembly: no assembly clone" in capsys.readouterr().err
