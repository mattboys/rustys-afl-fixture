"""Run with the repository root served on 127.0.0.1:8000 (or set FIXTURE_URL)."""

import os
from playwright.sync_api import sync_playwright

root = os.getenv("FIXTURE_URL", "http://127.0.0.1:8000/")
base = root + "decisions/"
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/chromium")
    t = b.new_page(viewport={"width": 360, "height": 800})
    t.set_default_timeout(6000)
    errors = []
    calls = []
    t.on("pageerror", lambda e: errors.append(str(e)))
    t.on("request", lambda r: calls.append((r.method, r.url)))
    t.context.grant_permissions(["clipboard-read", "clipboard-write"])
    t.add_init_script(
        """Object.defineProperty(navigator,'share',{configurable:true,value:async data=>{window.shared=data.text}})"""
    )
    t.goto(base)
    t.wait_for_selector(".item")
    assert t.locator(".item").count() == 95
    t.fill("#search", "Gather Round byes")
    t.click('[href="./?topic=gather"]')
    t.wait_for_selector("#body")
    assert t.is_disabled("#share")
    t.fill("#body", "First private note <b>test</b>")
    t.fill("#name", "Rusty")
    t.reload()
    assert t.input_value("#name") == "Rusty"
    assert "First private" in t.input_value("#body")
    t.click("#link")
    t.wait_for_selector("#message:not(:empty)")
    assert t.evaluate("navigator.clipboard.readText()") == base + "?topic=gather"
    t.click("#share")
    shared = t.evaluate("window.shared")
    assert all(
        x in shared
        for x in ["Rusty", "Round 6", "First private", base + "?topic=gather"]
    )
    t.goto(base + "?topic=geelong")
    t.fill("#body", "Second note")
    t.click("#drafts")
    assert t.locator(".choice").count() == 2
    assert t.locator(".fact b").count() == 0
    assert t.evaluate("document.documentElement.scrollWidth") == 360
    t.click("#share")
    assert "Second note" in t.evaluate(
        "window.shared"
    ) and "First private" in t.evaluate("window.shared")
    t.uncheck('[value="gather"]')
    t.click("#copy")
    t.wait_for_selector("#message:not(:empty)")
    copied = t.evaluate("navigator.clipboard.readText()")
    assert "Second note" in copied and "First private" not in copied
    t.once("dialog", lambda dialog: dialog.accept())
    t.click("#clear")
    t.wait_for_selector('#drafts:text("Drafts (1)")')
    assert t.locator(".choice").count() == 1
    t.add_init_script("""delete navigator.share;
    Object.defineProperty(navigator,'clipboard',{value:null});
    Object.defineProperty(window,'localStorage',{get(){throw Error('blocked')}})""")
    t.goto(base + "?topic=round-6")
    t.fill("#body", "Offline draft")
    assert "unavailable" in t.inner_text("#saved")
    assert t.locator("#share").count() == 0
    t.click("#copy")
    assert "Offline draft" in t.input_value("#manual textarea")
    assert not errors, errors
    assert all(
        m == "GET" and u.startswith(root) and "private" not in u for m, u in calls
    ), calls
    print(
        "95 topics, local drafts, link privacy, sharing, batch selection, clearing and fallback passed"
    )
    t.route("https://fonts.**", lambda r: r.abort())
    t.goto(root + "#blockers")
    t.wait_for_selector("#solver-gaps .discuss")
    assert t.locator("#solver-gaps .discuss").count() == 12
    t.click('[data-view="rules"]')
    assert t.locator(".rule-row .discuss").count() == 16
    t.click(".decision-nav")
    t.wait_for_selector(".item")
    assert not errors, errors
    print("Dashboard links passed")
