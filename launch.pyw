"""Double-click development launcher; the packaged app needs no Python installation."""
import os
import traceback
from pathlib import Path

if __name__ == "__main__":
    try:
        from tms.app import main
        main()
    except Exception:
        folder = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "TMS User Interface"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "startup-error.log").write_text(traceback.format_exc(), encoding="utf-8")
        if os.name == "nt":
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, f"TMS could not start. Details were saved to:\n{folder / 'startup-error.log'}", "TMS User Interface", 0x10)
        else:
            raise
