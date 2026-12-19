"""Capture Phase 1 responsive screenshots and exercise the local Streamlit UI."""
# ruff: noqa: E501 -- embedded browser-side JavaScript is kept together for readability.

from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright

BASE_URL = "http://127.0.0.1:8501"
OUTPUT_DIR = Path(__file__).resolve().parent
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")


def main() -> None:
    errors: list[str] = []
    results: list[str] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=str(CHROME), headless=True, args=["--no-sandbox"]
        )
        page = browser.new_page(viewport={"width": 1375, "height": 1789}, device_scale_factor=1)
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(f"{BASE_URL}/?page=overview&lang=en", wait_until="domcontentloaded")
        page.locator("main.hz-overview").wait_for()
        page.wait_for_timeout(1000)
        assert page.locator(".hz-metric").count() == 3
        assert page.locator("img.hz-meter-svg").count() == 1
        assert "hz-metric-" not in page.locator("main.hz-overview").inner_text()
        assert page.locator("img.hz-waves").evaluate("img => img.complete && img.naturalWidth > 0")
        print("Homepage markup, meter, and waves render", flush=True)
        page.screenshot(path=str(OUTPUT_DIR / "overview-desktop.png"), full_page=True)
        sidebar_pages = page.locator('[data-testid="stSidebarNavItems"] li').count()
        results.append(f"Streamlit auto-discovered sidebar pages: {sidebar_pages}")
        layout = page.evaluate("""() => Object.fromEntries(['.hz-nav-wrap','.hz-nav','.hz-hero'].map(s => {
          const r=document.querySelector(s).getBoundingClientRect(); return [s,{top:Math.round(r.top),height:Math.round(r.height)}]
        }))""")
        results.append(f"Desktop layout boxes: {layout}")
        nav_alignment = page.evaluate("""() => {
          const nav=document.querySelector('.hz-nav').getBoundingClientRect();
          const links=document.querySelector('.hz-nav-links').getBoundingClientRect();
          return Math.round(Math.abs((nav.left+nav.right)/2-(links.left+links.right)/2));
        }""")
        assert nav_alignment <= 2, f"Desktop navigation is off center by {nav_alignment}px"
        results.append(f"Desktop navigation centered (error: {nav_alignment}px)")
        page.keyboard.press("Tab")
        active = page.evaluate("document.activeElement.outerHTML.slice(0,160)")
        results.append(f"Keyboard focus after Tab: {active}")
        page.keyboard.press("Tab")
        skip_focus = page.evaluate("document.activeElement.classList.contains('hz-skip-link')")
        results.append(f"Skip link reachable on second Tab after Streamlit main region: {skip_focus}")
        page.emulate_media(reduced_motion="reduce")
        reduced_duration = page.locator("img.hz-waves").evaluate("e => getComputedStyle(e).animationDuration")
        results.append(f"Reduced-motion wave duration: {reduced_duration}")
        page.emulate_media(reduced_motion="no-preference")
        page.evaluate("document.activeElement.blur()")

        viewports = (
            ("overview-desktop.png", 1375, 1789),
            ("overview-tablet.png", 820, 1180),
            ("overview-mobile.png", 390, 844),
        )
        for filename, width, height in viewports:
            page.set_viewport_size({"width": width, "height": height})
            page.wait_for_timeout(180)
            scroll_style = None
            if width <= 1080:
                scroll_style = page.add_style_tag(
                    content=(
                        'html,body{height:auto!important;min-height:100%;overflow:visible!important}'
                        '.stApp,[data-testid="stAppViewContainer"]{height:auto!important;'
                        'min-height:100vh;overflow:visible!important}'
                        '[data-testid="stMain"]{height:auto!important;min-height:100vh;'
                        'overflow:visible!important}'
                    )
                )
            page.screenshot(path=str(OUTPUT_DIR / filename), full_page=True)
            if scroll_style is not None:
                scroll_style.evaluate("element => element.remove()")
            overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
            assert not overflow, f"Horizontal overflow at {width}px"
            results.append(f"{filename}: {width}x{height}; horizontal overflow={overflow}")

        for width in (320, 375, 390, 430):
            page.set_viewport_size({"width": width, "height": 900})
            page.wait_for_timeout(120)
            report = page.evaluate("""() => {
              const img=document.querySelector('.hz-meter-svg').getBoundingClientRect();
              const display={left:img.left+112/500*img.width,right:img.left+389/500*img.width,
                top:img.top+205/500*img.height,bottom:img.top+277/500*img.height};
              const intersects=(a,b) => a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top;
              const cards=[...document.querySelectorAll('.hz-metric')].map(e=>{
                const r=e.getBoundingClientRect(); return {left:r.left,right:r.right,top:r.top,bottom:r.bottom};
              });
              const labels=[...document.querySelectorAll('.hz-version-label,.hz-latest-label')].map(e=>{
                const r=e.getBoundingClientRect(); return {text:e.textContent.trim(),visible:r.width>0&&r.height>0,
                  insideChart:r.left>=document.querySelector('.hz-chart').getBoundingClientRect().left-1 &&
                    r.right<=document.querySelector('.hz-chart').getBoundingClientRect().right+1};
              });
              const controls=['.hz-nav-cta','.hz-mobile-menu summary','.hz-language a'].flatMap(s=>
                [...document.querySelectorAll(s)].map(e=>{const r=e.getBoundingClientRect();return [r.width,r.height]}));
              return {viewport:innerWidth,overflow:document.documentElement.scrollWidth>innerWidth,
                hiddenDigitWindow:cards.some(card=>intersects(card,display)),labels,controls};
            }""")
            assert not report["overflow"], f"Horizontal overflow at {width}px: {report}"
            assert not report["hiddenDigitWindow"], f"Metric card covers meter digits at {width}px: {report}"
            assert all(label["visible"] and label["insideChart"] for label in report["labels"]), (
                f"Evolution labels are clipped at {width}px: {report}"
            )
            assert all(w >= 22 and h >= 44 for w, h in report["controls"]), (
                f"Mobile control touch targets are too small at {width}px: {report}"
            )
            results.append(
                f"Mobile {width}px: no overflow, digit window clear, chart labels visible, "
                "touch targets >=44px"
            )

        page.set_viewport_size({"width": 820, "height": 1180})
        tablet_separation = page.evaluate("""() => {
          const copy=document.querySelector('.hz-hero-copy').getBoundingClientRect();
          const visual=document.querySelector('.hz-hero-visual').getBoundingClientRect();
          return {gap:Math.round(visual.top-copy.bottom), stacked:visual.top>=copy.bottom};
        }""")
        assert tablet_separation["stacked"], f"Tablet hero content overlaps: {tablet_separation}"
        results.append(f"Tablet hero copy and illustration separated: {tablet_separation}")

        page.set_viewport_size({"width": 1375, "height": 1789})
        assert page.locator(".hz-metric-aqua strong").evaluate(
            "e => getComputedStyle(e).color"
        ) == "rgb(13, 124, 143)"
        assert "latest" in page.locator(".hz-latest-label").inner_text().lower()
        results.append("Official exact-match value uses Ocean Teal; V4 latest label is present")
        page.locator("details.hz-version").nth(2).locator("summary").click()
        page.locator("details.hz-version").nth(2).locator(".hz-version-detail").get_by_text(
            "ResNet18", exact=False
        ).wait_for()
        results.append("Evolution chart: selecting V3 opens its configuration details")
        latest_card = page.locator("details.hz-version").nth(3)
        latest_card.locator("summary").focus()
        page.keyboard.press("Enter")
        latest_card.locator(".hz-version-detail").get_by_text("ResNet18", exact=False).wait_for()
        results.append("Evolution chart details can also be opened from the keyboard")

        page.goto(f"{BASE_URL}/?page=overview&lang=en", wait_until="domcontentloaded")
        page.locator("main.hz-overview").wait_for()
        page.locator('a[aria-label="Français"]').click()
        page.get_by_role("heading", name="Chaque goutte.").wait_for()
        results.append("EN / FR language switch opens the French Overview")

        page.goto(f"{BASE_URL}/?page=overview&lang=en", wait_until="domcontentloaded")
        page.locator("main.hz-overview").wait_for()
        page.locator("details.hz-nav-menu summary").first.click()
        page.locator("details.hz-nav-menu").first.get_by_role("link", name="Vision Lab").click()
        page.locator(".hz-future-page").wait_for()
        page.get_by_text("This module is planned").wait_for()
        results.append("AI Laboratory dropdown opens an explicit Phase 1 placeholder")

        page.goto(f"{BASE_URL}/?page=overview&lang=en", wait_until="domcontentloaded")
        page.locator("main.hz-overview").wait_for()
        page.locator("details.hz-nav-menu").nth(1).locator("summary").click()
        page.locator("details.hz-nav-menu").nth(1).locator('a[href*="research"]').click()
        page.locator(".hz-future-page").wait_for()
        results.append("Discovery dropdown opens its planned Research Center route")

        page.goto(f"{BASE_URL}/?page=overview&lang=en", wait_until="domcontentloaded")
        page.locator("main.hz-overview").wait_for()
        page.locator('a.hz-lab-tile[href*="stress-lab"]').click()
        page.locator(".hz-future-page").wait_for()
        results.append("AI Laboratory tile navigates to its explicit planned page")

        page.goto(f"{BASE_URL}/?page=overview&lang=en", wait_until="domcontentloaded")
        page.locator("main.hz-overview").wait_for()
        page.locator("a.hz-button-secondary").click()
        page.locator(".hz-future-page").wait_for()
        page.get_by_role("heading", name="Reading History").wait_for()
        results.append("Reading History secondary action opens session history")

        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(f"{BASE_URL}/?page=overview&lang=en", wait_until="domcontentloaded")
        page.locator("main.hz-overview").wait_for()
        page.get_by_label("Open navigation").click()
        page.locator('.hz-mobile-dropdown a[href*="wheel-lab"]').click()
        page.locator(".hz-future-page").wait_for()
        results.append("Mobile navigation opens the selected module destination")

        page.goto(f"{BASE_URL}/?page=scan&lang=en", wait_until="domcontentloaded")
        page.get_by_text("Choisir une image", exact=True).wait_for()
        results.append("Existing Smart Scan route renders")

        page.goto(f"{BASE_URL}/?page=overview&lang=en", wait_until="domcontentloaded")
        page.locator("main.hz-overview").wait_for()
        page.locator("a.hz-nav-cta").click()
        page.get_by_text("Choisir une image").wait_for()
        results.append("Smart Scan navigation CTA opens the existing scan route")

        print("\n".join(results))
        print(f"Browser page errors: {errors}")
        browser.close()
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
