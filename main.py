from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException, TimeoutException
import logging
import os
import time

#for screenshots
if not os.path.exists("screenshots"): 
    os.mkdir("screenshots")

#set up logging configuration 
logging.basicConfig(
    filename="saucedemo_test.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

from selenium.webdriver.chrome.options import Options

chrome_options = Options()
chrome_options.add_argument("--incognito")
chrome_options.add_experimental_option("prefs", {
    "credentials_enable_service": False,
    "profile.password_manager_enabled": False
})


#setup the web driver and related config
service = Service("chromedriver.exe")
driver= webdriver.Chrome(service=service, options=chrome_options)
driver.maximize_window()
wait = WebDriverWait(driver, 15)
BASE_URL = "https://www.saucedemo.com/"


def take_screenshot(name): 
    path = f"screenshots/{name}.png"
    driver.save_screenshot(path)
    logging.info(f"screenshot saved at :{path}")


def report(status, step): 
    if status: 
        logging.info(f"[Pass] {step}")
        print(f"[Pass] {step}")
    else: 
        logging.error(f"[Fail] {step}")
        print(f"[Failed] {step}")
        take_screenshot(step.replace(" ", "_"))

#testcases

def test_login(username, password, expected_success = True): 
    """To test the login feature"""

    driver.get(BASE_URL)
    try: 
        wait.until(EC.presence_of_element_located((By.ID, "user-name"))).send_keys(username)
        driver.find_element(By.ID, "password").send_keys(password)
        driver.find_element(By.ID, "login-button").click()

        if expected_success: 
            wait.until(EC.presence_of_element_located((By.CLASS_NAME, "inventory_list")))
            close_login_banner()  
            report(True, f"Login successful for {username}")

        else: 
            wait.until(EC.presence_of_element_located((By.CLASS_NAME, "error-button")))
            report(True, f"Properly blocked invalid login for {username}")
    except TimeoutException: 
        report(False, f"Login test failed for {username}")

def test_add_to_cart(): 
    """Testing the add to cart functionality"""
    try: 
        close_login_banner()
        time.sleep(2)
        add_buttons = wait.until(
            EC.presence_of_all_elements_located((By.XPATH, "//button[contains(text(), 'Add to cart')]"))
        )
        logging.info(f"{len(add_buttons)} add to cart buttons found on the page.")

        items_to_add = min(2, len(add_buttons))
        for index in range(items_to_add): 
            # Re-find buttons to avoid stale references
            current_buttons = driver.find_elements(By.XPATH, "//button[contains(text(), 'Add to cart')]")
            button = current_buttons[index]  # Use current_buttons instead of add_buttons
            
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", button)
            WebDriverWait(driver, 5).until(EC.element_to_be_clickable(button))
            button.click()
            time.sleep(1)
            logging.info(f"Added item {index + 1} to cart")
        expected_count = str(items_to_add)
        wait.until(
            EC.text_to_be_present_in_element(
                (By.CLASS_NAME, "shopping_cart_badge"), expected_count
            )
        )

        cart_badge = driver.find_element(By.CLASS_NAME, "shopping_cart_badge")
        if cart_badge.text == expected_count:
            report(True, "Add to cart test")
        else:
            report(False, "Cart badge count mismatch after adding items")
    except TimeoutException:
        report(False, "Add to cart test failed (timeout)")
    except Exception as e:
        logging.error(f"Unexpected error in add to cart: {e}")
        report(False, "Add to cart test failed (unexpected error)")



def test_cart_and_checkout(expected_success=True):
    """To test the cart and checkout function"""
    try: 
    
        driver.find_element(By.CLASS_NAME, "shopping_cart_link").click()
        wait.until(EC.presence_of_element_located((By.CLASS_NAME, "cart_item")))
        report(True, "cart page opened")

        driver.find_element(By.ID, "checkout").click()
        wait.until(EC.presence_of_element_located((By.ID, "first-name")))

        if expected_success: 
            driver.find_element(By.ID, "first-name").send_keys("Aayush")
            driver.find_element(By.ID, "last-name").send_keys("Shrestha")
            driver.find_element(By.ID, "postal-code").send_keys("44600")
            driver.find_element(By.ID, "continue").click()

            wait.until(EC.presence_of_element_located((By.CLASS_NAME, "summary_info")))
            report(True, "Checkout information submitted")

            driver.find_element(By.ID, "finish").click()
            wait.until(EC.presence_of_element_located((By.CLASS_NAME, "complete-header")))
            report(True, "Order completed successfully")
            take_screenshot("order_complete")

        else: 
            driver.find_element(By.ID, "continue").click()
            wait.until(EC.presence_of_element_located((By.CLASS_NAME, "error-message-container")))
            report(True, "Properly handled missing checkout information")
    except TimeoutException: 
        report(False, "Cart & Checkout test failed (timeout)")

    except Exception as e: 
        logging.error(str(e))
        report(False, "Cart & Checkout test failed (unexpected error)")


def test_logout(): 
    """To test log out functionality"""
    try:    
        menu_button = wait.until(EC.element_to_be_clickable((By.ID, "react-burger-menu-btn")))
        menu_button.click()
        time.sleep(1) 

        logout_link = wait.until(EC.element_to_be_clickable((By.ID, "logout_sidebar_link")))
        logout_link.click()

        wait.until(EC.presence_of_element_located((By.ID, "login-button")))
        report(True, "Logout successful")
        take_screenshot("logout_success")
    except TimeoutException:
        report(False, "Logout test failed (timeout)")
    except Exception as e: 
        logging.error(str(e))
        report(False, "Logout Test failed(Unexpected err)")

def close_login_banner():
    try:
        # Wait a short time for any banner (error or notification)
        banners = WebDriverWait(driver, 3).until(
            EC.presence_of_all_elements_located((By.CLASS_NAME, "error-message-container"))
        )
        for banner in banners:
            try:
                close_button = banner.find_element(By.CLASS_NAME, "error-button")
                close_button.click()
                logging.info("Site banner closed")
            except Exception as e:
                logging.warning(f"Banner found but could not close: {e}")
    except TimeoutException:
        # No banners appeared, continue
        pass



if __name__ == "__main__":
    try: 
        #try valid login test
        test_login("standard_user", "secret_sauce", expected_success=True)

        #try adding to cart
        test_add_to_cart()

        #try cart checking and checkout
        test_cart_and_checkout(expected_success=True)

        #test logout
        test_logout()

        #check error checking 
        test_login("standard_usr", "secret_sauce", expected_success=False)

    finally: 
        time.sleep(2)
        driver.quit()
        logging.info("Test suite completed")
        print("The testing is completed")
