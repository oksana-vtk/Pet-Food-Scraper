import random
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException, NoSuchElementException
import time
import pandas as pd
from dotenv import load_dotenv
import os
import logging
import re


# Load environment variables from .env
load_dotenv()


# CONFIG
WEBSITE_NAME = os.getenv("WEBSITE_NAME")
BASE_URL = os.getenv("BASE_URL")
PAGINATION_URL = os.getenv("PAGINATION_URL")
OUTPUT_FILE_ITEM_LIST = os.getenv("OUTPUT_FILE_ITEM_LIST")
OUTPUT_FILE_ALL_INFO = os.getenv("OUTPUT_FILE_ALL_INFO")
OUTPUT_FILE_PARTIAL = os.getenv("OUTPUT_FILE_PARTIAL")
LOG_FILE = os.getenv("LOG_FILE")

PATTERN = os.getenv("PATTERN")
IMAGE_PATTERN = os.getenv("IMAGE_PATTERN")


ITEM_SELECTOR = os.getenv("ITEM_SELECTOR")
SIZE_SELECTOR = os.getenv("SIZE_SELECTOR")
TITLE_SELECTOR = os.getenv("TITLE_SELECTOR")
BRAND_SELECTOR = os.getenv("BRAND_SELECTOR")
FLAVOR_SELECTOR = os.getenv("FLAVOR_SELECTOR")
DESCRIPTION_SELECTOR = os.getenv("DESCRIPTION_SELECTOR")
INGREDIENTS_TAB_SELECTOR = os.getenv("INGREDIENTS_TAB_SELECTOR")
INGREDIENTS_PANEL_SELECTOR = os.getenv("INGREDIENTS_PANEL_SELECTOR")
SIZEFIELDSET_SELECTOR = os.getenv("SIZEFIELDSET_SELECTOR")
SIZELABEL_SELECTOR = os.getenv("SIZELABEL_SELECTOR")
SIZELABEL_ONE_SELECTOR = os.getenv("SIZELABEL_ONE_SELECTOR")
PRICE_SELECTOR = os.getenv("PRICE_SELECTOR")
PRICE_SALE_SELECTOR = os.getenv("PRICE_SALE_SELECTOR")
PRICE_NORMAL_SELECTOR = os.getenv("PRICE_NORMAL_SELECTOR")
SIZE_TEXT_SELECTOR = os.getenv("SIZE_TEXT_SELECTOR")

MAX_SIZE_COLUMNS = 5
PARTIAL_SAVE_EVERY = 5

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/118.0.0.0 Safari/537.36"
}


# Selenium options
def create_driver():

    options = webdriver.ChromeOptions()
    options.add_argument('--headless=new')
    options.add_argument('--disable-gpu')
    options.add_argument('--window-size=1920,1080')
    options.add_argument("--start-maximized")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--no-sandbox")
    options.add_argument("--enable-javascript")

    return webdriver.Chrome(options=options)


# Create a blank line in a log file without timestamp
class BlankLineFormatter(logging.Formatter):
    def format(self, record):
        # If the message is empty or whitespace only, return just a newline (no timestamp)
        if not record.msg.strip():
            return "\n"
        return super().format(record)


# Create logger
def setup_logger():
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)

    # Avoid re-adding handlers if already set
    if not logger.handlers:
        file_handler = logging.FileHandler(LOG_FILE, mode="a", encoding="utf-8")
        stream_handler = logging.StreamHandler()
        formatter = BlankLineFormatter('%(asctime)s - %(levelname)s - %(message)s', datefmt="%Y-%m-%d %H:%M:%S")
        file_handler.setFormatter(formatter)
        stream_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        logger.addHandler(stream_handler)
    return logger


