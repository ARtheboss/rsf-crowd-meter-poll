import os
import time
import re
from datetime import datetime
from playwright.sync_api import sync_playwright

URL = "https://safe.density.io/#/displays/dsp_956223069054042646?token=shr_o69HxjQ0BYrY2FPD9HxdirhJYcFDCeRolEd744Uj88e"

def extract_percent(page):
    try:
        # Wait for the page to load completely
        page.wait_for_load_state("networkidle", timeout=30000)
        
        # Use your exact selector
        selector = "#root > div > div > div.styles_main__3Ul1n.styles_sidebarOpen__1t7th > div.styles_waitTimeFullnessWrapper__3PRdQ > div > span"
        
        print(f"Looking for element with selector: {selector}")
        span = page.locator(selector)
        span.wait_for(state="visible", timeout=20000)
        
        text = span.inner_text().strip()
        print(f"Found text: '{text}'")
        
        # Extract number from text like "66% Full"
        match = re.search(r"(\d+)", text)
        if match:
            return match.group(1)
        
        raise ValueError(f"Could not parse percent from: '{text}'")
        
    except Exception as e:
        # Take screenshot for debugging
        try:
            page.screenshot(path=f"debug_screenshot_{int(time.time())}.png")
            print("Screenshot saved for debugging")
        except:
            pass
        raise e

def fetch_percent():
    browser = None
    try:
        with sync_playwright() as p:
            # Use chromium instead of firefox for better compatibility
            browser = p.chromium.launch(
                headless=True,
                args=['--no-sandbox', '--disable-dev-shm-usage']
            )
            
            context = browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            )
            
            page = context.new_page()
            
            # Set longer timeout and wait for domcontentloaded
            page.goto(URL, wait_until="domcontentloaded", timeout=60000)
            
            # Wait longer for dynamic content to load (the percentage is likely loaded via JavaScript)
            print("Waiting for dynamic content to load...")
            time.sleep(5)
            
            # Also try waiting for network to be idle
            try:
                page.wait_for_load_state("networkidle", timeout=15000)
            except:
                print("Network idle timeout, continuing anyway...")
            
            percent = extract_percent(page)
            
            # Clean shutdown
            context.close()
            browser.close()
            
        return percent
        
    except Exception as e:
        # Ensure browser is closed even if there's an error
        if browser:
            try:
                browser.close()
            except:
                pass
        raise e

def main():
    consecutive_errors = 0
    max_consecutive_errors = 5
    
    while True:
        try:
            percent = fetch_percent()
            timestamp = int(time.time())

            # Folder structure: log/yyyy_mm_dd/HH.txt
            now = datetime.now()
            day_str = now.strftime("%Y_%m_%d")
            hour_str = now.strftime("%H")
            log_dir = os.path.join("log", day_str)
            os.makedirs(log_dir, exist_ok=True)
            log_file = os.path.join(log_dir, f"{hour_str}.txt")

            log_line = f"[{timestamp}]: {percent}\n"
            with open(log_file, "a") as f:
                f.write(log_line)

            print(f"Logged: {log_line.strip()} -> {log_file}")
            consecutive_errors = 0  # Reset error counter on success
            
        except Exception as e:
            consecutive_errors += 1
            print(f"Error ({consecutive_errors}/{max_consecutive_errors}): {e}")
            
            if consecutive_errors >= max_consecutive_errors:
                print(f"Too many consecutive errors ({consecutive_errors}), exiting...")
                break
            
            # Wait longer on errors
            print("Waiting 120 seconds before retry...")
            time.sleep(120)
            continue

        time.sleep(60)

if __name__ == "__main__":
    main()