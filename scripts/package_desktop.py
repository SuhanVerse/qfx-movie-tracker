"""Build one native desktop package. Run in a clean, disposable checkout."""
import hashlib
import importlib.metadata
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
name = "QFX Movie Tracker"
out = ROOT / "dist"
windows, mac = sys.platform == "win32", sys.platform == "darwin"
suffix = "windows-x64" if windows else "macos-arm64" if mac else "linux-x64"
expected = ["arm64"] if mac else ["amd64", "x86_64"]
if platform.machine().lower() not in expected:
    raise SystemExit("Unsupported release architecture")
notice = Path("build/notices")
notice.mkdir(parents=True, exist_ok=True)
shutil.copy("LICENSE", notice / "Tracker.txt")
for folder in (Path(sys.base_prefix), Path(os.__file__).parent):
    if (folder / "LICENSE.txt").is_file():
        shutil.copy(folder / "LICENSE.txt", notice / "Python.txt")
        break
else:
    raise SystemExit("Missing Python license file")
for package in ("playwright", "greenlet"):
    dist = importlib.metadata.distribution(package)
    for f in dist.files:
        if f.name.lower().startswith(("license", "notice")) and ".dist-info/" in str(f):
            shutil.copy(dist.locate_file(f), notice / (package + "-" + f.name))
# Playwright's driver includes the Node and browser-driver license notices.
cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed",
       "--onedir" if mac else "--onefile", "--name", name, "--noupx",
       "--add-data", f"{notice}:notices", "desktop.py"]
subprocess.run(cmd, check=True)
package = out / (name + (".exe" if windows else ".app" if mac else ""))
exe = package / "Contents/MacOS" / name if mac else package
subprocess.run([str(exe), "--self-test"], check=True, timeout=600)
dest = Path("release")
dest.mkdir(exist_ok=True)
base = dest / f"qfx-{suffix}"
if windows:
    result = base.with_suffix(".exe")
    shutil.copy2(package, result)
elif mac:
    result = base.with_suffix(".zip")
    subprocess.run(["ditto", "-c", "-k", "--keepParent", str(package), str(result)], check=True)
else:
    result = base.with_suffix(".tar.gz")
    with tarfile.open(result, "w:gz", compresslevel=1) as archive:
        archive.add(package, arcname=name)
with result.open("rb") as stream:
    print(hashlib.file_digest(stream, "sha256").hexdigest(), result.name)
