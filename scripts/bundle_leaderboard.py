"""Bundle the v1 page and every source download as one offline HTML file."""

from base64 import b64encode
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
PAGE = SITE / "kits/contest-kit-v1"
OUTPUT = ROOT / "dist/arena-tank-trouble-contest-kit-v1.html"


def uri(path, media_type):
    return f"data:{media_type};base64," + b64encode(path.read_bytes()).decode()


def bundle():
    page = (PAGE / "index.html").read_text()
    css = (
        (SITE / "style.css")
        .read_text()
        .replace(
            "url(battle.svg)", "url(" + uri(SITE / "battle.svg", "image/svg+xml") + ")"
        )
    )
    page = page.replace(
        '<link rel="stylesheet" href="../../style.css">', f"<style>{css}</style>"
    )
    page = page.replace("../../tank.svg", uri(SITE / "tank.svg", "image/svg+xml"))
    page = page.replace(
        'href="ratings.csv" download>', 'href="ratings.csv" download="ratings.csv">'
    )
    page = page.replace(
        'href="ratings.csv"', f'href="{uri(PAGE / "ratings.csv", "text/csv")}"'
    )
    pattern = r' *<script defer src="([^"]+)"></script>\n'
    scripts = [PAGE / f for f in re.findall(pattern, page)]
    scripts.extend(sorted((PAGE / "sources").glob("*.js")))
    page = re.sub(pattern, "", page)
    parts = []
    for path in sorted((PAGE / "sources").glob("*.zip")):
        parts.append(
            f'<script type="application/octet-stream" id="{path.name}">{uri(path, "application/zip")}</script>'
        )
    for path in scripts:
        script = path.read_text()
        if "</script" in script.lower():
            raise ValueError(f"Unexpected script end tag in {path}")
        parts.append("<script>\n" + script + "\n</script>")
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(page.replace("</body>", "\n".join(parts) + "\n</body>"))
    print(OUTPUT)


if __name__ == "__main__":
    bundle()
