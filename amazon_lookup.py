# amazon_lookup.py
# ✅ Production-ready Amazon Lookup using Headless Selenium

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service 
from selenium.webdriver.common.by import By
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import logging
import time
from difflib import SequenceMatcher
import csv
import os
from datetime import datetime
from bs4 import BeautifulSoup  # Added import for BeautifulSoup
from helpers.bsr_extraction import extract_bsr_from_amazon

def create_driver(headless=True):
    """Creates a Selenium WebDriver with headless Chrome settings."""

    options = webdriver.ChromeOptions()
    if headless:
        options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--lang=en-US,en")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)

    # ✅ FIXED: Pass options as named arg, and use Service()
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)

    return driver

def similar(a, b):
    a = a.lstrip("0")
    b = b.lstrip("0")
    return SequenceMatcher(None, a, b).ratio()

def get_amazon_search_results(gtin, max_results=5):
    logging.info(f"Searching Amazon.de for GTIN: {gtin}")
    driver = create_driver()
    results = []
    try:
        driver.get(f"https://www.amazon.de/s?k={gtin}")
        time.sleep(4)

        product_cards = driver.find_elements(By.CSS_SELECTOR, "div.s-main-slot div[data-asin]")[:max_results]
        for idx, card in enumerate(product_cards):
            try:
                try:
                    badge = card.find_element(By.XPATH, ".//span[contains(text(), 'Gesponsert') or contains(text(), 'Sponsored')]")
                    logging.info(f"Skipping sponsored product: {idx}")
                    continue
                except NoSuchElementException:
                    pass

                asin = card.get_attribute("data-asin")
                if not asin:
                    continue
                try:
                    title_elem = card.find_element(By.CSS_SELECTOR, "h2 span")
                    title = title_elem.text.strip()
                except NoSuchElementException:
                    logging.warning(f"Card #{idx}: No title found")
                    continue

                # try:
                #     url_elem = card.find_element(By.CSS_SELECTOR, "h2 a")
                #     url = url_elem.get_attribute("href")
                # except NoSuchElementException:
                #     logging.warning(f"Card #{idx}: No product URL found")
                #     url = ""
                url = f"https://www.amazon.de/dp/{asin}"

                try:
                    price_whole = card.find_element(By.CSS_SELECTOR, ".a-price-whole").text.replace(".", "").replace(",", ".")
                    price_frac = card.find_element(By.CSS_SELECTOR, ".a-price-fraction").text
                    price = float(f"{price_whole}.{price_frac}")
                except:
                    price = None

                try:
                    img = card.find_element(By.CSS_SELECTOR, "img.s-image").get_attribute("src")
                except:
                    img = ""

                results.append({
                    "title": title,
                    "asin": asin,
                    "price": price,
                    "image_url": img,
                    "product_url": url
                })
                logging.info(f"Found product: {title[:60]}... | ASIN: {asin} | Price: {price}")
            except Exception as e:
                logging.warning(f"Error processing card #{idx}: {e}")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        save_search_results(results, filename=f"search_results_{timestamp}.csv")
        return results
    except Exception as e:
        logging.error(f"Failed to get Amazon results: {e}")
        return []
    finally:
        driver.quit()

def save_search_results(results, filename="search_results.csv"):
    if not results:
        logging.info("No results to save.")
        return

    folder = "outputs"
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, filename)

    with open(path, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)
    logging.info(f"Search results saved to {path}")

