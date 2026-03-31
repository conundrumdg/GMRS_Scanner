"""
GMRS Scanner web application.

Lists available HTML utilization reports by date.
Serves individual report files on request.

Served via Gunicorn behind Apache (port 80).
"""

import re
from pathlib import Path

from flask import Flask, abort, render_template, send_file

app = Flask(__name__)

# Resolve the reports/html directory relative to this file's project root.
_REPORTS_DIR = (Path(__file__).parent.parent / "reports" / "html").resolve()
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@app.route("/")
def index():
    dates = sorted(
        [f.stem for f in _REPORTS_DIR.glob("*.html") if _DATE_RE.match(f.stem)],
        reverse=True,
    )
    return render_template("index.html", dates=dates)


@app.route("/report/<date>")
def report(date: str):
    # Validate format before touching the filesystem.
    if not _DATE_RE.match(date):
        abort(400)

    report_path = (_REPORTS_DIR / f"{date}.html").resolve()

    # Guard against symlink-based path traversal outside the reports directory.
    try:
        report_path.relative_to(_REPORTS_DIR)
    except ValueError:
        abort(400)

    if not report_path.is_file():
        abort(404)

    return send_file(str(report_path), mimetype="text/html")


if __name__ == "__main__":
    # Development use only — production runs via Gunicorn.
    app.run(host="0.0.0.0", port=5000, debug=False)
