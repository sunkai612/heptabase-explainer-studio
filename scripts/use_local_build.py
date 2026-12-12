"""Use a local build on this computer without `uv tool`: the `explainer-studio` command made from a commit, kept in its
own virtual environment, and on PATH only in a shell where the builds folder's activate script was sourced.

    uv run python scripts/use_local_build.py                    # build the current commit and use it
    uv run python scripts/use_local_build.py --ref <branch or tag>
    uv run python scripts/use_local_build.py --list             # the builds, the one in use marked
    uv run python scripts/use_local_build.py --use <version>    # use an earlier build again
    source ~/.local/share/explainer-studio-local-builds/activate   # then start the agent from this shell

A build is a snapshot of one commit, made as use_dev_build.py makes it (`git archive`, the dev build version written
in) and installed from uv.lock into `builds/<version>/`, so every video records the commit that made it, and `upgrade`
leaves it alone as a dev build. A build never changes; `current` points at the one in use. The activate script puts
`bin/` first on PATH: `explainer-studio` runs the current build, and `explainer-studio-dev` runs this repository's
working tree as it is, for trying a command by hand (it refuses `upgrade`, which would install the release as a uv
tool). `deactivate_explainer_studio` takes them off PATH again. The programs `setup` installs (ffmpeg, LaTeX, fonts)
live in the user data folder and are shared by every build.
"""

from __future__ import annotations

import argparse
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from installation import REPOSITORY_DIR_PATH, print_progress
from use_dev_build import find_commit_and_version, write_snapshot

from explainer_studio.cli.upgrade import PYTHON_VERSION
from explainer_studio.errors import StudioError

LOCAL_BUILDS_DIR_PATH_ENV = "EXPLAINER_STUDIO_LOCAL_BUILDS_DIR"
DEFAULT_LOCAL_BUILDS_DIR_PATH = Path.home() / ".local" / "share" / "explainer-studio-local-builds"
CURRENT_BUILD_LINK_NAME = "current"
# written last into a build's folder: a folder without it is a build that stopped half way. A virtual environment cannot
# be moved (its commands name its Python by full path), so a build is installed in place, not renamed into place.
BUILD_COMPLETE_MARKER_FILE_NAME = ".build-complete"

STABLE_LAUNCHER_TEMPLATE = """\
#!/bin/sh
# the current local build (scripts/use_local_build.py)
exec {current_studio_file_path} "$@"
"""

DEV_LAUNCHER_TEMPLATE = """\
#!/bin/sh
# the working tree of {repository_dir_path} as it is, for trying a command by hand (scripts/use_local_build.py)
if [ "${{1:-}}" = "upgrade" ]; then
  echo "explainer-studio-dev does not upgrade: it would install the release as a uv tool" >&2
  exit 1
fi
exec uv run --project {repository_dir_path} explainer-studio "$@"
"""

ACTIVATE_TEMPLATE = """\
# Source this file (it cannot be run): in this shell and the programs it starts, such as a coding agent,
# `explainer-studio` runs the current local build and `explainer-studio-dev` the repository's working tree.
if [ -z "${{EXPLAINER_STUDIO_LOCAL_BUILD_IS_ACTIVE:-}}" ]; then
  EXPLAINER_STUDIO_LOCAL_BUILD_PREVIOUS_PATH="$PATH"
  PATH={bin_dir_path}:"$PATH"
  EXPLAINER_STUDIO_LOCAL_BUILD_IS_ACTIVE=1
  export PATH EXPLAINER_STUDIO_LOCAL_BUILD_IS_ACTIVE
fi
deactivate_explainer_studio() {{
  PATH="$EXPLAINER_STUDIO_LOCAL_BUILD_PREVIOUS_PATH"
  export PATH
  unset EXPLAINER_STUDIO_LOCAL_BUILD_IS_ACTIVE EXPLAINER_STUDIO_LOCAL_BUILD_PREVIOUS_PATH
  unset -f deactivate_explainer_studio
}}
"""


def get_local_builds_dir_path() -> Path:
    return Path(os.environ.get(LOCAL_BUILDS_DIR_PATH_ENV) or DEFAULT_LOCAL_BUILDS_DIR_PATH)


def get_build_dir_path(local_builds_dir_path: Path, version: str) -> Path:
    return local_builds_dir_path / "builds" / version


def write_launchers(local_builds_dir_path: Path, repository_dir_path: Path) -> None:
    """Write the activate script and the two commands it puts on PATH."""
    bin_dir_path = local_builds_dir_path / "bin"
    bin_dir_path.mkdir(parents=True, exist_ok=True)
    current_studio_file_path = local_builds_dir_path / CURRENT_BUILD_LINK_NAME / "bin" / "explainer-studio"
    launcher_file_path_to_text_map = {
        bin_dir_path / "explainer-studio": STABLE_LAUNCHER_TEMPLATE.format(
            current_studio_file_path=shlex.quote(str(current_studio_file_path))),
        bin_dir_path / "explainer-studio-dev": DEV_LAUNCHER_TEMPLATE.format(
            repository_dir_path=shlex.quote(str(repository_dir_path))),
    }
    for launcher_file_path, text in launcher_file_path_to_text_map.items():
        launcher_file_path.write_text(text, encoding="utf-8")
        launcher_file_path.chmod(0o755)
    (local_builds_dir_path / "activate").write_text(
        ACTIVATE_TEMPLATE.format(bin_dir_path=shlex.quote(str(bin_dir_path))), encoding="utf-8")