def extract_item_list():

    # Launch logger
    logger = setup_logger()
    logger.info("")
    logger.info(f"URL: {BASE_URL}")

    # Create Chrome webdriver for Selenium
    driver = create_driver()

    max_page = 22
    item_index = 1
    item_links = []
    for page in range(1, max_page + 1):

        if page == 1:
            url = BASE_URL
        else:
            url = PAGINATION_URL.format(page=page)

        # Launch Selenium
        driver.get(url)
        logger.info(f"Page [{page}/{max_page}]: Extracting item links...")

        wait = WebDriverWait(driver, 10)

        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ITEM_SELECTOR)))

        item_elements = driver.find_elements(By.CSS_SELECTOR, ITEM_SELECTOR)

        for elem in item_elements:
            href = elem.get_attribute("href")
            if href:
                item_links.append({"item_index": item_index,
                                   "page": page,
                                   "URL": href})

                item_index += 1

        time.sleep(random.uniform(3, 5))

    logger.info(f"Extracted {len(item_links)} item links")

    df_item_links = pd.DataFrame(item_links)

    df_item_links.to_csv(OUTPUT_FILE_ITEM_LIST, index=False, encoding='utf-8-sig', sep='*')
    logger.info(f"Saved {len(df_item_links)} total records to {OUTPUT_FILE_ITEM_LIST}")

    driver.quit()


def wait_for_size_selected(driver, size_text):
    WebDriverWait(driver, 10).until(
        lambda d: any(
            lbl.text.strip() == size_text and "selected" in lbl.get_attribute("class")
            for lbl in d.find_elements(By.CSS_SELECTOR, SIZE_SELECTOR)
        )
    )


def extract_value(label, text):

    pattern_1 = rf"{label}{PATTERN}"
    value_1 = re.search(pattern_1, text, re.IGNORECASE)
    if value_1:
        return value_1.group(1) + "%"

    label_part = label.split()[-1]
    pattern_2 = rf"{label_part}{PATTERN}"
    value_2 = re.search(pattern_2, text, re.IGNORECASE)
    if value_2:
        return value_2.group(1) + "%"

    return None


