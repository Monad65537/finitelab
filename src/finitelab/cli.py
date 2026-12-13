"""Launch the packaged Streamlit application."""

import sys
from io import TextIOWrapper
from pathlib import Path


def main() -> None:
    try:
        from streamlit.web import cli
    except ModuleNotFoundError as error:
        if error.name != "streamlit":
            raise
        raise SystemExit(
            'The app requires Streamlit. Install it with pip install "finitelab[app]".'
        ) from None

    app = Path(__file__).with_name("app.py")
    # Streamlit's help includes Unicode symbols even when stdout uses a legacy code page.
    if (
        sys.platform == "win32"
        and isinstance(sys.stdout, TextIOWrapper)
        and not sys.stdout.isatty()
    ):
        sys.stdout.reconfigure(encoding="utf-8")
    cli.main(args=["run", str(app), *sys.argv[1:]], prog_name="finitelab")
