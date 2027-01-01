"""Exercise the static leaderboard offline and under a project Pages URL."""

import csv
from base64 import b64decode
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import mimetypes
from threading import Thread
import hashlib
import sys
from zipfile import ZipFile
from collections import Counter
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
OUT = ROOT / ".tmp/results-pages"
KIT = SITE / "kits/contest-kit-v1"
PREFIX = "/arena-tank-trouble/"


def check_page(page):
    assert "仅代表本次测试结果" in page.locator(".notice").inner_text()
    limit = page.get_by_role("button", name="开发限时 60 分钟")
    tip = page.locator("#limitTip")
    assert tip.is_hidden()
    limit.hover()
    assert tip.is_visible() and "70 分钟" in tip.inner_text()
    page.keyboard.press("Escape")
    assert tip.is_hidden()
    page.mouse.move(0, 0)
    limit.focus()
    assert tip.is_visible()
    page.keyboard.press("Tab")
    assert tip.is_hidden()
    assert page.locator("#rows tr").count() == 11
    page.click("#kitMenu summary")
    current = page.locator(".edition:has([aria-current])")
    assert current.locator("time").inner_text() == "2026.12.31"
    assert (
        current.locator("a.edition-source")
        .get_attribute("href")
        .endswith("/tree/contest-kit-v1")
    )
    assert "✓" not in current.inner_text()
    page.keyboard.press("Escape")
    efforts = page.locator("#rows .model .effort").all_text_contents()
    assert efforts == ["(high)"] * 8 + ["(thinking)"]
    assert page.locator("#rows .bot .effort").count() == 0
    for width in (320, 360, 390, 430, 740, 741, 768, 921, 1101, 1360):
        page.set_viewport_size({"width": width, "height": 940})
        assert tip.evaluate("""el => {
            const hero = el.closest('.hero').getBoundingClientRect();
            const box = el.getBoundingClientRect();
            return box.left >= hero.left && box.right <= hero.right &&
                   box.top >= hero.top && box.bottom <= hero.bottom;
        }"""), width
        assert page.evaluate("document.body.scrollWidth <= innerWidth"), width
        assert page.evaluate(
            "document.querySelector('table').getBoundingClientRect().right <= "
            "document.querySelector('#ratings').getBoundingClientRect().right"
        ), width
        assert page.evaluate(
            "document.querySelector('nav').scrollWidth <= document.querySelector('nav').clientWidth"
        )
        page.select_option("#left", "Flash1017")
        page.select_option("#right", "Flash1214")
        assert page.evaluate("""() => ["#duels","#summary","#left","#right","#games"].every(
            id => document.querySelector(id).scrollWidth <= document.querySelector(id).clientWidth)"""), (
            width
        )
        page.select_option("#left", "Astra")
        page.select_option("#right", "Opus")
        if width in (320, 390, 940, 1360):
            page.locator('[data-team="Astra"]').scroll_into_view_if_needed()
            position = """() => {
              const { x, y, width } = document.querySelector('#ratings').getBoundingClientRect();
              return [x, y, width, scrollY]
            }"""
            before = page.evaluate(position)
            page.click('[data-team="Astra"]')
            assert page.evaluate(position) == before
            assert page.evaluate(
                "document.querySelector('#profile').getBoundingClientRect().right === innerWidth"
            )
            assert page.evaluate(
                "document.querySelector('#profile').scrollWidth <= document.querySelector('#profile').clientWidth"
            )
            page.click("#closeProfile")
            assert page.evaluate(position) == before
            page.evaluate("scrollTo(0,0)")
        if width in (390, 1360):
            page.screenshot(path=OUT / f"preview-{width}.png", full_page=True)

    for k in (2, 3, 4):
        page.locator(f'[data-mode="{k}"]').click()
        page.click("#mapLabel")
        for mask in range(1, 64):
            actual = page.evaluate(
                """target=>{
              const buttons=Array.from(document.querySelectorAll("[data-map]"));
              for (const add of [true,false]) buttons.forEach((button,i)=>{
                if(Boolean((1<<i)&target)===add && button.getAttribute('aria-pressed')!==String(add)) button.click();
              });
              return Array.from(document.querySelectorAll("#rows tr"),row=>[
                row.querySelector('.team-title').innerText,row.cells[2].innerText.trim(),Number(row.cells[3].innerText)]);
            }""",
                mask,
            )
            board = page.evaluate(f"results.boards[{k}][{mask}]")
            assert actual == [
                [
                    r["label"],
                    str(int(r["elo"] + 0.5)) if r["elo"] is not None else "—",
                    r["played"],
                ]
                for r in board
            ]
            assert (
                sum(r["played"] for r in board)
                == k * {2: 100, 3: 105, 4: 96}[k] * mask.bit_count()
            )
            assert page.locator("#games article").count() == mask.bit_count()
            assert (
                page.locator("#duelCount").inner_text() == f"{2 * mask.bit_count()} 局"
            )
            assert page.locator("#selection").inner_text() == (
                "至少保留一张地图"
                if mask.bit_count() == 1
                else f"已选 {mask.bit_count()} 张"
            )
            sums = page.locator("#summary strong").all_text_contents()
            assert sum(map(int, sums)) == 2 * mask.bit_count()
            # Astra won every duel on map 4.
            separated = k == 2 and mask == 8
            assert page.locator("#warning").is_visible() == separated
            assert all((r["elo"] is None) == separated for r in board)
            if mask == 1:
                page.evaluate('document.querySelector("[data-map]").click()')
                assert page.locator('[aria-pressed="true"][data-map]').count() == 1
        page.click("[data-map='2']")
        page.click("#resetMaps")
        page.click("#done")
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
        assert not page.locator("#player").is_visible()

    duels = page.evaluate("results.duels")
    assert len(duels) == 600
    assert len({tuple(d[:3]) for d in duels}) == 600
    records = Counter()
    by_seat = {}
    for number, a, b, p, q, win_a, win_b in duels:
        by_seat[number, a, b] = (p, q, win_a, win_b)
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
            if "Seed" in (a, b) and {a, b} & {"Astra", "Opus", "Helium", "Neon", "Sol"}:
                assert (1, a, b) not in by_seat
                assert page.locator("#noDuels").is_visible()
                assert page.locator("#duelCount").is_hidden()
                assert not page.locator(
                    "#summary .tally:visible, #games article"
                ).count()
                assert "尚未交手" in page.locator("#duelResult").inner_text()
                continue
            assert page.locator("#noDuels").is_hidden()
            assert page.locator("#duelCount").inner_text() == "12 局"
            assert page.locator("#summary .tally:visible").count() == 3
            expected = [records[a, b, i] for i in (1, 0, -1)]
            assert page.locator("#summary strong").all_text_contents() == list(
                map(str, expected)
            )
            # Compare every displayed row to the original seats and referee result.
            actual = page.locator("#games .bout").evaluate_all("""rows => rows.map(row => [
              row.querySelector('span').textContent, row.querySelector('span:last-child').textContent,
              row.querySelector('strong').textContent,
              ...Array.from(row.querySelectorAll('b'), b=>b.textContent)
            ])""")
            expected_rows = []
            for number in range(1, 7):
                for first, second in ((a, b), (b, a)):
                    p, q, win_left, win_right = by_seat[number, first, second]
                    if first == b:
                        p, q, win_left, win_right = q, p, win_right, win_left
                    separator = "∶" if win_left or win_right else "平"
                    expected_rows.append(
                        [
                            "1 号位" if first == a else "2 号位",
                            "2 号位" if first == a else "1 号位",
                            f"{p}{separator}{q}",
                            "胜" if win_left else "",
                            "胜" if win_right else "",
                        ]
                    )
            assert actual == expected_rows, (a, b)
    previous = page.locator("#summary strong").all_text_contents()
    page.click("#swap")
    assert page.locator("#summary strong").all_text_contents() == previous[::-1]
    assert page.locator("#left").input_value() == names[-2]
    assert page.locator("#right").input_value() == names[-1]
    page.set_viewport_size({"width": 320, "height": 740})
    page.click("#watch")
    page.select_option("#clip", "0")
    assert page.evaluate(
        "document.querySelector('#player').scrollWidth <= "
        "document.querySelector('#player').clientWidth"
    )
    page.click("#close")