def get_amazon_product_details(product_url):
    logging.info(f"Opening product page: {product_url}")
    driver = create_driver()
    try:
        driver.get(product_url)
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "productTitle")))

        # --- Extract core data ---
        title = driver.find_element(By.ID, "productTitle").text.strip()
        asin = ""
        ean = ""
        bsr = ""
        model_number = ""
        manufacturer = ""
        origin_country = ""
        price = None
        img = ""
        brand = None  # Initialize brand variable
        raw_details = {}

        # --- ASIN fallback ---
        try:
            asin = driver.find_element(By.ID, "ASIN").get_attribute("value")
        except Exception as e:
            logging.warning("ASIN not found in ID field")

        # --- Price ---
        try:
            price_whole_elem = driver.find_element(By.CSS_SELECTOR, "span.a-price-whole")
            price_fraction_elem = driver.find_element(By.CSS_SELECTOR, "span.a-price-fraction")
            whole = price_whole_elem.text.replace(".", "").strip()
            fraction = price_fraction_elem.text.strip()
            price = float(f"{whole}.{fraction}")
        except Exception as e:
            logging.warning(f"Price not found or could not parse: {e}")
            price = None

        # --- Image URL ---
        try:
            img = driver.find_element(By.ID, "landingImage").get_attribute("src")
        except:
            try:
                img = driver.find_element(By.CSS_SELECTOR, "#imgTagWrapperId img").get_attribute("src")
            except:
                logging.warning("Image not found")
                img = "https://via.placeholder.com/240?text=No+Image"

        # --- Extract all key-value pairs from product info tables ---
        try:
            tables = driver.find_elements(By.CSS_SELECTOR, "table.prodDetTable, table.a-keyvalue")
            for table in tables:
                rows = table.find_elements(By.TAG_NAME, "tr")
                for row in rows:
                    cells = row.text.split("\n")
                    if len(cells) == 2:
                        key, val = cells
                        key = key.strip()
                        val = val.strip()
                        raw_details[key] = val

                        key_lower = key.lower()
                        val_str = val

                        # EAN / GTIN / ISBN detection
                        if any(term in key_lower for term in ["ean", "gtin", "isbn"]):
                            if not ean:
                                ean = val_str
                        # ASIN fallback detection
                        if "asin" in key_lower and not asin:
                            asin = val_str
                        # Bestseller Rank (BSR)
                        if "bestseller" in key_lower or "best seller" in key_lower:
                            if not bsr:
                                bsr = val_str
                        # Model Number / Modellnummer
                        if any(term in key_lower for term in ["model number", "modellnummer"]):
                            if not model_number:
                                model_number = val_str
                        # Manufacturer / Hersteller
                        if any(term in key_lower for term in ["manufacturer", "hersteller"]):
                            if not manufacturer:
                                manufacturer = val_str
                        # Country of Origin / Herkunftsland
                        if any(term in key_lower for term in ["country of origin", "herkunftsland"]):
                            if not origin_country:
                                origin_country = val_str
        except Exception as e:
            logging.warning(f"Failed parsing tables for product details: {e}")

        # --- Extract key-value pairs from detail-bullets list ---
        try:
            bullet_items = driver.find_elements(By.CSS_SELECTOR, "#detailBullets_feature_div li")
            for li in bullet_items:
                try:
                    label_elem = li.find_element(By.TAG_NAME, "span")
                    text = label_elem.text.strip()
                    if "‏" in text:
                        text = text.replace("‏", "").strip()
                    if ":" in text:
                        key, val = text.split(":", 1)
                        key = key.strip()
                        val = val.strip()
                        raw_details[key] = val

                        key_lower = key.lower()
                        if any(term in key_lower for term in ["ean", "gtin", "isbn"]):
                            if not ean:
                                ean = val
                        if "asin" in key_lower and not asin:
                            asin = val
                        if "modellnummer" in key_lower or "model number" in key_lower:
                            model_number = val
                        if "hersteller" in key_lower or "manufacturer" in key_lower:
                            manufacturer = val
                        if "herkunftsland" in key_lower or "country of origin" in key_lower:
                            origin_country = val
                    elif "Kundenrezensionen" in text or "Customer Reviews" in text:
                        raw_details["Kundenrezensionen"] = text
                        if not bsr:
                            bsr = text
                except Exception as e:
                    logging.warning(f"Failed to parse detail bullet li: {e}")
        except Exception as e:
            logging.warning(f"Error parsing detail bullets: {e}")

        # Parse full page source again for better table parsing
        soup = BeautifulSoup(driver.page_source, "html.parser")

        # --- Brand from “Technische Details” (tech specs) ---
        try:
            tech_table = soup.find("table", id="productDetails_db_sections")
            if tech_table:
                for row in tech_table.find_all("tr"):
                    th = row.find("th")
                    td = row.find("td")
                    if th and td:
                        key = th.get_text(strip=True).lower()
                        val = td.get_text(strip=True)
                        if "marke" in key or "brand" in key:
                            brand = val
        except Exception as e:
            logging.warning(f"Brand parsing via tech specs failed: {e}")

        # --- BSR and EAN from “detail bullets” table ---
        try:
            detail_table = soup.find("table", id="productDetails_detailBullets_sections1")
            if detail_table:
                for row in detail_table.find_all("tr"):
                    th = row.find("th")
                    td = row.find("td")
                    if th and td:
                        key = th.get_text(strip=True).lower()
                        val = td.get_text(strip=True)
                        if "bestseller" in key:
                            bsr = val
                        if any(term in key for term in ["ean", "gtin", "isbn"]):
                            if not ean:
                                ean = val
        except Exception as e:
            logging.warning(f"BSR/EAN parsing via detail bullets failed: {e}")

        # --- Brand fallback from raw_details ---
        if not brand:
            for key in raw_details:
                if key.lower() in ["marke", "brand", "hersteller", "manufacturer"]:
                    brand = raw_details[key]
                    break

        # --- ASIN fallback from raw_details ---
        if not asin and "ASIN" in raw_details:
            asin = raw_details["ASIN"]

        # --- BSR fallback from raw_details ---
        if not bsr and "Bestseller-Rang" in raw_details:
            bsr = raw_details["Bestseller-Rang"]

        # --- Final fallback: extract full BSR block if exists ---
        try:
            detail_table = soup.find("table", id="productDetails_detailBullets_sections1")
            if detail_table:
                for row in detail_table.find_all("tr"):
                    th = row.find("th")
                    td = row.find("td")
                    if th and td:
                        key = th.get_text(strip=True).lower()
                        val = td.get_text(strip=True)
                        if "bestseller" in key and val:
                            bsr = val
        except Exception as e:
            logging.warning(f"Final BSR fallback failed: {e}")

        # --- Use external BSR scraper ---
        try:
            bsr_fallback = extract_bsr_from_amazon(driver)
            if bsr_fallback and not bsr:
                bsr = bsr_fallback
        except Exception as e:
            logging.warning(f"Fallback BSR extraction failed: {e}")

        product = {
            "title": title,
            "asin": asin,
            "price": price,
            "image_url": img,
            "product_url": product_url,
            "ean": ean,
            "bsr": bsr,
            "model_number": model_number,
            "manufacturer": manufacturer,
            "origin_country": origin_country,
            "brand": brand,
            "raw_details": raw_details
        }
        save_selected_product(product, filename=f"selected_product_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
        return product

    except Exception as e:
        logging.error(f"Error extracting product details: {e}")
        return {}

    finally:
        driver.quit()

def save_selected_product(product, filename="selected_product.csv"):
    if not product:
        logging.info("No product data to save.")
        return

    folder = "outputs"
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, filename)

    with open(path, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=product.keys())
        writer.writeheader()
        writer.writerow(product)
    logging.info(f"Selected product saved to {path}")