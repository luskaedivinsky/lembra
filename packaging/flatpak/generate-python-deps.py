#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Gera python-deps.json: dependências do Lembra como wheels fixadas (URL + sha256).

O flatpak-builder constrói sem rede; por isso cada wheel entra como arquivo verificado.
Rode quando mudar as dependências ou a versão do runtime GNOME:

    python packaging/flatpak/generate-python-deps.py --python 3.13
"""
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
import tomllib
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ARCHES = {"x86_64": "x86_64", "aarch64": "aarch64"}
GLIBC = ["manylinux_2_39", "manylinux_2_34", "manylinux_2_28", "manylinux_2_17", "manylinux2014"]


def requirements():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    build = project["build-system"]["requires"]
    extras = project["project"]["optional-dependencies"]
    wanted = dict.fromkeys(extras["google"] + extras["microsoft"])  # sem duplicatas, em ordem
    return build + list(wanted)


def download(arch, python, dest):
    platforms = [arg for tag in GLIBC for arg in ("--platform", f"{tag}_{arch}")]
    abi = "cp" + python.replace(".", "")
    subprocess.run([sys.executable, "-m", "pip", "download", "--quiet", "--only-binary=:all:",
                    "--python-version", python, "--implementation", "cp", "--abi", abi,
                    "--abi", "abi3", "--abi", "none", *platforms, "-d", str(dest),
                    *requirements()], check=True)
    return sorted(dest.glob("*.whl"))


def pypi_url(wheel):
    name, version = wheel.name.split("-")[:2]
    with urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{version}/json", timeout=30) as r:
        release = json.load(r)
    digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
    for item in release["urls"]:
        if item["filename"] == wheel.name and item["digests"]["sha256"] == digest:
            return item["url"], digest
    raise SystemExit(f"{wheel.name} não encontrado no PyPI com o mesmo sha256")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--python", default="3.13", help="versão do Python do runtime")
    args = parser.parse_args()
    sources = {}
    for arch in ARCHES:
        with tempfile.TemporaryDirectory() as directory:
            for wheel in download(arch, args.python, Path(directory)):
                url, digest = pypi_url(wheel)
                entry = sources.setdefault(wheel.name, {"type": "file", "url": url,
                                                        "sha256": digest, "arches": set()})
                entry["arches"].add(arch)
    files = []
    for name in sorted(sources):
        entry = sources.pop(name)
        arches = sorted(entry.pop("arches"))
        if len(arches) < len(ARCHES):
            entry["only-arches"] = arches
        files.append(entry)
    module = {
        "name": "python-deps",
        "buildsystem": "simple",
        "build-commands": [
            "pip3 install --no-index --find-links=. --prefix=${FLATPAK_DEST} --no-build-isolation"
            " --ignore-installed " + " ".join(f'"{r}"' for r in requirements()[1:]),
            "mkdir -p ${FLATPAK_DEST}/share/lembra-wheels && cp setuptools-*.whl"
            " ${FLATPAK_DEST}/share/lembra-wheels/",
        ],
        "sources": files,
    }
    target = Path(__file__).with_name("python-deps.json")
    target.write_text(json.dumps(module, indent=2) + "\n", encoding="utf-8")
    print(f"{target.relative_to(ROOT)}: {len(files)} wheels")


if __name__ == "__main__":
    main()
