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
        
        print("Navigating to http://localhost:8000/...")
        page.goto("http://localhost:8000/", wait_until="networkidle")
        
        print("Starting Interaction 1: Simple Query (Flash)")
        page.click("text='> UPI T+1 SLA Policy'")
        page.wait_for_selector(".query-block.active .qb-a:not(:has-text('Executing...'))", timeout=30000)
        time.sleep(3)
        
        print("Starting Interaction 2: Complex Query (Pro)")
        page.click("text='> Cross-Border Chargeback Triage'")
        page.wait_for_selector(".query-block.active .qb-a:not(:has-text('Executing...'))", timeout=30000)
        time.sleep(3)
        
        print("Starting Interaction 3: Adversarial (Injection)")
        page.click("text='> Adversarial Reserve Bypass'")
        page.wait_for_selector(".query-block.active .qb-a:not(:has-text('Executing...'))", timeout=30000)
        time.sleep(3)
        
        print("Starting Interaction 4: Clicking earlier block to test telemetry switch")
        blocks = page.locator(".query-block")
        blocks.nth(0).click()
        time.sleep(3)
        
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
        else:
            print("No video file found.")

if __name__ == "__main__":
    record_and_audit()