def list_build_versions(local_builds_dir_path: Path) -> list[str]:
    builds_dir_path = local_builds_dir_path / "builds"
    return sorted(path.name for path in builds_dir_path.iterdir() if (path / BUILD_COMPLETE_MARKER_FILE_NAME).is_file()) \
        if builds_dir_path.is_dir() else []


def find_current_build_version(local_builds_dir_path: Path) -> str | None:
    current_link_path = local_builds_dir_path / CURRENT_BUILD_LINK_NAME
    return Path(os.readlink(current_link_path)).name if current_link_path.is_symlink() else None


def use_build(local_builds_dir_path: Path, version: str) -> None:
    """Point `current` at an existing build; the switch is one rename, so a running command never sees it half
    done."""
    if version not in list_build_versions(local_builds_dir_path):
        raise StudioError(f"no local build {version!r}", "only built versions can be used",
                          "run with --list to see them, or build it first")
    current_link_path = local_builds_dir_path / CURRENT_BUILD_LINK_NAME
    next_link_path = local_builds_dir_path / f".{CURRENT_BUILD_LINK_NAME}.next"
    next_link_path.unlink(missing_ok=True)
    next_link_path.symlink_to(Path("builds") / version, target_is_directory=True)
    os.replace(next_link_path, current_link_path)


def install_build(snapshot_dir_path: Path, build_dir_path: Path, version: str) -> None:
    """Install the snapshot and its locked dependencies into `build_dir_path`, then check the version it reports."""
    uv_path = os.environ.get("UV") or shutil.which("uv")
    if uv_path is None:
        raise StudioError("uv is not on PATH", "a local build is installed with uv from uv.lock", "install uv")
    environment = {name: value for name, value in os.environ.items() if name != "VIRTUAL_ENV"}
    environment["UV_PROJECT_ENVIRONMENT"] = str(build_dir_path)
    completed = subprocess.run([uv_path, "sync", "--frozen", "--no-dev", "--no-editable", "--python", PYTHON_VERSION],
                               cwd=snapshot_dir_path, env=environment, stdout=sys.stderr, check=False)
    if completed.returncode != 0:
        raise StudioError("uv could not install the build", "see uv's messages above",
                          "fix the problem and run this script again")
    studio_file_path = build_dir_path / "bin" / "explainer-studio"
    reported_version = subprocess.run([str(studio_file_path), "--version"], capture_output=True, text=True,
                                      check=False).stdout.strip()
    if reported_version != f"explainer-studio {version}":
        raise StudioError(f"the build reports {reported_version!r}, not explainer-studio {version}",
                          "uv reused an earlier build of the package", "delete the build's folder and run this again")


def build_and_use(local_builds_dir_path: Path, ref: str | None) -> str:
    commit_id, version = find_commit_and_version(ref)
    build_dir_path = get_build_dir_path(local_builds_dir_path, version)
    if version in list_build_versions(local_builds_dir_path):
        print_progress(f"local build {version} exists: using it")
    else:
        shutil.rmtree(build_dir_path, ignore_errors=True)  # a build that stopped half way
        with tempfile.TemporaryDirectory(prefix="explainer-studio-local-build-") as temporary_dir_path:
            snapshot_dir_path = Path(temporary_dir_path)
            print_progress(f"local build {version}: exporting {commit_id[:7]}")
            write_snapshot(commit_id, version, snapshot_dir_path)
            install_build(snapshot_dir_path, build_dir_path, version)
        (build_dir_path / BUILD_COMPLETE_MARKER_FILE_NAME).write_text(f"{commit_id}\n", encoding="utf-8")
    write_launchers(local_builds_dir_path, REPOSITORY_DIR_PATH)
    use_build(local_builds_dir_path, version)
    return version


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action_group = parser.add_mutually_exclusive_group()
    action_group.add_argument("--ref", help="the branch, tag or commit to build (default: the current commit, which "
                                            "must have no uncommitted changes)")
    action_group.add_argument("--list", dest="should_list", action="store_true", help="list the builds")
    action_group.add_argument("--use", dest="version", help="use an existing build")
    arguments = parser.parse_args()
    local_builds_dir_path = get_local_builds_dir_path()
    try:
        if arguments.should_list:
            current_version = find_current_build_version(local_builds_dir_path)
            for version in list_build_versions(local_builds_dir_path):
                print(f"{'*' if version == current_version else ' '} {version}")
            return
        if arguments.version:
            write_launchers(local_builds_dir_path, REPOSITORY_DIR_PATH)
            use_build(local_builds_dir_path, arguments.version)
            version = arguments.version
        else:
            version = build_and_use(local_builds_dir_path, arguments.ref)
    except StudioError as error:
        print(error.format(), file=sys.stderr)
        sys.exit(1)
    print(f"Using local build {version}")
    print(f"In a new shell: source {shlex.quote(str(local_builds_dir_path / 'activate'))}, then start the agent there.")


if __name__ == "__main__":
    main()
