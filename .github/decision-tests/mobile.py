from playwright.sync_api import sync_playwright
from urllib.parse import parse_qs, urlsplit
import json

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/chromium")
    root = "http://127.0.0.1:8000/"
    base = root + "decisions/"
    errors = []

    def mobile():
        t = b.new_page(viewport={"width": 360, "height": 800})
        t.set_default_timeout(5000)
        t.on("pageerror", lambda e: errors.append(str(e)))
        t.route("https://fonts.**", lambda r: r.abort())
        return t

    t = mobile()
    t.goto(root)
    t.click(".decision-nav")
    t.wait_for_selector(".item")
    print(t.locator(".item").count(), "topics")
    assert t.locator(".item").count() == 95
    assert t.evaluate("document.documentElement.scrollWidth") == 360
    t.click('[href="./?topic=gather"]')
    assert "Round 6" in t.inner_text("h1")
    assert t.locator("#login input[type=email]").is_visible()
    t.goto(root + "#blockers")
    assert t.locator("#solver-gaps .discuss").count() == 12
    t.click('[data-view="rules"]')
    assert t.locator(".rule-row .discuss").count() == 16
    assert t.evaluate("document.documentElement.scrollWidth") == 360
    print("Public navigation OK")
    history = []
    otp = []

    def handler(route):
        r = route.request
        if r.method == "OPTIONS":
            route.fulfill(
                status=200,
                headers={
                    "Access-Control-Allow-Origin": "*",
                    "Access-Control-Allow-Headers": "*",
                    "Access-Control-Allow-Methods": "POST",
                },
            )
            return
        who = r.headers.get("authorization", "").replace("Bearer ", "")
        data = r.post_data_json
        if "/otp?" in r.url:
            otp.append((data, parse_qs(urlsplit(r.url).query)["redirect_to"][0]))
            response = {}
        elif r.url.endswith("fixture_board"):
            response = {"events": history, "name": who}
        elif r.url.endswith("fixture_recipient"):
            response = "rusty@example.invalid"
        else:
            history.append(
                dict(
                    topic=data["p_topic"],
                    action=data["p_action"],
                    body=next(
                        e["body"] for e in reversed(history) if e["action"] == "propose"
                    )
                    if data["p_action"] == "agree"
                    else data["p_body"],
                    author=who,
                    id=len(history) + 1,
                    created_at="2026-03-01",
                )
            )
            response = None
        route.fulfill(
            status=200,
            content_type="application/json",
            body=json.dumps(response),
            headers={"Access-Control-Allow-Origin": "*"},
        )

    def member(who):
        t = mobile()
        t.route(
            "**/config.js",
            lambda r: r.fulfill(
                content_type="text/javascript",
                body='export const project="https://mock.supabase.co",publishableKey="sb_publishable_test";',
            ),
        )
        t.route("https://mock.supabase.co/**", handler)
        t.goto(base + "?topic=gather#access_token=" + who)
        t.wait_for_selector("#reply")
        assert "#" not in t.url
        return t

    matt = member("Matt")
    matt.click("#invite")
    matt.get_by_text("Sign-in email requested", exact=False).wait_for()
    assert otp == [
        (
            {"email": "rusty@example.invalid", "create_user": False},
            base + "?topic=gather",
        )
    ]
    matt.select_option("#action", "propose")
    matt.fill("#body", "A <b>change</b>")
    matt.click("#submit")
    matt.wait_for_selector(".decision")
    assert not matt.locator("#agree").count()
    rusty = member("Rusty")
    assert not rusty.locator("#invite").count()
    rusty.fill("#body", "That works")
    rusty.click("#submit")
    rusty.get_by_text("That works").wait_for()
    rusty.click("#agree")
    rusty.get_by_text("Agreed change", exact=True).wait_for()
    matt.reload()
    matt.get_by_text("Agreed change", exact=True).wait_for()
    assert matt.evaluate("document.documentElement.scrollWidth") == 360
    matt.click('nav a[href="./"]')
    matt.context.grant_permissions(["clipboard-read", "clipboard-write"])
    matt.click('[data-copy="agreed"]')
    matt.get_by_text("Copied. Paste", exact=False).wait_for()
    assert "A <b>change</b>" in matt.evaluate("navigator.clipboard.readText()")
    with matt.expect_download() as file:
        matt.click('[data-export="agreed"]')
    data = json.load(open(file.value.path()))
    assert data["items"][0]["events"][0]["body"] == "A <b>change</b>"
    assert len(data["items"]) == 1
    assert not errors, errors
    print("Simulated Matt / Rusty invite, proposal, reply, approval and export OK")
