import threading
import time
import queue

# Try importing Selenium, but don't crash if it's missing (let the user know)
try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.chrome.service import Service
    from webdriver_manager.chrome import ChromeDriverManager
except ImportError:
    webdriver = None

class GameWatcher:
    def __init__(self, update_callback, error_callback=None):
        """
        :param update_callback: Function to call with scraped data: List[Dict] usually.
        :param error_callback: Function to call with error messages (optional).
        """
        self.update_callback = update_callback
        self.error_callback = error_callback
        self.driver = None
        self.running = False
        self.thread = None
        
        # Placeholder for the CSS selector as requested
        self.SCORE_TABLE_SELECTOR = "table.results-table" # User to fill this in
        self.PLAYER_NAME_SELECTOR = "td.player-name"     # Placeholder
        self.SCORE_SELECTOR = "td.score"                 # Placeholder
        
        # Debouncing/State
        self.last_scraped_data = None
        self.is_table_visible = False

    def start_browser(self):
        if not webdriver:
            if self.error_callback:
                self.error_callback("Selenium not installed. Run: pip install selenium webdriver-manager")
            return False

        try:
            # Setup Chrome
            options = webdriver.ChromeOptions()
            options.add_argument("--start-maximized")
            # You might want to remove headless for "watching"
            
            # Auto-install/manage chromedriver
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=options)
            
            self.driver.get("https://openguessr.com") 
            return True
        except Exception as e:
            if self.error_callback:
                self.error_callback(f"Failed to start browser: {e}")
            return False

    def start_monitoring(self):
        if not self.driver:
            if not self.start_browser():
                return

        self.running = True
        self.thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
            self.driver = None

    def _monitor_loop(self):
        while self.running:
            try:
                if not self.driver:
                    break

                # 3. Detect Results
                elements = self.driver.find_elements(By.CSS_SELECTOR, self.SCORE_TABLE_SELECTOR)
                table_found = len(elements) > 0

                if table_found:
                    # Table is here
                    if not self.is_table_visible:
                        # Falling edge (Appeared just now) -> Wait a moment for render?
                        time.sleep(1) 
                        self.is_table_visible = True
                        
                        # 4. Scrape Data
                        data = self._scrape_table(elements[0])
                        
                        # 5. Update State (via callback)
                        if data:
                             # 6. Debouncing logic is partly here: we only scrape when we first detect it
                             # OR we scrape once per "appearance".
                             self.update_callback(data)
                else:
                    # Table is gone (Debounce reset)
                    self.is_table_visible = False

                time.sleep(2) # Check every 2 seconds

            except Exception as e:
                print(f"Monitor Loop Error: {e}")
                time.sleep(5) # Backoff on error

    def _scrape_table(self, table_element):
        """
        Extracts data from the table.
        Returns a list of dicts: [{'name': 'Player1', 'score': 5000}, ...]
        """
        results = []
        try:
            # This logic depends heavily on the actual HTML structure.
            # Assuming standard <tr> with <td>s
            rows = table_element.find_elements(By.TAG_NAME, "tr")
            
            for row in rows[1:]: # Skip header
                # These selectors need to be refined by the user
                # Using placeholders or trying to find by index
                cols = row.find_elements(By.TAG_NAME, "td")
                if len(cols) >= 2:
                    # Heuristic: Name is usually first or second, Score is usually last
                    # We'll use a robust dictionary structure
                    
                    # Try to extract text safely
                    row_text = [c.text for c in cols]
                    
                    # Example placeholders - needs customization
                    player_name = row_text[0] # Assume col 0
                    score_text = row_text[-1] # Assume last col
                    
                    # Clean score (remove 'pts', 'm', 'km')
                    import re
                    score_clean = re.sub(r'[^\d]', '', score_text)
                    
                    if score_clean:
                        results.append({
                            "name": player_name,
                            "score": int(score_clean),
                            "raw": row_text
                        })
                        
            return results
        except Exception as e:
            print(f"Scraping Error: {e}")
            return []
