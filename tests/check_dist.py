"""Check what `uv build` made in dist/, in a new environment outside the source tree.

    uv build --clear && uv run --no-project tests/check_dist.py

It checks which files are in the packages. Then it does what the README tells a reader to do:
write the files, run each command, and get the output that is shown. Only times may differ.
"""

import difflib
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import venv
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "pytest_duckmut"
BLOCK = re.compile(r"(?:`([\w./]+)`[^\n`]*:\n\n)?^```(\w+)\n(.*?)^```$", re.M | re.S)


def check_files(wheel: Path, sdist: Path) -> None:
    folder = ROOT / "src" / NAME
    code = {f"{NAME}/{path.name}" for path in folder.iterdir() if path.is_file()}
    release = wheel.name.removesuffix("-py3-none-any.whl")
    about = ("METADATA", "WHEEL", "entry_points.txt", "licenses/LICENSE", "RECORD")
    wanted = code | {f"{release}.dist-info/{name}" for name in about}
    with zipfile.ZipFile(wheel) as file:
        assert set(file.namelist()) == wanted, set(file.namelist()) ^ wanted
    # hatchling always adds .gitignore, so that a wheel built from this leaves out the same.
    others = ["CHANGELOG.md", "LICENSE", "PKG-INFO", "README.md", "pyproject.toml", ".gitignore"]
    others += [f"docs/{path.name}" for path in (ROOT / "docs").iterdir()]
    wanted = {f"{release}/{name}" for name in (*others, *(f"src/{name}" for name in code))}
    with tarfile.open(sdist) as file:
        found = {member.name for member in file if not member.isdir()}
    assert found == wanted, found ^ wanted


def changed(text: str, diff: str) -> str:
    """The text after the change that a diff block shows."""
    lines = diff.splitlines(keepends=True)
    before, after = ("".join(x[1:] for x in lines if x[0] != sign) for sign in "+-")
    assert text.count(before) == 1, f"the diff does not fit the file:\n{diff}"
    return text.replace(before, after)


def without_times(text: str) -> str:
    return re.sub(r"\bin \d+\.\d+s", "in 0.00s", text)


def check_readme(readme: str, folder: Path, environment: dict[str, str]) -> None:
    file, command, compared = None, "", 0
    for name, language, text in BLOCK.findall(readme):
        if language in ("sql", "python"):
            assert name, f"no file name above this:\n{text}"
            file = folder / name
            file.write_text(text, encoding="utf-8")
        elif language == "diff":
            file.write_text(changed(file.read_text("utf-8"), text), encoding="utf-8")
        elif language == "sh":
            command = text
            print(f"$ {command}", end="", flush=True)
            done = subprocess.run(
                command, shell=True, cwd=folder, env=environment, text=True,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            )  # fmt: skip
            assert done.returncode == 0, done.stdout
        elif language != "yaml":  # an example for a CI service
            assert language == "text" and command, f"what is this?\n{text}"
            shown, found = (without_times(t).splitlines() for t in (text, done.stdout))
            diff = "\n".join(difflib.unified_diff(shown, found, "README.md", "found", lineterm=""))
            assert not diff, f"the README shows another output for {command}{diff}"
            command, compared = "", compared + 1
    assert compared == readme.count("\n```text\n") > 0


def main() -> None:
    dist = ROOT / "dist"
    (wheel,), (sdist,) = dist.glob("*.whl"), dist.glob("*.tar.gz")
    check_files(wheel, sdist)
    with tempfile.TemporaryDirectory() as temporary:
        clean, folder = Path(temporary, "venv"), Path(temporary, "readme")
        folder.mkdir()
        venv.create(clean, with_pip=True)
        ours = ("PYTHON", "PYTEST", "PIP_", "UV_", "VIRTUAL_ENV", "COLUMNS")
        environment = {k: v for k, v in os.environ.items() if not k.startswith(ours)}
        environment["PATH"] = f"{clean / 'bin'}{os.pathsep}{environment['PATH']}"
        # `pip install pytest-duckmut` must take this wheel, also once PyPI has the package.
        constraint = Path(temporary, "this-wheel.txt")
        constraint.write_text(f"pytest-duckmut @ {wheel.as_uri()}\n", encoding="utf-8")
        environment["PIP_CONSTRAINT"] = str(constraint)
        environment["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
        check_readme((ROOT / "README.md").read_text("utf-8"), folder, environment)
        pip = [clean / "bin/pip", "install", "--quiet", "pytest-xdist"]
        subprocess.run(pip, env=environment, check=True)
        script = shutil.copy(ROOT / "tests/check_wheel.py", temporary)
        subprocess.run([clean / "bin/python", script], cwd=temporary, env=environment, check=True)
    print(f"{wheel.name} and {sdist.name} are as they should be")


if __name__ == "__main__":
    sys.exit(main())
