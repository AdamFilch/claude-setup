import os
import sys

from playwright.sync_api import sync_playwright

folder, mode = sys.argv[1], sys.argv[2]
url = "file://" + os.path.abspath(os.path.join(folder, "index.html"))
FIT = """() => {
  const found = new Set(), ph = document.querySelector('#phone')
  const buttons = [...document.querySelectorAll('[data-open]')]
  for (const open of buttons) {
    open.click()
    const at = open.textContent, body = ph.querySelector('.body')
    if (body.scrollWidth > body.clientWidth + 1) found.add(`${at}: ${body.scrollWidth - body.clientWidth}px too wide`)
    for (const e of ph.querySelectorAll('button:not(:disabled),input,select,textarea')) {
      const r = e.getBoundingClientRect()
      if (r.width && (r.width < 43.5 || r.height < 43.5)) found.add(`${at}: small target "${(e.ariaLabel || e.textContent).trim().slice(0, 30)}" ${Math.round(r.width)}x${Math.round(r.height)}`)
    }
    for (const e of ph.querySelectorAll('h1,h2,h3,button'))
      if (e.clientWidth && e.scrollWidth > e.clientWidth + 2) found.add(`${at}: clipped "${e.textContent.trim().slice(0, 30)}"`)
  }
  return [buttons.length, [...found]]
}"""

with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome")
    width = 1280 if mode == "shots" else int(mode)
    page = browser.new_page(viewport={"width": width, "height": 1000})
    problems = []
    page.on("pageerror", lambda e: problems.append(f"script error: {e}"))
    page.goto(url)
    page.evaluate("document.fonts.ready")
    if mode == "shots":
        out = sys.argv[3]
        os.makedirs(out, exist_ok=True)
        page.screenshot(path=f"{out}/top.png")
        groups = page.locator(".grp")
        for i in range(groups.count()):
            groups.nth(i).screenshot(path=f"{out}/group{i}.png")
        print(f"saved {groups.count() + 1} pictures to {out}")
    else:
        extra = page.evaluate("document.documentElement.scrollWidth - innerWidth")
        if extra > 0:
            problems.append(f"page is {extra}px too wide")
        count, found = page.evaluate(FIT)
        problems += found
        if not count:
            problems.append("the board has no screens")
        print(f"{width}px: {count} screens, {len(problems)} problems")
    browser.close()
print("\n".join(problems))
sys.exit(bool(problems))
