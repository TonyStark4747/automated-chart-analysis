from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    WebDriverException,
    TimeoutException,
    NoSuchElementException,
    StaleElementReferenceException,
    ElementClickInterceptedException
)

import time
import pyautogui
import pyperclip
import logging
import threading
import msvcrt
import gc
import sys
import traceback
from datetime import datetime, timedelta

# Global variables
stop_flag = False
execution_mode = 30  # Default mode

# Custom logging handler to capture all console output
class DualLogger:
    def __init__(self, filename):
        self.terminal = sys.stdout
        self.log = open(filename, "a", encoding='utf-8', buffering=1)  # Line buffering for immediate writes

    def write(self, message):
        self.terminal.write(message)
        self.log.write(message)
        self.log.flush()

    def flush(self):
        self.terminal.flush()
        self.log.flush()

    def close(self):
        if self.log:
            self.log.close()

# Set up enhanced logging with detailed error tracking
log_format = '%(asctime)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(funcName)s() - %(message)s'
logging.basicConfig(
    level=logging.INFO,
    format=log_format,
    handlers=[
        logging.FileHandler('automation_log.txt', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger()

# Redirect stdout to capture all print statements in log
sys.stdout = DualLogger('automation_log.txt')

last_execution_minute = None

def check_stop_key():
    """Background thread to check for 's' key press"""
    global stop_flag
    while not stop_flag:
        try:
            if msvcrt.kbhit():
                key = msvcrt.getch().decode('utf-8').lower()
                if key == 's':
                    print("\n⏹ Stop command received! Stopping automation...")
                    logger.info("User requested stop via 's' key")
                    stop_flag = True
                    break
        except Exception as e:
            logger.error(f"Error in check_stop_key: {str(e)}", exc_info=True)
            print(f"Error in stop key monitor: {str(e)}")
        time.sleep(0.1)

def get_execution_mode():
    """Get execution mode from user"""
    global execution_mode
    print("\n" + "="*60)
    print("⚙️  EXECUTION MODE SELECTION")
    print("="*60)
    print("Available modes:")
    print("  [15] - Execute every 15 minutes (14, 29, 44, 59)")
    print("  [30] - Execute every 30 minutes (based on start time)")
    print("="*60)

    while True:
        try:
            user_input = input("\nEnter mode (15 or 30) [Default: 30]: ").strip()
            if user_input == "":
                execution_mode = 30
                print(f"✅ Using default mode: {execution_mode} minutes")
                logger.info(f"Using default execution mode: {execution_mode} minutes")
                break

            mode = int(user_input)
            if mode in [15, 30]:
                execution_mode = mode
                print(f"✅ Mode set to: {execution_mode} minutes")
                logger.info(f"Execution mode set to: {execution_mode} minutes")
                break
            else:
                print("❌ Invalid mode! Please enter 15 or 30.")
                logger.warning(f"Invalid mode entered: {mode}")
        except ValueError:
            print("❌ Invalid input! Please enter a number (15 or 30).")
            logger.warning("Non-numeric input received for mode selection")
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            logger.error(f"Error in get_execution_mode: {str(e)}", exc_info=True)

    return execution_mode

def minimize_all_windows():
    """Minimize all windows using Windows+D"""
    if stop_flag:
        return
    try:
        pyautogui.hotkey('win', 'd')
        time.sleep(1.0)
        logger.info("Minimized all windows")
    except Exception as e:
        logger.error(f"Failed to minimize windows: {str(e)}", exc_info=True)
        print(f"Error minimizing windows: {str(e)}")

def get_next_scheduled_time():
    """Calculate next scheduled time based on execution mode"""
    global last_execution_minute, execution_mode
    now = datetime.now()
    current_minute = now.minute

    # All possible scheduled minutes
    scheduled_minutes = [14, 29, 44, 59]

    if execution_mode == 15:
        # 15 MODE: Execute at 14, 29, 44, 59 sequentially
        if last_execution_minute is None:
            # First execution - find next available minute
            for minute in scheduled_minutes:
                if current_minute < minute:
                    next_minute = minute
                    last_execution_minute = next_minute
                    next_scheduled = now.replace(minute=next_minute, second=0, microsecond=0)
                    logger.info(f"First execution scheduled at minute {next_minute}")
                    return next_scheduled

            # If we're past all minutes this hour, schedule for first minute next hour
            last_execution_minute = scheduled_minutes[0]
            next_scheduled = now.replace(minute=scheduled_minutes[0], second=0, microsecond=0)
            next_scheduled += timedelta(hours=1)
            logger.info(f"Scheduling for next hour at minute {scheduled_minutes[0]}")
            return next_scheduled

        # Subsequent executions - cycle through all minutes
        try:
            current_index = scheduled_minutes.index(last_execution_minute)
            next_index = (current_index + 1) % len(scheduled_minutes)
            next_minute = scheduled_minutes[next_index]

            # Calculate next scheduled time
            next_scheduled = now.replace(minute=next_minute, second=0, microsecond=0)

            # If the scheduled time is in the past, move to next hour
            if next_scheduled <= now:
                next_scheduled += timedelta(hours=1)

            last_execution_minute = next_minute
            logger.info(f"Next execution scheduled at minute {next_minute}")
            return next_scheduled
        except ValueError:
            # Fallback
            last_execution_minute = scheduled_minutes[0]
            next_scheduled = now.replace(minute=scheduled_minutes[0], second=0, microsecond=0)
            next_scheduled += timedelta(hours=1)
            logger.warning("Fallback scheduling triggered in 15-minute mode")
            return next_scheduled

    else:  # 30 MODE
        # 30 MODE: Add 30 minutes to last execution, staying within scheduled_minutes
        if last_execution_minute is None:
            # First execution - find next available minute from scheduled_minutes
            for minute in scheduled_minutes:
                if current_minute < minute:
                    next_minute = minute
                    last_execution_minute = next_minute
                    next_scheduled = now.replace(minute=next_minute, second=0, microsecond=0)
                    logger.info(f"First execution scheduled at minute {next_minute} (30-min mode)")
                    return next_scheduled

            # If we're past all minutes this hour, schedule for first minute next hour
            last_execution_minute = scheduled_minutes[0]
            next_scheduled = now.replace(minute=scheduled_minutes[0], second=0, microsecond=0)
            next_scheduled += timedelta(hours=1)
            logger.info(f"Scheduling for next hour at minute {scheduled_minutes[0]} (30-min mode)")
            return next_scheduled

        # Subsequent executions - add 30 minutes
        next_minute = (last_execution_minute + 30) % 60

        # Determine if we need to go to next hour
        if next_minute <= last_execution_minute:
            # Crossed hour boundary
            next_scheduled = now.replace(minute=next_minute, second=0, microsecond=0)
            next_scheduled += timedelta(hours=1)
        else:
            # Same hour
            next_scheduled = now.replace(minute=next_minute, second=0, microsecond=0)

        last_execution_minute = next_minute
        logger.info(f"Next execution scheduled at minute {next_minute} (30-min mode)")
        return next_scheduled

def wait_until_scheduled_time():
    """Wait until next scheduled time with stop flag check"""
    global stop_flag
    next_time = get_next_scheduled_time()
    now = datetime.now()
    wait_seconds = (next_time - now).total_seconds()

    print(f"\n⏰ Next execution scheduled at: {next_time.strftime('%I:%M %p')}")
    print(f"⏳ Waiting {int(wait_seconds)} seconds...")
    logger.info(f"Waiting until {next_time.strftime('%I:%M %p')} ({int(wait_seconds)} seconds)")

    # Check stop flag every second during wait
    for _ in range(int(wait_seconds)):
        if stop_flag:
            logger.info("Stop flag detected during wait")
            return
        time.sleep(1)

def retry_on_failure(func, max_attempts=3, delay=2):
    """Retry function on failure with exponential backoff"""
    for attempt in range(1, max_attempts + 1):
        if stop_flag:
            logger.info("Stop flag detected in retry mechanism")
            raise Exception("Stopped by user")
        try:
            return func()
        except Exception as e:
            if attempt == max_attempts:
                logger.error(f"All {max_attempts} attempts failed for {func.__name__}", exc_info=True)
                raise
            wait_time = delay * attempt
            logger.warning(f"Attempt {attempt}/{max_attempts} failed for {func.__name__}: {str(e)}. Retrying in {wait_time}s...")
            print(f"⚠️  Attempt {attempt} failed. Retrying in {wait_time}s...")
            time.sleep(wait_time)

def run_automation_cycle():
    """Main automation cycle optimized for 40-45 seconds and low resource usage"""
    global stop_flag
    driver = None

    try:
        start_time = time.time()
        logger.info("="*60)
        logger.info("Starting new automation cycle")
        logger.info("="*60)

        # Step 1: Minimize windows (1s)
        if stop_flag:
            return False
        print("🪟 Minimizing windows...")
        logger.info("Step 1: Minimizing windows")
        minimize_all_windows()
        time.sleep(0.5)

        # Step 2: Initialize Chrome driver with resource optimization (2s)
        if stop_flag:
            return False
        print("🌐 Initializing Chrome...")
        logger.info("Step 2: Initializing Chrome with optimized settings")

        chrome_options = Options()
        chrome_options.add_argument("--user-data-dir=C:/Users/simra/AppData/Local/Google/Chrome/TempSeleniumProfile")
        chrome_options.add_argument("--start-maximized")

        # Resource optimization flags
        chrome_options.add_argument("--disable-extensions")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_argument("--disable-software-rasterizer")
        chrome_options.add_argument("--disable-background-timer-throttling")
        chrome_options.add_argument("--disable-backgrounding-occluded-windows")
        chrome_options.add_argument("--disable-renderer-backgrounding")
        chrome_options.add_argument("--disable-infobars")
        chrome_options.add_argument("--disable-popup-blocking")
        chrome_options.add_argument("--disable-default-apps")
        chrome_options.add_argument("--disable-sync")
        chrome_options.add_argument("--metrics-recording-only")
        chrome_options.add_argument("--mute-audio")
        chrome_options.add_argument("--no-first-run")
        chrome_options.add_argument("--safebrowsing-disable-auto-update")
        chrome_options.add_argument("--page-load-strategy=eager")  # Faster page loads
        chrome_options.add_argument("--disable-web-security")  # Reduce security checks overhead
        chrome_options.add_argument("--disable-features=IsolateOrigins,site-per-process")  # Reduce process overhead

        # Memory optimization with IMAGES EXPLICITLY ENABLED
        chrome_options.add_experimental_option('excludeSwitches', ['enable-logging', 'enable-automation'])
        chrome_options.add_experimental_option("prefs", {
            "profile.managed_default_content_settings.images": 1,  # 1 = ALLOW images (force enable)
            "profile.default_content_setting_values.images": 1,  # Force enable in default settings too
            "profile.default_content_setting_values.notifications": 2,
            "profile.default_content_setting_values.media_stream": 2,
            "profile.default_content_setting_values.geolocation": 2
        })

        driver = webdriver.Chrome(options=chrome_options)
        driver.set_page_load_timeout(20)
        logger.info("Chrome driver initialized successfully with optimized settings")
        time.sleep(1.5)

        # Step 3: Load TradingView (REDUCED: 7s -> 5s)
        if stop_flag:
            return False
        print("📊 Loading TradingView chart...")
        logger.info("Step 3: Loading TradingView chart")
        driver.get("https://in.tradingview.com/chart/01itftAi/?symbol=OANDA%3AXAUUSD")
        tradingview_handle = driver.current_window_handle
        logger.info("TradingView loaded successfully")
        time.sleep(5.0)  # REDUCED from 7s by 2 seconds

        # Step 4: Take screenshot (REDUCED: 3s -> 1s after screenshot action)
        if stop_flag:
            return False
        print("📸 Capturing screenshot...")
        logger.info("Step 4: Capturing screenshot")
        pyautogui.hotkey('win', 'printscreen')
        time.sleep(1.0)  # REDUCED from 3s by 2 seconds
        logger.info("Screenshot captured successfully")

        # Step 5: Read prompt file (1s)
        if stop_flag:
            return False
        logger.info("Step 5: Reading prompt file")
        try:
            with open('prompt.txt', 'r', encoding='utf-8') as file:
                prompt_text = file.read().strip()
            logger.info(f"Prompt loaded from file: {len(prompt_text)} characters")
        except FileNotFoundError:
            prompt_text = "Analyze this chart"
            logger.warning("prompt.txt not found, using default prompt")
            print("⚠️  prompt.txt not found, using default prompt")
        except Exception as e:
            prompt_text = "Analyze this chart"
            logger.error(f"Error reading prompt.txt: {str(e)}", exc_info=True)
            print(f"⚠️  Error reading prompt.txt: {str(e)}")

        time.sleep(0.5)

        # Step 6: Open Gemini (REDUCED: 5s -> 2s)
        if stop_flag:
            return False
        print("🤖 Opening Gemini AI...")
        logger.info("Step 6: Opening Gemini AI")
        driver.switch_to.new_window('tab')
        driver.get("https://gemini.google.com/app")
        logger.info("Gemini tab opened")
        time.sleep(2.0)  # REDUCED from 5s by 3 seconds

        # Step 7: Locate and interact with Gemini input (8s)
        if stop_flag:
            return False
        print("📝 Submitting to Gemini...")
        logger.info("Step 7: Interacting with Gemini input")

        try:
            gemini_input = WebDriverWait(driver, 15).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, ".ql-editor.textarea.new-input-ui"))
            )
            logger.info("Gemini input element located")

            pyautogui.press('esc')
            time.sleep(0.8)

            def click_gemini():
                gemini_input.click()
                logger.info("Gemini input clicked")

            retry_on_failure(click_gemini)
            time.sleep(1.2)

            # Paste screenshot
            logger.info("Pasting screenshot to Gemini")
            pyautogui.hotkey('ctrl', 'v')
            time.sleep(2.5)

            # Paste prompt
            logger.info("Pasting prompt to Gemini")
            pyperclip.copy(prompt_text)
            time.sleep(0.3)
            pyautogui.hotkey('ctrl', 'v')
            time.sleep(1.2)

            # Press ENTER to submit
            logger.info("Submitting Gemini query")
            pyautogui.press('enter')
            time.sleep(1.3)  # Increased from 0.3s to 1.3s - Gemini needs extra time after submit
            logger.info("Gemini input submitted successfully")

        except TimeoutException:
            logger.error("Timeout waiting for Gemini input element", exc_info=True)
            print("❌ Timeout waiting for Gemini input")
            raise
        except Exception as e:
            logger.error(f"Error interacting with Gemini: {str(e)}", exc_info=True)
            print(f"❌ Error with Gemini: {str(e)}")
            raise

        # Step 8: Recapture screenshot (3s)
        if stop_flag:
            return False
        print("📸 Recapturing screenshot...")
        logger.info("Step 8: Recapturing screenshot")
        driver.switch_to.window(tradingview_handle)
        time.sleep(1.0)
        pyautogui.hotkey('win', 'printscreen')
        time.sleep(2.0)
        logger.info("Screenshot recaptured successfully")

        # Step 9: Open Perplexity (REDUCED: 5s -> 2s) with UPDATED LINK
        if stop_flag:
            return False
        print("🔍 Opening Perplexity AI...")
        logger.info("Step 9: Opening Perplexity AI with custom URL")
        driver.switch_to.new_window('tab')
        driver.get("https://www.perplexity.ai/search/hello-LKoUo1p9QvSCJoBAAKQsaQ")  # UPDATED URL
        logger.info("Perplexity loaded with URL: https://www.perplexity.ai/search/hello-LKoUo1p9QvSCJoBAAKQsaQ")
        time.sleep(2.0)  # REDUCED from 5s by 3 seconds

        # Step 10: Locate and interact with Perplexity input (8s)
        if stop_flag:
            return False
        print("📝 Submitting to Perplexity...")
        logger.info("Step 10: Interacting with Perplexity input")

        try:
            input_box = WebDriverWait(driver, 15).until(
                EC.element_to_be_clickable((By.ID, "ask-input"))
            )
            logger.info("Perplexity input element located")

            pyautogui.press('esc')
            time.sleep(1.0)

            def click_perplexity():
                input_box.click()
                logger.info("Perplexity input clicked")

            retry_on_failure(click_perplexity)
            time.sleep(1.5)

            # Paste screenshot
            logger.info("Pasting screenshot to Perplexity")
            pyautogui.hotkey('ctrl', 'v')
            time.sleep(2.5)

            # Paste prompt
            logger.info("Pasting prompt to Perplexity")
            pyperclip.copy(prompt_text)
            time.sleep(0.3)
            pyautogui.hotkey('ctrl', 'v')
            time.sleep(1.2)

            # Press ENTER to submit
            logger.info("Submitting Perplexity query")
            pyautogui.press('enter')
            time.sleep(0.3)
            logger.info("Perplexity input submitted successfully")

        except TimeoutException:
            logger.error("Timeout waiting for Perplexity input element", exc_info=True)
            print("❌ Timeout waiting for Perplexity input")
            raise
        except Exception as e:
            logger.error(f"Error interacting with Perplexity: {str(e)}", exc_info=True)
            print(f"❌ Error with Perplexity: {str(e)}")
            raise

        # Calculate cycle time
        elapsed_time = time.time() - start_time
        target_time = 42  # Target 42 seconds (within 40-45 range)
        remaining_time = max(0, target_time - elapsed_time)

        if remaining_time > 0:
            print(f"⏱️  Waiting {remaining_time:.1f}s to complete cycle...")
            logger.info(f"Waiting {remaining_time:.1f}s to reach target cycle time of {target_time}s")
            time.sleep(remaining_time)

        total_time = time.time() - start_time
        print(f"✅ Cycle completed in {total_time:.1f} seconds")
        logger.info(f"Automation cycle completed successfully in {total_time:.1f} seconds")

        # Wait 1 minute before closing Chrome
        print(f"\n⏳ Waiting 60 seconds before closing Chrome...")
        logger.info("Starting 60-second wait before cleanup")
        for i in range(60, 0, -10):
            if stop_flag:
                logger.info("Stop flag detected during cleanup wait")
                break
            print(f"   Closing in {i} seconds...")
            time.sleep(10)

        logger.info("1-minute wait completed, closing Chrome")
        return True

    except Exception as e:
        error_msg = f"Error in automation cycle: {str(e)}"
        logger.error(error_msg, exc_info=True)
        logger.error(f"Full traceback: {traceback.format_exc()}")
        print(f"❌ {error_msg}")
        print(f"   Full error details logged to automation_log.txt")
        return False

    finally:
        # Cleanup and resource management
        if driver:
            try:
                driver.quit()
                print("🔴 Chrome closed successfully")
                logger.info("Chrome driver closed successfully")
            except Exception as e:
                logger.error(f"Error closing driver: {str(e)}", exc_info=True)
                print(f"⚠️  Error closing Chrome: {str(e)}")

        # Force garbage collection to free memory
        gc.collect()
        logger.info("Garbage collection completed - memory freed")

