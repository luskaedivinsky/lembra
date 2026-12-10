# SPDX-License-Identifier: GPL-3.0-only
"""A página inicial e os guias não podem apontar para arquivos ou versões que não existem."""
import re
import tomllib
import unicodedata
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]
LINK = re.compile(r"\]\(([^)\s]+)\)|src=\"([^\"]+)\"")
RELEASES = "https://github.com/luskaedivinsky/lembra/releases/download/"


def desktop_version():
    with open(ROOT / "pyproject.toml", "rb") as file:
        return tomllib.load(file)["project"]["version"]


def android_version():
    gradle = (ROOT / "android" / "build.gradle.kts").read_text(encoding="utf-8")
    return re.search(r'versionName = "([^"]+)"', gradle).group(1)


def anchors(path):
    """Âncoras no formato do GitHub: minúsculas, sem pontuação, espaços viram hífen."""
    result = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            title = line.lstrip("#").strip().casefold()
            title = "".join(c for c in title if c.isalnum() or c in " -_"
                            or unicodedata.category(c).startswith("L"))
            result.add(title.replace(" ", "-"))
    return result


class DocsTests(unittest.TestCase):
    def test_relative_links_point_to_existing_files_and_headings(self):
        missing = []
        for doc in DOCS:
            for match in LINK.finditer(doc.read_text(encoding="utf-8")):
                target = match.group(1) or match.group(2)
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                file, _, anchor = target.partition("#")
                path = (doc.parent / file).resolve()
                if not path.exists():
                    missing.append(f"{doc.name}: {target}")
                elif anchor and anchor not in anchors(path):
                    missing.append(f"{doc.name}: âncora {target}")
        self.assertEqual(missing, [])

    def test_download_links_follow_current_versions(self):
        desktop, android = desktop_version(), android_version()
        expected = {
            "README.md": [f"{RELEASES}v{desktop}/Lembra-{desktop}-windows-x64-setup.exe",
                          f"{RELEASES}v{desktop}/Lembra-{desktop}-linux-x86_64.flatpak",
                          f"{RELEASES}v{desktop}/Lembra-{desktop}-linux-aarch64.flatpak",
                          f"{RELEASES}android-v{android}/lembra-{android}.apk"],
            "docs/INSTALAR-WINDOWS.md": [
                f"{RELEASES}v{desktop}/Lembra-{desktop}-windows-x64-setup.exe",
                f"{RELEASES}v{desktop}/Lembra-{desktop}-windows-x64-portable.zip"],
            "docs/INSTALAR-ANDROID.md": [f"{RELEASES}android-v{android}/lembra-{android}.apk"],
        }
        for name, urls in expected.items():
            text = (ROOT / name).read_text(encoding="utf-8")
            for url in urls:
                self.assertTrue(url in text, f"{name} sem o link {url}")
            # Nenhum link de download antigo esquecido no meio do texto.
            for url in re.findall(re.escape(RELEASES) + r"[^)\s\"]+", text):
                self.assertTrue(f"v{desktop}/" in url or f"android-v{android}/" in url, url)

    def test_screenshots_on_home_page_exist(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for image in re.findall(r'src="(docs/img/[^"]+)"', readme):
            self.assertTrue((ROOT / image).stat().st_size > 10_000, image)


if __name__ == "__main__":
    unittest.main()
