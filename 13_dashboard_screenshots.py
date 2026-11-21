"""Screenshots of the six dashboard pages for the Milestone 3 report.

Uses headless Microsoft Edge (or Chrome). The basemap tiles need an internet
connection; the data layers are local files.
"""

import shutil
import subprocess
import tempfile
from pathlib import Path

from config import FIG, ROOT

DASH = ROOT / "dashboard"
SHOT_PAGE = DASH / "_screenshot.html"
# Headless capture does not wait for D3 transitions, so bars would be caught mid-animation.
# The temporary copy applies every transition immediately.
NO_TRANSITIONS = (
    '<script src="vendor/d3.min.js"></script>\n'
    "<script>d3.selection.prototype.transition = function () { return this; };"
    "d3.selection.prototype.duration = function () { return this; };</script>"
)
BROWSERS = [
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
]
# Window height per page, tall enough that each scrolling page fits in one image.
VIEWS = {
    "map": 1000,
    "air": 1500,
    "industry": 1900,
    "roads": 1450,
    "models": 1650,
    "limits": 1100,
}


def browser():
    for path in BROWSERS:
        if path.exists():
            return path
    raise SystemExit("Edge or Chrome was not found")


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    exe = browser()
    html = (DASH / "index.html").read_text(encoding="utf-8")
    SHOT_PAGE.write_text(html.replace('<script src="vendor/d3.min.js"></script>', NO_TRANSITIONS), encoding="utf-8")
    page = SHOT_PAGE.resolve().as_uri()
    profile = Path(tempfile.mkdtemp(prefix="atlas_shots_"))
    try:
        for view, height in VIEWS.items():
            out = FIG / f"dash_{view}.png"
            subprocess.run(
                [
                    str(exe),
                    "--headless=new",
                    "--disable-gpu",
                    "--hide-scrollbars",
                    "--force-prefers-reduced-motion",
                    f"--user-data-dir={profile}",
                    f"--window-size=1600,{height}",
                    "--virtual-time-budget=15000",
                    f"--screenshot={out}",
                    f"{page}#{view}",
                ],
                check=True,
                timeout=120,
            )
            print(out.name)
    finally:
        shutil.rmtree(profile, ignore_errors=True)
        SHOT_PAGE.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
