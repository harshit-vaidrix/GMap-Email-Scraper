from playwright.sync_api import sync_playwright
import requests

url = "https://www.google.com/maps/search/coffee+shop/@23.0392571,72.4860928,14z"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto(url)

    # wait for JS to fully load the internal script nonce
    page.wait_for_timeout(8000)

    html = page.content()

    with open("maps_rendered.html", "w", encoding="utf-8") as f:
        f.write(html)

    requests.post("https://n8n.vaidrix.com/webhook-test/f1dd5ab6-2a31-4b69-8b87-130fb235438a", json={"html": html})


    browser.close()

print("Saved fully rendered HTML with script nonce!")
