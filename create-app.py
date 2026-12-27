#!/usr/bin/env python3

import argparse
import os
import re
import secrets
import shutil
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

TEMPLATE_PROJECT = "AndroidAppTemplate"
TEMPLATE_PACKAGE = "io.github.brainage04.androidapptemplate"
TEMPLATE_LABEL = "Android App Template"
TEMPLATE_ONLY_FILES = ("README.md", "test_create_app.py", "test_check_typed_text.py", Path(__file__).name)
SIGNING_KEY_DAYS = 30 * 365
TEXT_SUFFIXES = {".kt", ".kts", ".plist", ".properties", ".pro", ".toml", ".xcconfig", ".xml"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create a buildable Compose Multiplatform app from this template.",
    )
    parser.add_argument("project_name", help="PascalCase Gradle project name")
    parser.add_argument("package_name", help="lowercase Android application ID")
    parser.add_argument("destination", nargs="?", help="output directory; defaults beside the template")
    parser.add_argument("--app-name", help="launcher label; defaults to the project name")
    args = parser.parse_args()

    if re.fullmatch(r"[A-Z][A-Za-z0-9]*", args.project_name) is None:
        parser.error("project_name must be a PascalCase identifier, for example MyNewApp")
    if re.fullmatch(r"(?:[a-z][a-z0-9_]*\.)+[a-z][a-z0-9_]*", args.package_name) is None:
        parser.error("package_name must be a lowercase dotted identifier, for example io.github.brainage04.mynewapp")
    return args


def prune_empty_parents(path: Path, stop: Path) -> None:
    while path != stop and not any(path.iterdir()):
        parent = path.parent
        path.rmdir()
        path = parent


def move_package_trees(destination: Path, package_name: str) -> None:
    for source_root in destination.glob("*/src/*/kotlin"):
        old_directory = source_root.joinpath(*TEMPLATE_PACKAGE.split("."))
        new_directory = source_root.joinpath(*package_name.split("."))
        new_directory.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(old_directory), str(new_directory))
        prune_empty_parents(old_directory.parent, source_root)


def replace_template_values(destination: Path, project_name: str, package_name: str, app_name: str) -> None:
    replacements = (
        (TEMPLATE_PACKAGE, package_name),
        (TEMPLATE_PROJECT, project_name),
        (TEMPLATE_LABEL, escape(app_name)),
    )
    for path in destination.rglob("*"):
        if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
            continue
        content = path.read_text(encoding="utf-8")
        if path.suffix == ".xcconfig":  # Apple allows no underscore in an app's identifier
            content = content.replace(TEMPLATE_PACKAGE, package_name.replace("_", "-"))
        for old, new in replacements:
            content = content.replace(old, new)
        path.write_text(content, encoding="utf-8")

    for path in sorted(destination.rglob(f"*{TEMPLATE_PROJECT}*"), key=lambda item: len(item.parts), reverse=True):
        path.rename(path.with_name(path.name.replace(TEMPLATE_PROJECT, project_name)))


def create_signing_key(destination: Path, project_name: str, app_name: str) -> None:
    """Give the app its own key in the git-ignored .signing/, read by androidApp/build.gradle.kts."""
    signing = destination / ".signing"
    signing.mkdir(mode=0o700)
    alias = project_name.lower()
    keystore = signing / f"{alias}.jks"
    # PKCS12 has one password for the store and the key.
    password = secrets.token_urlsafe(24)
    common_name = re.sub(r'([,+"\\<>;=#])', r"\\\1", app_name)
    subprocess.run(
        [
            "keytool", "-genkeypair", "-noprompt",
            "-keystore", str(keystore), "-storetype", "PKCS12",
            "-alias", alias, "-keyalg", "RSA", "-keysize", "4096", "-validity", str(SIGNING_KEY_DAYS),
            "-dname", f"CN={common_name}, O=brainage04",
            "-storepass:env", "SIGNING_PASSWORD", "-keypass:env", "SIGNING_PASSWORD",
        ],
        env={**os.environ, "SIGNING_PASSWORD": password},
        check=True,
        stdout=subprocess.DEVNULL,
    )
    keystore.chmod(0o600)
    properties = signing / "signing.properties"
    properties.touch(mode=0o600)
    properties.write_text(
        f"storeFile={keystore.name}\nstorePassword={password}\nkeyAlias={alias}\nkeyPassword={password}\n",
        encoding="utf-8",
    )


def main() -> None:
    args = parse_args()
    source = Path(__file__).resolve().parent
    destination = Path(args.destination).expanduser() if args.destination else source.parent / args.project_name
    destination = destination.resolve()
    if destination.exists():
        raise SystemExit(f"Destination already exists: {destination}")
    if shutil.which("keytool") is None:
        raise SystemExit("keytool (from a JDK) is needed to create the app's signing key")
    app_name = args.app_name or args.project_name

    shutil.copytree(
        source,
        destination,
        ignore=shutil.ignore_patterns(
            ".git",
            ".omp",
            ".signing",
            ".gradle",
            ".kotlin",
            "build",
            "local.properties",
            "*.iml",
            "*.apk",
            "__pycache__",
            "mutants",
            ".project",
            ".classpath",
            ".settings",
        ),
    )
    for name in TEMPLATE_ONLY_FILES:
        (destination / name).unlink()
    move_package_trees(destination, args.package_name)
    replace_template_values(
        destination,
        project_name=args.project_name,
        package_name=args.package_name,
        app_name=app_name,
    )
    create_signing_key(destination, args.project_name, app_name)
    print(destination)
    print("Its signing key is in .signing/ and git ignores it. Keep a copy in a safe place: without it the app cannot be updated.")


if __name__ == "__main__":
    main()
