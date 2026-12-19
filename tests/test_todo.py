import os
import time

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

BASE_URL = os.getenv("BASE_URL", "http://localhost:8081")


@pytest.fixture()
def driver():
    options = Options()
    options.binary_location = "/usr/bin/chromium"
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    drv = webdriver.Chrome(service=Service("/usr/bin/chromedriver"), options=options)
    drv.implicitly_wait(5)
    yield drv
    drv.quit()


def add_item(drv, text):
    drv.find_element(By.ID, "todo-input").send_keys(text)
    drv.find_element(By.ID, "add-btn").click()
    WebDriverWait(drv, 10).until(
        EC.text_to_be_present_in_element((By.ID, "todo-list"), text)
    )


def test_page_title(driver):
    driver.get(BASE_URL)
    assert driver.title == "Todo App"


def test_add_item_and_view_list(driver):
    driver.get(BASE_URL)
    item = "selenium-" + str(int(time.time()))
    add_item(driver, item)
    items = [li.text for li in driver.find_elements(By.CSS_SELECTOR, "#todo-list li")]
    assert any(item in text for text in items)


def test_delete_item(driver):
    driver.get(BASE_URL)
    item = "delete-" + str(int(time.time()))
    add_item(driver, item)
    row = driver.find_element(By.XPATH, "//li[contains(., '%s')]" % item)
    row.find_element(By.TAG_NAME, "button").click()
    WebDriverWait(driver, 10).until(
        EC.invisibility_of_element_located((By.XPATH, "//li[contains(., '%s')]" % item))
    )
