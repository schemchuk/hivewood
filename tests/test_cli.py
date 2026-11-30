import pytest

from hivewood import __version__
from hivewood.cli import STEPS, main


def test_help_lists_every_step(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--help"])
    assert exc.value.code == 0
    out = capsys.readouterr().out
    for step in STEPS:
        assert step in out


def test_no_command_prints_help(capsys):
    assert main([]) == 0
    assert "usage: hivewood" in capsys.readouterr().out


def test_version(capsys):
    with pytest.raises(SystemExit):
        main(["--version"])
    assert __version__ in capsys.readouterr().out


def test_unbuilt_step_fails_clearly(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["release"])
    assert exc.value.code == 2
    assert "the following arguments are required: episode" in capsys.readouterr().err
