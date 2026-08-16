"""CLI help / no-assess placeholder for the Story 1.2 unit matrix row."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from acquisition.cli import build_parser, main


def test_help_exits_zero(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as excinfo:
        main(["--help"])
    assert excinfo.value.code == 0
    output = capsys.readouterr().out
    assert "acquisition" in output
    assert "assess" not in output.lower()


def test_parser_has_no_assess_subcommand() -> None:
    parser = build_parser()
    subparsers = [
        action
        for action in parser._actions
        if isinstance(action, argparse._SubParsersAction)
    ]
    assert subparsers == []


def test_assess_is_rejected() -> None:
    with pytest.raises(SystemExit) as excinfo:
        main(["assess"])
    assert excinfo.value.code != 0


def _acquisition_binary() -> str | None:
    for interpreter in (Path(sys.executable), Path(sys.executable).resolve()):
        candidate = interpreter.parent / "acquisition"
        if candidate.is_file():
            return str(candidate)
    return shutil.which("acquisition")


def test_console_script_help_when_installed() -> None:
    binary = _acquisition_binary()
    assert binary is not None, "acquisition console script is not installed"
    result = subprocess.run(
        [binary, "--help"],
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )
    assert result.returncode == 0
    assert "Acquisition platform operator CLI" in result.stdout
    assert "assess" not in result.stdout
