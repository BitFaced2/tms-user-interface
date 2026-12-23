"""Let the Windows packager encode the custom application icon as an ICO."""
import shutil
from pathlib import Path

from PyInstaller.building.icon import normalize_icon_type


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    build = root / "build"
    build.mkdir(exist_ok=True)
    generated = normalize_icon_type(str(root / "web" / "tms-automation-icon.png"), ("ico",), "ico", str(build))
    shutil.copyfile(generated, build / "tms.ico")
