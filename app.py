"""The window. So far it only shows the layout in window.html: nothing in it works yet."""
from pathlib import Path
import webview

# Found next to this file, so it works from any folder
PAGE = Path(__file__).parent / "window.html"


def main():
    webview.create_window(
        "IT-support",
        html=PAGE.read_text(encoding="utf-8"),
        width=700,
        height=700,
        min_size=(500, 450),
    )
    webview.start()  # waits here until the window is closed


if __name__ == "__main__":
    main()
