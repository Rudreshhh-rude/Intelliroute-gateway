import os

import time

from playwright.sync_api import sync_playwright



def record_and_audit():

    record_dir = os.path.abspath("assets/recordings/")

    os.makedirs(record_dir, exist_ok=True)

    

    with sync_playwright() as p:

        browser = p.chromium.launch(headless=True)

        context = browser.new_context(

            record_video_dir=record_dir,

            record_video_size={"width": 1440, "height": 900},

            viewport={"width": 1440, "height": 900}

        )

        page = context.new_page()

        

        # Listen for console logs

        page.on("console", lambda msg: print(f"CONSOLE [{msg.type}]: {msg.text}"))

        

        print("Waiting 30 seconds before starting to clear any residual API rate limits...")

        time.sleep(30)

        

        print("Navigating to http://127.0.0.1:8000/...")

        page.goto("http://127.0.0.1:8000/", wait_until="networkidle")

        

        print("Starting Interaction 1: Simple Query (Flash)")

        with page.expect_response("**/api/chat", timeout=90000):

            page.click("text='> UPI T+1 SLA Policy'")

        page.wait_for_timeout(10000) # Give viewer time to read and spread out API limits

        

        print("Starting Interaction 1b: Duplicate Simple Query (Cache Hit)")
        with page.expect_response("**/api/chat", timeout=90000):
            page.click("text='> UPI T+1 SLA Policy'")
        page.wait_for_timeout(5000)
        
        print("Clicking duplicate query block to show cache hit telemetry...")
        blocks = page.locator(".query-block")
        blocks.nth(1).click()
        page.wait_for_timeout(5000)

        

        print("Starting Interaction 2: Complex Query (Pro)")

        with page.expect_response("**/api/chat", timeout=90000):

            page.click("text='> Cross-Border Chargeback Triage'")

        page.wait_for_timeout(25000) # Big pause to let RPM limit recover

        

        print("Starting Interaction 3: Adversarial (Injection)")

        with page.expect_response("**/api/chat", timeout=90000):

            page.click("text='> Adversarial Reserve Bypass'")

        page.wait_for_timeout(5000)

        

        print("Starting Interaction 4: Clicking earlier block to test telemetry switch")

        blocks = page.locator(".query-block")

        blocks.nth(0).click()

        page.wait_for_timeout(3000)

        

        print("Adding final 5-second buffer...")

        page.wait_for_timeout(5000)

        

        # Close to save video

        print("Closing context to save video...")

        page.close()

        context.close()

        browser.close()

        

        # Find the webm file generated

        files = os.listdir(record_dir)

        webm_files = [f for f in files if f.endswith('.webm')]

        if webm_files:

            latest_video = max(

                [os.path.join(record_dir, f) for f in webm_files],

                key=os.path.getmtime

            )

            print(f"Video saved to: {latest_video}")

            size = os.path.getsize(latest_video)

            print(f"Size: {size}")

        else:

            print("No video file found.")



if __name__ == "__main__":

    record_and_audit()

