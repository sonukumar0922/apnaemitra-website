"""Browser smoke test for generated real preview; never visits source links."""
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path("study-preview-output").resolve()
daily = sorted(root.glob("daily-*.html"))
assert daily, "No daily preview"
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", args=["--no-sandbox"])
    page = browser.new_page()
    page.on("pageerror", lambda error: print(f"Browser error: {error}"))
    page.route("http**/*", lambda route: route.abort())
    for path in daily:
        page.goto(path.as_uri())
        for width in (320, 360, 390, 768, 1366):
            page.set_viewport_size({"width": width, "height": 900})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
            page.screenshot(path=str(root / f"{path.stem}-{width}.png"), full_page=True)
        page.locator("#score").click()
        assert "कृपया" in page.locator("#result").inner_text()
        fields = page.locator("fieldset")
        for field in fields.all():
            answer = field.get_attribute("data-correct")
            field.locator(f'input[value="{answer}"]').check()
        page.locator("#score").click()
        assert f"{fields.count()} / {fields.count()}" in page.locator("#result").inner_text()
        assert page.locator("#answers").get_attribute("open") is not None
        print(f"{path.name}: 5 viewports and score/answer reveal passed")
    browser.close()
