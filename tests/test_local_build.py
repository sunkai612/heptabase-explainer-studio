from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from use_local_build import (
    BUILD_COMPLETE_MARKER_FILE_NAME,
    find_current_build_version,
    get_build_dir_path,
    list_build_versions,
    use_build,
    write_launchers,
)

from explainer_studio.errors import StudioError


def _write_fake_build(local_builds_dir_path: Path, version: str) -> None:
    """A build whose command prints its version, as an installed build does."""
    bin_dir_path = get_build_dir_path(local_builds_dir_path, version) / "bin"
    bin_dir_path.mkdir(parents=True)
    studio_file_path = bin_dir_path / "explainer-studio"
    studio_file_path.write_text(f'#!/bin/sh\necho "explainer-studio {version} $*"\n', encoding="utf-8")
    studio_file_path.chmod(0o755)
    (bin_dir_path.parent / BUILD_COMPLETE_MARKER_FILE_NAME).write_text("commit\n", encoding="utf-8")


def _run_sh(script: str) -> str:
    return subprocess.run(["sh", "-c", script], capture_output=True, text=True, check=True).stdout


def test_the_activate_script_puts_the_current_build_on_path_until_deactivated(tmp_path: Path) -> None:
    _write_fake_build(tmp_path, "1.3.0.dev3+g349c2ed")
    write_launchers(tmp_path, tmp_path / "repository")
    use_build(tmp_path, "1.3.0.dev3+g349c2ed")
    activate = tmp_path / "activate"

    output = _run_sh(f'PATH=/usr/bin:/bin; . "{activate}"; . "{activate}"; explainer-studio doctor; '
                     f'echo "$PATH"; deactivate_explainer_studio; command -v explainer-studio || echo gone; '
                     f'echo "$PATH"')

    ran, activated_path, gone, restored_path = output.splitlines()
    assert ran == "explainer-studio 1.3.0.dev3+g349c2ed doctor"
    assert activated_path == f"{tmp_path / 'bin'}:/usr/bin:/bin"  # sourcing twice adds it once
    assert (gone, restored_path) == ("gone", "/usr/bin:/bin")


def test_using_an_earlier_build_switches_current_back(tmp_path: Path) -> None:
    for version in ("1.3.0.dev3+g349c2ed", "1.3.0.dev4+gabc1234"):
        _write_fake_build(tmp_path, version)
    use_build(tmp_path, "1.3.0.dev4+gabc1234")
    use_build(tmp_path, "1.3.0.dev3+g349c2ed")

    assert find_current_build_version(tmp_path) == "1.3.0.dev3+g349c2ed"
    with pytest.raises(StudioError, match="no local build"):
        use_build(tmp_path, "9.9.9")


def test_the_dev_command_refuses_to_upgrade(tmp_path: Path) -> None:
    write_launchers(tmp_path, tmp_path / "repository")

    completed = subprocess.run([str(tmp_path / "bin" / "explainer-studio-dev"), "upgrade"], capture_output=True,
                               text=True, check=False)

    assert completed.returncode == 1
    assert "install the release as a uv tool" in completed.stderr


def test_a_build_that_stopped_half_way_cannot_be_used(tmp_path: Path) -> None:
    _write_fake_build(tmp_path, "1.3.0.dev3+g349c2ed")
    get_build_dir_path(tmp_path, "1.3.0.dev4+gabc1234").mkdir(parents=True)  # no marker: its install stopped

    assert list_build_versions(tmp_path) == ["1.3.0.dev3+g349c2ed"]
    with pytest.raises(StudioError, match="no local build"):
        use_build(tmp_path, "1.3.0.dev4+gabc1234")
