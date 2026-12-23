"""Package the portable folder without PowerShell's exclusive source-file locks."""
import os
import sys
import time
import zipfile
from pathlib import Path


def package(version):
    root = Path(__file__).resolve().parent.parent
    source = root / "dist" / "TMS User Interface"
    destination = root / "dist" / f"TMS-User-Interface-{version}-Windows.zip"
    temporary = destination.with_suffix(".zip.partial")
    for attempt in range(4):
        try:
            with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as archive:
                for path in sorted(source.rglob("*")):
                    if path.is_file():
                        archive.write(path, path.relative_to(source.parent))
            os.replace(temporary, destination)
            print(f"Portable package: {destination}")
            return
        except PermissionError:
            if attempt == 3:
                raise
            time.sleep(1)


if __name__ == "__main__":
    package(sys.argv[1])
