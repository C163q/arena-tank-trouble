"""Exercise the static leaderboard offline and under a project Pages URL."""

import csv
from collections import Counter
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
OUT = ROOT / ".tmp/results-pages"
PREFIX = "https://c163q.github.io/arena-tank-trouble/"


def check_page(page):
    assert "仅代表本次测试结果" in page.locator(".notice").inner_text()
    assert page.locator("#rows tr").count() == 10
    for width in (320, 360, 390, 430, 740, 741, 768, 921, 1101, 1360):
        page.set_viewport_size({"width": width, "height": 940})
        assert page.evaluate("document.body.scrollWidth <= innerWidth"), width
        assert page.evaluate(
            "document.querySelector('table').getBoundingClientRect().right <= "
            "document.querySelector('#ratings').getBoundingClientRect().right"
        ), width
        if width in (390, 1360):
            page.screenshot(path=OUT / f"preview-{width}.png", full_page=True)

    for k in (2, 3, 4):
        page.locator(f'[data-mode="{k}"]').click()
        for skip in range(7):
            page.select_option("#maps", str(skip))
            rows = page.locator("#rows tr").evaluate_all(
                "rows=>rows.map(row=>[row.cells[1].innerText, Number(row.cells[2].textContent), "
                "Number(row.cells[3].textContent)])"
            )
            board = page.evaluate(f"results.boards[{k}][{skip}]")
            assert rows == [
                [s["label"], int(s["elo"] + 0.5), s["played"]] for s in board
            ]
            assert sum(s["played"] for s in board) == k * {2: 90, 3: 96, 4: 92}[k] * (
                5 if skip else 6
            )
        page.select_option("#maps", "0")
        page.click("#watch")
        assert page.locator("#clip").input_value() == str(k - 2)
        page.wait_for_function("Number(document.querySelector('#seek').value)>0")
        page.click("#play")
        page.select_option("#speed", "2")
        page.locator("#seek").evaluate(
            "s=>{s.value=s.max;s.dispatchEvent(new Event('input'))}"
        )
        assert page.locator("#score span").count() == k
        assert page.locator("#score").inner_text().count("分") == k
        if k == 4:
            page.screenshot(path=OUT / "playback.png")
        page.keyboard.press("Escape")
        assert not page.locator("dialog").is_visible()

    duels = page.evaluate("results.duels")
    assert len(duels) == 540
    assert len({tuple(d[:3]) for d in duels}) == 540
    records = Counter()
    for _, a, b, p, q, win_a, win_b in duels:
        assert (win_a == (p >= 2)) and (win_b == (q >= 2))
        records[a, b, win_a - win_b] += 1
        records[b, a, win_b - win_a] += 1
    names = page.locator("#left option").all_text_contents()
    for a in names:
        for b in names:
            if a == b:
                continue
            page.select_option("#left", a)
            page.select_option("#right", b)
            expected = [records[a, b, i] for i in (1, 0, -1)]
            assert page.locator("#summary strong").inner_text() == " / ".join(
                map(str, expected)
            )
            assert page.locator("#games article div").count() == 12
    page.click("#swap")
    assert page.locator("#left").input_value() == names[-2]
    assert page.locator("#right").input_value() == names[-1]
    page.set_viewport_size({"width": 320, "height": 740})
    page.click("#watch")
    page.select_option("#clip", "0")
    assert page.evaluate(
        "document.querySelector('dialog').scrollWidth <= "
        "document.querySelector('dialog').clientWidth"
    )
    page.click("#close")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    errors = []

    def serve(route):
        url = route.request.url
        if url == PREFIX:
            return route.fulfill(path=SITE / "index.html")
        if url.startswith(PREFIX) and url[len(PREFIX) :] in assets:
            return route.fulfill(path=SITE / url[len(PREFIX) :])
        errors.append(url)
        route.abort()

    assets = {p.name for p in SITE.iterdir()}
    assert (
        len(
            list(
                csv.DictReader(
                    (SITE / "ratings.csv").read_text(encoding="utf-8-sig").splitlines()
                )
            )
        )
        == 26
    )
    for p in SITE.iterdir():
        assert not p.is_symlink() and p.suffix in (
            ".js",
            ".css",
            ".html",
            ".csv",
            ".svg",
        )
        assert all(
            s not in p.read_text()
            for s in ("/home/", "libteam.so", "runs/", "../", ".tmp/")
        ), p
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/chromium")
        page = browser.new_page()
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto((SITE / "index.html").as_uri())
        assert page.locator("#rows tr").count() == 10
        assert page.locator("#watch").is_enabled()
        page.route("**/*", serve)
        page.goto(PREFIX)
        check_page(page)
        assert not errors, errors
        browser.close()
    print(
        "Verified offline loading, project subpath, 21 boards, 90 pairings and 3 replays."
    )


if __name__ == "__main__":
    main()
