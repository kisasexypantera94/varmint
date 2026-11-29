"""Exercise CI's packaging command with an artifact and no guest builder."""

import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]


def bundle_command():
    lines = (ROOT / ".github/workflows/build.yml").read_text().splitlines()
    start = lines.index("      - name: Build Varmint.app") + 1
    while lines[start].lstrip().startswith("#"):
        start += 1
    run = lines[start].removeprefix("        run: ")
    if run != "|":
        return run
    body = []
    for line in lines[start + 1:]:
        if line and not line.startswith("          "):
            break
        body.append(line[10:])
    return "\n".join(body)


class CIBundleTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.guest = self.root / "build/guest"
        self.guest.mkdir(parents=True)
        artifacts = ("Image", "initrd", "varmint-debian.raw.zst")
        sums = []
        for name in artifacts:
            data = f"fixture: {name}\n".encode()
            (self.guest / name).write_bytes(data)
            sums.append(f"{hashlib.sha256(data).hexdigest()}  {name}\n")
        (self.guest / "SHA256SUMS").write_text("".join(sums))
        shutil.copyfile(ROOT / "Makefile", self.root / "Makefile")
        (self.root / "guest").mkdir()
        self.executable("guest/build-image.sh", "echo unexpected guest rebuild >&2\nexit 99\n")
        (self.root / "scripts").mkdir()
        self.executable("scripts/build-app.sh", 'printf "%s\\n" "$@" > bundle-args\n')

    def executable(self, name, body):
        path = self.root / name
        path.write_text("#!/bin/sh\n" + body)
        path.chmod(0o755)

    def run_bundle(self):
        return subprocess.run(
            ["bash", "-e", "-o", "pipefail", "-c", bundle_command()],
            cwd=self.root,
            capture_output=True,
            text=True,
        )

    def test_packages_downloaded_guest_without_rebuilding(self):
        result = self.run_bundle()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(
            (self.root / "bundle-args").read_text().splitlines(),
            [
                "--skip-dependencies",
                "--kernel", "build/guest/Image",
                "--initrd", "build/guest/initrd",
                "--base-image", "build/guest/varmint-debian.raw.zst",
            ],
        )

    def test_rejects_corrupted_or_missing_guest_before_packaging(self):
        for missing in (False, True):
            with self.subTest(missing=missing):
                kernel = self.guest / "Image"
                if missing:
                    kernel.unlink()
                else:
                    kernel.write_text("corrupted\n")
                result = self.run_bundle()
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse((self.root / "bundle-args").exists())