def check_profiles(page):
    page.set_viewport_size({"width": 1280, "height": 900})
    page.click('[data-mode="2"]')
    profiles = page.evaluate("profiles")
    # Observe the copy request without touching the host clipboard.
    page.evaluate("""() => {
      Object.defineProperty(navigator, "clipboard", {value: {
        writeText: async text => { window.copied = text; }
      }});
    }""")
    for name in page.locator("#left option").all_text_contents():
        page.click(f'button[data-team="{name}"]')
        assert page.locator("#profile").is_visible()
        if name in profiles:
            item = profiles[name]
            effort = "thinking" if name == "Seed" else "high"
            assert item["effort"] == effort
            assert page.locator("#profileTitle .effort").inner_text() == f"({effort})"
            assert item["date"] in page.locator("#bio").inner_text()
            if name == "Seed":
                assert item["date"] == "2027-01-02"
                assert item["harness"] == "OpenCode" and item["duration"] == "57:10"
                assert "仅计第二次提交" in page.locator("#bio").inner_text()
                assert (
                    item["binary"]
                    == "843daae49c91661133b204648899d0b0386daf2a8fcf0cc30752bb112b258128"
                )
                assert item["versions"][0]["id"] == "trial2"
                assert "首测复原版" in page.locator("#history").inner_text()
                assert "未参赛" in page.locator("#history").inner_text()
            assert "正式提交源码" in page.locator("#code summary").inner_text()
            submission = page.locator(".submitted")
            assert submission.locator(".status").inner_text() == "可复现"
            assert (
                submission.locator(".package small").inner_text()
                == f"{item['versions'][0]['bytes'] / 1024:.1f} KiB"
            )
            submission.locator(".status").hover()
            assert submission.get_by_role("tooltip").is_visible()
            folder = f"{name}-{item['versions'][0]['id']}"
            command = f"unzip {folder}.zip -d {folder} &&\nmake -C {folder}"
            page.click("#copyBuild")
            assert page.evaluate("window.copied") == command
            assert page.locator("#copyBuild").inner_text() == "已复制"
            if name == "Astra":
                page.evaluate(
                    "() => {navigator.clipboard.writeText = async () => {throw Error()}}"
                )
                page.click("#copyBuild")
                assert page.evaluate("String(getSelection())") == command
                page.evaluate(
                    "() => {navigator.clipboard.writeText = async text => {window.copied=text}}"
                )
            for matched in (True, False):
                n = sum(v["matched"] == matched for v in item["versions"][1:])
                if not n:
                    continue
                badge = page.locator(
                    "#history .status.verified"
                    if matched
                    else "#history .status:not(.verified)"
                )
                assert badge.count() == 1
                badge.focus()
                assert page.locator(
                    "#" + badge.get_attribute("aria-describedby")
                ).is_visible()
            assert item["harness"] in page.locator("#bio").inner_text()
            assert page.locator("#profile a[download]").count() == len(item["versions"])
            assert item["versions"][0]["submitted"] and item["versions"][0]["matched"]
            assert sum(v["submitted"] for v in item["versions"]) == 1
            for i, v in enumerate(item["versions"]):
                file = f"{name}-{v['id']}.zip"
                link = page.locator(f'#profile a[download="{file}"]')
                assert link.get_attribute("download") == file
                path = KIT / "sources" / file
                assert hashlib.sha256(path.read_bytes()).hexdigest() == v["sha256"]
                with ZipFile(path) as z:
                    assert not z.testzip()
                    assert {"Makefile", "include/arena_bot.h", v["main"]}.issubset(
                        z.namelist()
                    )
                    for member in z.namelist():
                        assert member.endswith(
                            (".cpp", ".c", ".h", ".hpp", ".sh", ".map")
                        ) or member in ("LICENSE", "BUILD.txt", "Makefile")
                        assert b"/home/" not in z.read(member)
                    href = link.get_attribute("href")
                    if href.startswith("data:"):
                        content = b64decode(href.split(",", 1)[1])
                    else:
                        content = page.request.get(link.evaluate("a=>a.href")).body()
                    assert content == path.read_bytes()
                    if not i:
                        with page.expect_download() as download:
                            link.click()
                        assert download.value.path().read_bytes() == content
                        page.click("#code summary")
                        page.wait_for_selector("#filename option", state="attached")
                        for fn in page.locator("#filename option").all_text_contents():
                            page.select_option("#filename", fn)
                            assert (
                                page.locator("#source").text_content()
                                == z.read(fn).decode()
                            )
        else:
            assert "contest-kit-v1/crates/" in page.locator(
                "#archives a"
            ).get_attribute("href")
        page.keyboard.press("Escape")
        assert not page.locator("#profile").is_visible()
    assert sum(len(p["versions"]) for p in profiles.values()) == 62


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    errors = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            file = self.path.removeprefix(PREFIX) or "index.html"
            if not self.path.startswith(PREFIX) or file not in assets:
                self.send_error(404)
                return
            data = (SITE / file).read_bytes()
            self.send_response(200)
            self.send_header(
                "Content-Type",
                mimetypes.guess_type(file)[0] or "application/octet-stream",
            )
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    assets = {p.relative_to(SITE).as_posix() for p in SITE.rglob("*") if p.is_file()}
    assert (
        len(
            list(
                csv.DictReader(
                    (KIT / "ratings.csv").read_text(encoding="utf-8-sig").splitlines()
                )
            )
        )
        == 29
    )
    for f in assets:
        path = SITE / f
        assert not path.is_symlink() and path.suffix in {
            ".js",
            ".csv",
            ".svg",
            ".css",
            ".html",
            ".zip",
        }
        if path.suffix != ".zip":
            assert all(
                s not in path.read_text() for s in ("/home/", "runs/", ".tmp/")
            ), f
    with (
        ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server,
        sync_playwright() as p,
    ):
        Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}{PREFIX}"
        browser = p.chromium.launch(
            executable_path="/usr/bin/chromium",
            ignore_default_args=["--hide-scrollbars"],
        )
        page = browser.new_page()
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.set_default_timeout(4500)
        page.goto((SITE / "index.html").as_uri())
        page.wait_for_selector("#rows tr")
        assert page.locator("#rows tr").count() == 11
        assert page.locator("#watch").is_enabled()
        page.goto(url)
        page.wait_for_selector("#rows tr")
        assert page.url == url + "kits/contest-kit-v1/index.html"
        check_page(page)
        check_profiles(page)
        if "--bundle" in sys.argv:
            page.context.set_offline(True)
            server.shutdown()
            page.goto((ROOT / "dist/arena-tank-trouble-contest-kit-v1.html").as_uri())
            check_page(page)
            check_profiles(page)
            with page.expect_download() as dl:
                page.locator(".bottom a[download]").click()
            assert dl.value.path().read_bytes() == (KIT / "ratings.csv").read_bytes()
        assert not errors, errors
        browser.close()
    print(
        "Verified offline loading, project subpath, 189 boards, 100 pairings, 10 unplayed directions, 62 archives and 3 replays."
    )


if __name__ == "__main__":
    main()