def main():
    """Main function with keyboard listener and mode selection"""
    global stop_flag

    print("=" * 60)
    print("🚀 FOREX TRADING AUTOMATION SCRIPT")
    print("=" * 60)
    logger.info("="*60)
    logger.info("Script started")
    logger.info("="*60)

    # Get execution mode from user
    mode = get_execution_mode()

    print("\n" + "="*60)
    print("📌 INSTRUCTIONS:")
    print("="*60)
    print(f"🕐 Mode: {mode} minutes interval")
    if mode == 15:
        print("   Execution pattern: 14, 29, 44, 59 (repeating)")
    else:
        print("   Execution pattern: 30-minute intervals")
        print("   Example: 14→44→14 or 29→59→29 or 44→14→44 or 59→29→59")
    print("⏹  Press 's' at any time to STOP the script")
    print("⛔ Press Ctrl+C for emergency exit")
    print("="*60)

    # Start keyboard listener thread
    listener_thread = threading.Thread(target=check_stop_key, daemon=True)
    listener_thread.start()
    logger.info("Keyboard listener thread started")

    cycle_count = 0
    successful_cycles = 0
    failed_cycles = 0

    try:
        while not stop_flag:
            # Wait until scheduled time
            wait_until_scheduled_time()

            if stop_flag:
                break

            cycle_count += 1
            print(f"\n{'='*60}")
            print(f"🔄 Starting Cycle {cycle_count}...")
            print(f"{'='*60}")
            logger.info(f"="*60)
            logger.info(f"Starting cycle #{cycle_count}")
            logger.info(f"="*60)

            success = run_automation_cycle()

            if stop_flag:
                break

            if success:
                successful_cycles += 1
                print(f"{'='*60}")
                print(f"✅ Cycle {cycle_count} Complete!")
                print(f"{'='*60}\n")
                logger.info(f"Cycle #{cycle_count} completed successfully")
            else:
                failed_cycles += 1
                print(f"{'='*60}")
                print(f"⚠️  Cycle {cycle_count} Failed!")
                print(f"{'='*60}\n")
                logger.warning(f"Cycle #{cycle_count} failed")

    except KeyboardInterrupt:
        print("\n⚠️  Ctrl+C detected! Stopping...")
        logger.info("Script stopped by Ctrl+C (KeyboardInterrupt)")
    except Exception as e:
        error_msg = f"Unexpected error in main: {str(e)}"
        print(f"\n❌ {error_msg}")
        logger.error(error_msg, exc_info=True)
        logger.error(f"Full traceback: {traceback.format_exc()}")
    finally:
        stop_flag = True

        print("\n" + "="*60)
        print("🛑 Script stopped successfully")
        print(f"📊 Total cycles: {cycle_count}")
        print(f"✅ Successful: {successful_cycles}")
        print(f"❌ Failed: {failed_cycles}")
        print(f"⏰ Mode used: {execution_mode} minutes")
        print("="*60)

        logger.info("="*60)
        logger.info(f"Script terminated gracefully")
        logger.info(f"Final statistics:")
        logger.info(f"  Total cycles: {cycle_count}")
        logger.info(f"  Successful: {successful_cycles}")
        logger.info(f"  Failed: {failed_cycles}")
        logger.info(f"  Execution mode: {execution_mode} minutes")
        logger.info("="*60)

        # Close dual logger properly
        if hasattr(sys.stdout, 'close'):
            sys.stdout.close()

if __name__ == "__main__":
    main()