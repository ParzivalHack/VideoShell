"""Build the two PyPI wheels. Native libraries ship in separate dependencies."""
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist" / "upload"
PLATFORMS = ("win_amd64", "manylinux_2_28_x86_64")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    wheels = []
    for platform in PLATFORMS:
        subprocess.run(
            [sys.executable, "-c", "import setuptools; setuptools.setup()",
             "bdist_wheel", "--plat-name", platform, "--dist-dir", str(OUT)],
            cwd=ROOT, check=True,
        )
        tag = "py3-none-" + platform
        wheel, = OUT.glob(f"videoshell-*-{tag}.whl")
        with ZipFile(wheel) as archive:
            metadata, = [n for n in archive.namelist() if n.endswith(".dist-info/WHEEL")]
            if f"Tag: {tag}" not in archive.read(metadata).decode().splitlines():
                raise RuntimeError(f"Incorrect tag in {wheel}")
            if any(n.endswith((".dll", ".exe", ".so", ".pyd", ".dylib")) for n in archive.namelist()):
                raise RuntimeError("Native libraries require a platform-specific build")
        wheels.append(wheel)
    subprocess.run([sys.executable, "-m", "twine", "check", "--strict", *wheels], check=True)


if __name__ == "__main__":
    main()

