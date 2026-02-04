"""
Instagram Poster Module
Posts images with captions to Instagram using Selenium
"""

import os
import time
import platform
import subprocess
import json
import pickle
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service


class InstagramPoster:
    """Client for posting to Instagram using Selenium"""
    
    def __init__(self, username, password, headless=True, processed_posts_file=None):
        """
        Initialize Instagram poster with Selenium
        
        Args:
            username: Instagram username
            password: Instagram password
            headless: Whether to run browser in headless mode
            processed_posts_file: Path to file tracking processed posts
        """
        self.username = username
        self.password = password
        self.headless = headless
        self.driver = None
        self.is_logged_in = False
        self.processed_posts_file = processed_posts_file
        # Set up cookie file path in the same directory as this script
        self.cookies_dir = Path(os.path.dirname(os.path.abspath(__file__))) / "cookies"
        self.cookies_dir.mkdir(exist_ok=True)
        self.cookies_file = self.cookies_dir / f"{username}_cookies.pkl"
        
    def _init_driver(self):
        """Initialize Chrome webdriver"""
        chrome_options = Options()
        
        if self.headless:
            chrome_options.add_argument("--headless")
        
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("--start-maximized")
        
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        
    def _save_cookies(self):
        """Save cookies to file for reuse"""
        try:
            if self.driver is None:
                return False
            
            # Save cookies using pickle (more reliable than JSON for complex objects)
            cookies = self.driver.get_cookies()
            with open(self.cookies_file, 'wb') as f:
                pickle.dump(cookies, f)
            print(f"✓ Cookies saved to {self.cookies_file}")
            return True
        except Exception as e:
            print(f"Warning: Could not save cookies: {e}")
            return False
    
    def _load_cookies(self):
        """Load cookies from file if available"""
        try:
            if not self.cookies_file.exists():
                print(f"No saved cookies found at {self.cookies_file}")
                return False
            
            if self.driver is None:
                self._init_driver()
            
            # Navigate to Instagram first to set the domain
            self.driver.get("https://www.instagram.com/")
            time.sleep(1)
            
            # Load cookies
            with open(self.cookies_file, 'rb') as f:
                cookies = pickle.load(f)
            
            for cookie in cookies:
                try:
                    # Remove domain cookie settings that might cause issues
                    if 'domain' in cookie:
                        cookie_domain = cookie['domain']
                        # Only add cookies for instagram.com
                        if 'instagram.com' not in cookie_domain and 'instagram' not in cookie_domain:
                            continue
                    
                    # Add cookie to driver
                    self.driver.add_cookie(cookie)
                except Exception as e:
                    print(f"Warning: Could not add cookie {cookie.get('name', 'unknown')}: {e}")
                    continue
            
            print(f"✓ Loaded {len(cookies)} cookies from {self.cookies_file}")
            return True
        except Exception as e:
            print(f"Warning: Could not load cookies: {e}")
            return False
    
    def _verify_login_with_cookies(self):
        """Verify that cookies are still valid by checking if we're logged in"""
        try:
            if self.driver is None:
                return False
            
            # Navigate to Instagram
            self.driver.get("https://www.instagram.com/")
            time.sleep(3)
            
            # Check if we're on the login page
            current_url = self.driver.current_url
            if "accounts/login" in current_url or "login" in current_url:
                print("Cookies are no longer valid - need to login again")
                return False
            
            # Additional check: look for user profile icon or feed elements
            try:
                # Try to find profile icon or feed elements that only appear when logged in
                WebDriverWait(self.driver, 5).until(
                    EC.presence_of_element_located((By.XPATH, "//a[contains(@href, '/')]"))
                )
                print("✓ Cookie validation successful - already logged in!")
                self.is_logged_in = True
                return True
            except:
                print("Cookies are not valid - need to login again")
                return False
                
        except Exception as e:
            print(f"Error verifying cookies: {e}")
            return False
        
    
    def login(self, max_retries=3):
        """
        Login to Instagram using Selenium
        First tries to use saved cookies, then falls back to username/password
        
        Args:
            max_retries: Maximum number of login attempts
            
        Returns:
            True if login successful, False otherwise
        """
        # First, try to use saved cookies
        print("\n========== LOGIN ATTEMPT ==========")
        print("Attempting to use saved cookies...")
        
        if self._load_cookies():
            if self._verify_login_with_cookies():
                return True
            else:
                print("Cookies are invalid, will perform fresh login...")
                if self.driver:
                    self.driver.quit()
                    self.driver = None
        
        # If cookies don't work, do fresh login with username/password
        print("\nPerforming fresh login with username and password...")
        
        for attempt in range(max_retries):
            try:
                if self.driver is None:
                    self._init_driver()
                
                if attempt > 0:
                    wait_time = min(60, (2 ** attempt) * 10)
                    print(f"Retry attempt {attempt + 1}/{max_retries}, waiting {wait_time} seconds...")
                    time.sleep(wait_time)
                else:
                    print("Starting fresh login...")
                
                print("Navigating to Instagram...")
                self.driver.get("https://www.instagram.com/accounts/login/")
                
                # Wait for username input field
                print("Waiting for login form...")
                username_input = WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.NAME, "username"))
                )
                
                # Enter credentials
                print("Entering credentials...")
                username_input.clear()
                username_input.send_keys(self.username)
                
                password_input = self.driver.find_element(By.NAME, "password")
                password_input.clear()
                password_input.send_keys(self.password)
                
                # Click login button - try multiple selectors
                print("Clicking login button...")
                try:
                    # Try multiple selector variations
                    login_button = None
                    selectors = [
                        (By.XPATH, "//button[@type='submit']"),
                        (By.CSS_SELECTOR, "button[type='submit']"),
                        (By.XPATH, "//button[contains(., 'Log')]"),
                        (By.XPATH, "//button[contains(., '登录')]"),
                    ]
                    
                    for by, selector in selectors:
                        try:
                            login_button = WebDriverWait(self.driver, 3).until(
                                EC.element_to_be_clickable((by, selector))
                            )
                            if login_button:
                                print(f"Found login button with selector: {selector}")
                                break
                        except:
                            continue
                    
                    if login_button is None:
                        raise Exception("Could not find login button")
                    
                    login_button.click()
                except Exception as e:
                    print(f"Error finding login button: {e}, trying to submit password field...")
                    password_input.submit()
                
                # Wait for navigation or security challenge
                print("Waiting for authentication...")
                time.sleep(5)
                
                current_url = self.driver.current_url
                print(f"Current URL after login attempt: {current_url}")
                
                # Check if we hit a security/checkpoint page
                if "checkpoint" in current_url or "challenge" in current_url:
                    print("Instagram security challenge detected. Please complete it in the browser if needed.")
                    print("Waiting for you to complete the challenge...")
                    # Wait up to 30 seconds for user to complete challenge
                    for i in range(30):
                        time.sleep(1)
                        if "checkpoint" not in self.driver.current_url and "challenge" not in self.driver.current_url:
                            print("Challenge completed!")
                            break
                
                # Check if still on login page
                if "accounts/login" in self.driver.current_url:
                    # Try waiting a bit longer for any redirects
                    time.sleep(1)
                    current_url = self.driver.current_url
                    if "accounts/login" in current_url:
                        raise Exception("Still on login page - login failed")
                
                print("Login successful!")
                self.is_logged_in = True
                
                # Save cookies for next time
                self._save_cookies()
                
                return True
                
            except Exception as e:
                print(f"Error during login (attempt {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    if self.driver:
                        self.driver.quit()
                        self.driver = None
                    continue
                else:
                    if self.driver:
                        self.driver.quit()
                        self.driver = None
                    return False
    
    def post_photo(self, image_path, caption=""):
        """
        Post a photo to Instagram using Selenium
        Opens the Instagram create dialog and waits for manual completion
        
        Args:
            image_path: Path to the image file
            caption: Caption text for the post
            
        Returns:
            True if post successful, False otherwise
        """
        if not os.path.exists(image_path):
            print(f"Error: Image file not found: {image_path}")
            return False
        
        if not self.is_logged_in:
            print("Not logged in. Please login first.")
            return False
        
        try:
            print(f"\n========== MANUAL POST REQUIRED ==========")
            print(f"Image to post: {image_path}")
            if caption:
                print(f"Caption: {caption}")
            print(f"==========================================\n")
            
            # First navigate to home to see the sidebar
            print("Navigating to Instagram home...")
            self.driver.get("https://www.instagram.com/")
            
            # Wait for sidebar to load
            time.sleep(1)
            
            # Click the Create button in sidebar
            print("Looking for Create button in sidebar...")
            create_button = None
            
            # Try to find the create button by SVG title "新帖子" (New Post)
            selectors = [
                (By.XPATH, "//svg[@aria-label='新帖子']/ancestor::a"),
                (By.XPATH, "//svg[@aria-label='新帖子']/ancestor::button"),
                (By.XPATH, "//a[contains(@href, '#') or not(@href)]//svg[@aria-label='新帖子']/../.."),
                (By.XPATH, "//*[contains(text(), '创建')]"),
            ]
            
            for by, selector in selectors:
                try:
                    create_button = WebDriverWait(self.driver, 5).until(
                        EC.element_to_be_clickable((by, selector))
                    )
                    if create_button:
                        print(f"Found Create button with selector: {selector}")
                        self.driver.execute_script("arguments[0].click();", create_button)
                        break
                except:
                    continue
            
            if not create_button:
                print("Could not find Create button, trying generic approach...")
                # Try to find any clickable element with the create icon
                elements = self.driver.find_elements(By.XPATH, "//*[local-name()='svg'][@aria-label='新帖子']")
                if elements:
                    parent = elements[0].find_element(By.XPATH, "./ancestor::a | ./ancestor::button | ./ancestor::div[@role='button']")
                    self.driver.execute_script("arguments[0].click();", parent)
                    print("Clicked Create button")
                else:
                    raise Exception("Could not find Create button")
            
            print("Waiting for create dialog to appear...")
            time.sleep(0.5)
            
            # Wait for file input to appear in the dialog
            print("Waiting for file upload field...")
            file_input = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='file']"))
            )
            
            # Upload the image
            print(f"Uploading image: {image_path}")
            abs_image_path = os.path.abspath(image_path)
            file_input.send_keys(abs_image_path)
            
            # Wait for image to process and Continue button to appear
            print("Waiting for image to process...")
            time.sleep(0.5)
            
            # Click the Continue (继续) button
            print("Looking for Continue button...")
            continue_button = None
            selectors = [
                (By.XPATH, "//div[contains(@class, '_ac7b') and contains(@class, '_ac7d')]//div[@role='button' and contains(text(), '继续')]"),
                (By.XPATH, "//*[contains(text(), '继续') and @role='button']"),
                (By.XPATH, "//div[@role='button'][contains(text(), '继续')]"),
                (By.XPATH, "//*[contains(text(), '继续')]"),
            ]
            
            for by, selector in selectors:
                try:
                    elements = WebDriverWait(self.driver, 10).until(
                        EC.presence_of_all_elements_located((by, selector))
                    )
                    for elem in elements:
                        elem_text = elem.text.strip() if elem.text else ""
                        if '继续' in elem_text:
                            try:
                                continue_button = elem
                                print(f"Found Continue button with text: '{elem_text}'")
                                self.driver.execute_script("arguments[0].scrollIntoView();", continue_button)
                                time.sleep(0.5)
                                self.driver.execute_script("arguments[0].click();", continue_button)
                                print("Clicked Continue button")
                                time.sleep(1)
                                break
                            except Exception as e:
                                print(f"Error clicking button: {e}")
                                continue
                    
                    if continue_button:
                        break
                except Exception as e:
                    print(f"Selector failed: {selector}, trying next...")
                    continue
            
            if not continue_button:
                print("Continue button not found automatically, you'll need to click it manually")
            
            # Wait for filters screen to load
            print("Waiting for filters screen...")
            time.sleep(0.5)
            
            # Click the Continue button again to skip filters
            print("Looking for Continue button on filters screen...")
            continue_button_2 = None
            selectors = [
                (By.XPATH, "//div[contains(@class, '_ac7b') and contains(@class, '_ac7d')]//div[@role='button' and contains(text(), '继续')]"),
                (By.XPATH, "//*[contains(text(), '继续') and @role='button']"),
                (By.XPATH, "//div[@role='button'][contains(text(), '继续')]"),
                (By.XPATH, "//*[contains(text(), '继续')]"),
            ]
            
            for by, selector in selectors:
                try:
                    elements = WebDriverWait(self.driver, 10).until(
                        EC.presence_of_all_elements_located((by, selector))
                    )
                    for elem in elements:
                        elem_text = elem.text.strip() if elem.text else ""
                        if '继续' in elem_text:
                            try:
                                continue_button_2 = elem
                                print(f"Found Continue button on filters screen with text: '{elem_text}'")
                                self.driver.execute_script("arguments[0].scrollIntoView();", continue_button_2)
                                time.sleep(0.5)
                                self.driver.execute_script("arguments[0].click();", continue_button_2)
                                print("Clicked Continue button on filters screen")
                                time.sleep(1)
                                break
                            except Exception as e:
                                print(f"Error clicking button: {e}")
                                continue
                    
                    if continue_button_2:
                        break
                except Exception as e:
                    print(f"Selector failed: {selector}, trying next...")
                    continue
            
            if not continue_button_2:
                print("Continue button on filters screen not found, you'll need to click it manually")
            
            # Fill in the caption automatically
            if caption:
                print(f"\nFilling in caption: {caption[:50]}...")
                
                # Caption field selectors
                caption_selectors = [
                    (By.XPATH, "//div[@data-lexical-editor='true'][@contenteditable='true']"),
                    (By.XPATH, "//div[@role='textbox'][@contenteditable='true']"),
                    (By.CSS_SELECTOR, "div[data-lexical-editor='true']"),
                ]
                
                caption_filled = False
                for by, selector in caption_selectors:
                    try:
                        # Wait for element to be visible
                        caption_field = WebDriverWait(self.driver, 10).until(
                            EC.visibility_of_element_located((by, selector))
                        )
                        
                        print(f"Found caption field with selector: {selector}")
                        time.sleep(0.5)
                        
                        # Scroll into view
                        self.driver.execute_script("arguments[0].scrollIntoView(true);", caption_field)
                        time.sleep(0.3)
                        
                        # Use JavaScript to inject text directly into the contenteditable element
                        # This method doesn't require mouse focus or system clipboard
                        js_code = """
                        (function() {
                            const container = arguments[0];
                            const text = arguments[1];
                            
                            // Find the contenteditable div
                            let editableDiv = container;
                            if (!editableDiv.hasAttribute('contenteditable')) {
                                editableDiv = container.querySelector('[contenteditable="true"]');
                            }
                            
                            if (!editableDiv) {
                                console.error('Could not find contenteditable element');
                                return false;
                            }
                            
                            // Set up the element
                            editableDiv.focus();
                            
                            // Clear existing content completely
                            editableDiv.innerHTML = '';
                            
                            // Create a text node with the caption
                            const textNode = document.createTextNode(text);
                            editableDiv.appendChild(textNode);
                            
                            // Simulate a complete input sequence
                            const inputEvent = new InputEvent('input', {
                                bubbles: true,
                                cancelable: true,
                                data: text,
                                inputType: 'insertText'
                            });
                            editableDiv.dispatchEvent(inputEvent);
                            
                            // Also dispatch other events that React/Instagram might listen to
                            editableDiv.dispatchEvent(new Event('change', { bubbles: true }));
                            editableDiv.dispatchEvent(new Event('keyup', { bubbles: true }));
                            editableDiv.dispatchEvent(new Event('textInput', { bubbles: true }));
                            editableDiv.dispatchEvent(new Event('compositionend', { bubbles: true }));
                            
                            // Set caret position to end
                            const range = document.createRange();
                            const sel = window.getSelection();
                            range.selectNodeContents(editableDiv);
                            range.collapse(false);
                            sel.removeAllRanges();
                            sel.addRange(range);
                            
                            return true;
                        }).apply(null, arguments);
                        """
                        
                        try:
                            result = self.driver.execute_script(js_code, caption_field, caption)
                            time.sleep(0.5)
                            
                            # Verify the text was set
                            content = self.driver.execute_script(
                                "return arguments[0].textContent;",
                                caption_field
                            )
                            if caption in content:
                                print(f"✓ Caption filled successfully: {caption[:50]}...")
                                caption_filled = True
                                break
                            else:
                                print(f"Caption verification failed, trying next selector...")
                                print(f"Expected: {caption}")
                                print(f"Got: {content}")
                        except Exception as js_error:
                            print(f"JavaScript execution error: {js_error}")
                            print(f"Trying next selector...")
                        
                    except Exception as e:
                        print(f"Selector failed ({selector}): {e}")
                        continue
                
                if not caption_filled:
                    print(f"Warning: Could not fill caption automatically")
                    print(f"Caption text: {caption}")
            
            print(f"\nAutomated steps completed!")
            print(f"Looking for Share button...")
            
            # Click the Share button to publish
            share_button = None
            share_selectors = [
                (By.XPATH, "//div[contains(@class, '_ac7b') and contains(@class, '_ac7d')]//div[@role='button' and contains(text(), '分享')]"),
                (By.XPATH, "//*[contains(text(), '分享') and @role='button']"),
                (By.XPATH, "//div[@role='button'][contains(text(), '分享')]"),
                (By.XPATH, "//*[contains(text(), '分享')]"),
            ]
            
            for by, selector in share_selectors:
                try:
                    elements = WebDriverWait(self.driver, 5).until(
                        EC.presence_of_all_elements_located((by, selector))
                    )
                    for elem in elements:
                        elem_text = elem.text.strip() if elem.text else ""
                        if '分享' in elem_text:
                            try:
                                share_button = elem
                                print(f"Found Share button with text: '{elem_text}'")
                                self.driver.execute_script("arguments[0].scrollIntoView();", share_button)
                                time.sleep(0.3)
                                self.driver.execute_script("arguments[0].click();", share_button)
                                print("Clicked Share button - publishing post...")
                                time.sleep(2)
                                break
                            except Exception as e:
                                print(f"Error clicking Share button: {e}")
                                continue
                    
                    if share_button:
                        break
                except Exception as e:
                    print(f"Selector failed: {selector}, trying next...")
                    continue
            
            if not share_button:
                print("Share button not found automatically, you'll need to click it manually")
            
            print(f"\nWaiting for post to publish (you have 10 seconds)...\n")
            
            # Wait up to 10 seconds for user to complete the post
            try:
                for i in range(10):
                    time.sleep(1)
                    try:
                        current_url = self.driver.current_url
                    except:
                        current_url = ""
                    
                    # Check if we've navigated away from home page (post completed or cancelled)
                    if current_url and ("/p/" in current_url or "/reel/" in current_url):
                        print(f"\nPost completed successfully!")
                        print(f"Post URL: {current_url}")
                        return True
                    
                    # Show countdown
                    remaining = 10 - (i + 1)
                    if remaining > 0:
                        print(f"Waiting... ({remaining} seconds remaining)")
            except KeyboardInterrupt:
                print("\nWaiting cancelled by user - post not completed")
                return False
            
            print("\nPOST-FINISH")
            return False
            
        except Exception as e:
            print(f"Error in post_photo: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def post_with_retry(self, image_path, caption="", max_retries=1):
        """
        Post a photo with retry logic
        
        Args:
            image_path: Path to the image file
            caption: Caption text for the post
            max_retries: Maximum number of retry attempts
            
        Returns:
            True if post successful, False otherwise
        """
        # IMPORTANT: Retrying can cause duplicate posts because the first attempt may
        # succeed on Instagram even if our URL-based detection times out.
        if max_retries and max_retries > 1:
            print("Warning: retry is disabled to prevent duplicate posts (forcing single attempt)")

        try:
            return bool(self.post_photo(image_path, caption))
        except KeyboardInterrupt:
            print("\nPost interrupted by user")
            return False
        except Exception as e:
            print(f"Attempt failed: {e}")
            return False
    
    def close(self, force_quit=False):
        """
        Close the browser
        
        Args:
            force_quit: If True, close the browser. If False, keep it open for reuse.
        """
        if self.driver and force_quit:
            self.driver.quit()
            self.driver = None