def extract_item_info():

    # Launch logger
    logger = setup_logger()
    logger.info("")

    results = []

    # Read all URLs from CSV using pandas
    df_item_list = pd.read_csv(OUTPUT_FILE_ITEM_LIST, sep="*", encoding="utf-8-sig")

    if "URL" not in df_item_list.columns:
        logger.error(f"No 'url' column found in {OUTPUT_FILE_ITEM_LIST}")
        return

    urls = df_item_list["URL"].dropna().tolist()

    logger.info(f"Read file: {OUTPUT_FILE_ITEM_LIST}")
    logger.info(f"Found {len(urls)} product URLs to extract info")

    driver = create_driver()
    wait = WebDriverWait(driver, 10)

    # Parse each event page
    for idx, row in df_item_list.iterrows():


        if idx != 0:
            continue


        item_index = row["item_index"]
        page = row["page"]
        url = row["URL"]

        logger.info(f"Extracting product [{idx + 1}/{len(urls)}] info, url: {url}")

        # Launch Selenium
        driver.get(url)
        logger.info("Start driver...")

        # Check if the product exists or already deleted
        current_url = driver.current_url
        if current_url.rstrip("/") == BASE_URL:
            logger.info("Product deleted - redirected to homepage")

            image_url = title = brand = flavor = "Deleted"
            crude_protein = crude_fat = crude_fiber = moisture = "Deleted"
            ingredients_text = "Deleted"

            price_columns = {}
            for i in range(1, MAX_SIZE_COLUMNS + 1):
                price_columns[f"Size of Bag (Lb) - {i}"] = "Deleted"
                price_columns[f"Price - {i}"] = "Deleted"

            item_info = {
                "item_index": item_index,
                "page": page,
                "URL": url,
                "Image Link": image_url,
                "Name": title,
                "Brand": brand,
                "Flavor": flavor,
                "Protein (%)": crude_protein,
                "Fat (%)": crude_fat,
                "Fiber (%)": crude_fiber,
                "Moisture (%)": moisture,
            }

            # Add size/price columns and Ingredients
            item_info.update(price_columns)
            item_info.update({"Ingredients": ingredients_text})

            results.append(item_info)

            continue

        # Name (title)
        title = None
        retries = 3
        for attempt in range(retries):
            try:
                title = WebDriverWait(driver, 10).until(
                    EC.visibility_of_element_located((By.CSS_SELECTOR, TITLE_SELECTOR))).text

            except StaleElementReferenceException:
                if attempt < retries - 1:
                    continue  # try again
                else:
                    raise

        logger.info(f"Title: {title}")

        # Image url
        img_src = driver.find_element(By.CSS_SELECTOR, "picture img").get_attribute("src")

        # Extract Scene7 image ID
        image_id = re.search(IMAGE_PATTERN, img_src).group(1)

        # Build high-res URL
        image_url = (
            f"https://s7d2.scene7.com/is/image/{WEBSITE_NAME}/{image_id}"
            "?fmt=webp&wid=2800&hei=2800"
        )

        # Brand
        brand = driver.find_element(By.CSS_SELECTOR, BRAND_SELECTOR).text
        logger.info(f"Brand: {brand}")

        # Flavor
        try:
            flavor = driver.find_element(
                By.CSS_SELECTOR, FLAVOR_SELECTOR).text.strip()

            logger.info(f"Flavor: {flavor}")
        except NoSuchElementException:
            flavor = None
            logger.info(f"Flavor: doesn't exist on the website")

        # Description

        # Wait for the description tab
        desc_tab = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, DESCRIPTION_SELECTOR))
        )

        # Get the innerText
        full_text = desc_tab.get_attribute("innerText")

        # 1. All info in the Description Tab
        if "Guaranteed Analysis" in full_text:

            logger.info(f"Variant 1: all info in Description tab")

            # Split into blocks by double line breaks
            blocks = [b.strip() for b in full_text.split("\n\n") if b.strip()]

            data = {}

            for block in blocks:
                if ":" in block:
                    key, value = block.split(":", 1)
                    data[key.strip()] = value.strip()

            #print(data.keys())

            guaranteed_text = data["Guaranteed Analysis"]

            if len(guaranteed_text) == 0:

                crude_protein = extract_value("Crude Protein", full_text)
                crude_fat = extract_value("Crude Fat", full_text)
                crude_fiber = extract_value("Crude Fiber", full_text)
                moisture = extract_value("Moisture", full_text)

                logger.info(f"Crude Protein: {crude_protein}")
                logger.info(f"Crude Fat: {crude_fat}")
                logger.info(f"Crude Fiber: {crude_fiber}")
                logger.info(f"Moisture: {moisture}")

            else:

                crude_protein = extract_value("Crude Protein", guaranteed_text)
                crude_fat = extract_value("Crude Fat", guaranteed_text)
                crude_fiber = extract_value("Crude Fiber", guaranteed_text)
                moisture = extract_value("Moisture", guaranteed_text)

                logger.info(f"Crude Protein: {crude_protein}")
                logger.info(f"Crude Fat: {crude_fat}")
                logger.info(f"Crude Fiber: {crude_fiber}")
                logger.info(f"Moisture: {moisture}")

            if "Ingredients" in full_text:
                ingredients_text = data.get("Ingredients").replace("\n", "")
                logger.info(f"Ingredients: {ingredients_text}")
            else:
                ingredients_text = "None"
                logger.info(f"Ingredients info doesn't exist on a website")

        # 2. Info in Description and Ingredients Tab
        else:
            logger.info(f"Variant 2: info in Description and Ingredients tab")

            # If Ingredients tab exists
            try:
                # Click "Ingredients" tab by visible text
                ingredients_tab = wait.until(
                    EC.element_to_be_clickable((
                        By.XPATH, INGREDIENTS_TAB_SELECTOR
                    ))
                )

                driver.execute_script("arguments[0].click();", ingredients_tab)
                logger.info("Click on Ingredients tab")

                ingredients_panel = wait.until(
                    EC.visibility_of_element_located((
                        By.CSS_SELECTOR, INGREDIENTS_PANEL_SELECTOR
                    ))
                )

                ingredients_full_text = ingredients_panel.get_attribute("innerText")

                if "Guaranteed Analysis" in ingredients_full_text:

                    crude_protein = extract_value("Crude Protein", ingredients_full_text)
                    crude_fat = extract_value("Crude Fat", ingredients_full_text)
                    crude_fiber = extract_value("Crude Fiber", ingredients_full_text)
                    moisture = extract_value("Moisture", ingredients_full_text)

                    logger.info(f"Crude Protein: {crude_protein}")
                    logger.info(f"Crude Fat: {crude_fat}")
                    logger.info(f"Crude Fiber: {crude_fiber}")
                    logger.info(f"Moisture: {moisture}")
                else:
                    crude_protein = crude_fat = crude_fiber = moisture = "None"
                    logger.info(f"Guaranteed Analysis info doesn't exist on a website")

                if "NUTRITIONAL INFORMATION:" in ingredients_full_text:
                    ingredients_full_text = ingredients_full_text.replace("NUTRITIONAL INFORMATION:", "NUTRITIONAL INFORMATION")

                if "Ingredients" in ingredients_full_text and "Ingredients:" not in ingredients_full_text:
                    ingredients_full_text = ingredients_full_text.replace("Ingredients", "Ingredients:")

                # Split into blocks by double line breaks
                blocks = [b.strip() for b in ingredients_full_text.split("\n\n") if b.strip()]

                data = {}
                current_key = None

                for block in blocks:

                    # Case: section header (ends with colon, no value yet)
                    if block.endswith(":"):
                        current_key = block[:-1].strip()
                        data[current_key] = ""

                    # Case: normal key: value
                    elif ":" in block and current_key is None:
                        key, value = block.split(":", 1)
                        data[key.strip()] = value.strip()

                    # Case: continuation of previous section (Guaranteed Analysis)
                    elif current_key:
                        data[current_key] += block + "\n"

                if "Ingredients" in ingredients_full_text:
                    ingredients_text = data.get("Ingredients").replace("\n", "")
                    logger.info(f"Ingredients: {ingredients_text}")
                else:
                    ingredients_text = "None"
                    logger.info(f"Ingredients info doesn't exist on a website")

            # If Ingredient tab doesnt exist
            except:
                logger.info("Ingredients tab doesnt exist — skipping click")
                crude_protein = crude_fat = crude_fiber = moisture = ingredients_text = "None"

                logger.info(f"Crude Protein: {crude_protein}")
                logger.info(f"Crude Fat: {crude_fat}")
                logger.info(f"Crude Fiber: {crude_fiber}")
                logger.info(f"Moisture: {moisture}")
                logger.info(f"Ingredients: {ingredients_text}")


        # Price
        price_results = []

        # Locate size fieldset
        try:
            size_fieldset = wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, SIZEFIELDSET_SELECTOR))
            )

            # Get all size labels (if exist)
            size_labels = size_fieldset.find_elements(By.CSS_SELECTOR, SIZELABEL_SELECTOR)

            #If only 1 size and price variant
            if len(size_labels) == 0:

                size_label = size_fieldset.find_element(By.CSS_SELECTOR, SIZELABEL_ONE_SELECTOR)
                size_text = size_label.text

                price_container = wait.until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, PRICE_SELECTOR))
                )

                try:
                    price = price_container.find_element(
                        By.CSS_SELECTOR, PRICE_SALE_SELECTOR
                    ).text.strip()
                except:
                    price = price_container.find_element(
                        By.CSS_SELECTOR, PRICE_NORMAL_SELECTOR
                    ).text.strip()

                logger.info(f"{size_text} {price}")

                price_results.append({
                    "Size of Bag (Lb)": size_text.replace("Lb", "").replace("LB", "").strip(),
                    "Price": price
                })

            # If more than 1 size and price variant
            else:
                for i in range(len(size_labels)):

                    # Re-fetch elements every loop (DOM changes!)
                    size_fieldset = driver.find_element(By.CSS_SELECTOR, SIZEFIELDSET_SELECTOR)
                    size_labels = size_fieldset.find_elements(By.CSS_SELECTOR, SIZELABEL_SELECTOR)

                    label = size_labels[i]

                    size_text = label.find_element(
                        By.CSS_SELECTOR, SIZE_TEXT_SELECTOR
                    ).text.strip()

                    # Click size
                    driver.execute_script("arguments[0].click();", label)

                    # wait for size selection, NOT price change
                    wait_for_size_selected(driver, size_text)

                    time.sleep(random.uniform(0.5, 1))

                    # wait until price container is stable
                    price_container = wait.until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, PRICE_SELECTOR))
                    )

                    try:
                        price = price_container.find_element(
                            By.CSS_SELECTOR, PRICE_SALE_SELECTOR
                        ).text.strip()
                    except:
                        price = price_container.find_element(
                            By.CSS_SELECTOR, PRICE_NORMAL_SELECTOR
                        ).text.strip()

                    logger.info(f"{size_text} {price}")

                    price_results.append({
                        "Size of Bag (Lb)": size_text.replace("Lb", "").replace("LB", "").strip(),
                        "Price": price
                    })

                    time.sleep(random.uniform(1.5, 2))

        # No Size, but Price exists
        except:

            size_text = "0"
            price_container = wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, PRICE_SELECTOR))
            )

            try:
                price = price_container.find_element(
                    By.CSS_SELECTOR, PRICE_SALE_SELECTOR
                ).text.strip()
            except:
                price = price_container.find_element(
                    By.CSS_SELECTOR, PRICE_NORMAL_SELECTOR
                ).text.strip()

            logger.info(f"Size doesn't exist {price}")

            price_results.append({
                "Size of Bag (Lb)": size_text.replace("Lb", "").replace("LB", "").strip(),
                "Price": price
            })

        # Collect size and price results
        price_columns = {}

        for i in range(1, MAX_SIZE_COLUMNS + 1):
            if i <= len(price_results):
                price_columns[f"Size of Bag (Lb) - {i}"] = price_results[i - 1]["Size of Bag (Lb)"]
                price_columns[f"Price - {i}"] = price_results[i - 1]["Price"]
            else:
                price_columns[f"Size of Bag (Lb) - {i}"] = None
                price_columns[f"Price - {i}"] = None

        item_info = {
            "item_index": item_index,
            "page": page,
            "URL": url,
            "Image Link": image_url,
            "Name": title,
            "Brand": brand,
            "Flavor": flavor,
            "Protein (%)": crude_protein,
            "Fat (%)": crude_fat,
            "Fiber (%)": crude_fiber,
            "Moisture (%)": moisture,
        }

        # Add size/price columns
        item_info.update(price_columns)

        item_info.update({"Ingredients": ingredients_text})

        results.append(item_info)

        # Partial save every 'partial_save_every' items
        if (idx + 1) % PARTIAL_SAVE_EVERY == 0:

            df_partial = pd.DataFrame(results)
            df_partial.to_csv(OUTPUT_FILE_PARTIAL, index=False, encoding="utf-8-sig", sep="*")

            logger.info(f"Saved partial CSV after {idx + 1} items to {OUTPUT_FILE_PARTIAL}")

    df_item_info = pd.DataFrame(results)
    df_item_info.to_csv(OUTPUT_FILE_ALL_INFO, index=False, encoding='utf-8-sig', sep='*', mode="a")

    logger.info(f"Saved {len(df_item_info)} total records to {OUTPUT_FILE_ALL_INFO}")

    driver.quit()


if __name__ == "__main__":

    # extract_item_list()

    extract_item_info()


