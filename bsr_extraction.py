# ✅ bsr_scraper.py
# Purpose: Scrape Amazon Best Sellers Rank (BSR) and Category using ASIN
# Python Level: Intermediate
# Roadmap Context: Enrich product analysis with sales rank & category insights

import requests
from bs4 import BeautifulSoup
import re

def extract_bsr_from_amazon(driver):
    """
    Attempts to extract the Bestseller Rank (BSR) from various sections of an Amazon product page.
    Returns the BSR value (string) if found, or an empty string.
    """
    from bs4 import BeautifulSoup
    import re

    bsr = ""
    try:
        soup = BeautifulSoup(driver.page_source, "html.parser")

        # Method 1: Check in technical details table
        tech_table = soup.find("table", {"id": "productDetails_techSpec_section_1"})
        if tech_table:
            rows = tech_table.find_all("tr")
            for row in rows:
                header = row.find("th")
                value = row.find("td")
                if header and value and ("Best Sellers Rank" in header.get_text(strip=True) or "Amazon Bestseller-Rang" in header.get_text(strip=True)):
                    print("[✅] Found BSR in techSpec table")
                    return value.get_text(strip=True)

        # Method 2: Check in detail bullets sections
        detail_table = soup.find("table", {"id": "productDetails_detailBullets_sections1"})
        if detail_table:
            rows = detail_table.find_all("tr")
            for row in rows:
                header = row.find("th")
                value = row.find("td")
                if header and value and ("Best Sellers Rank" in header.get_text(strip=True) or "Amazon Bestseller-Rang" in header.get_text(strip=True)):
                    print("[✅] Found BSR in detail bullets")
                    return value.get_text(strip=True)

        # Method 3: Old SalesRank div
        salesrank_div = soup.find(id="SalesRank")
        if salesrank_div:
            print("[✅] Found BSR in SalesRank div")
            return salesrank_div.get_text(strip=True)

        # Method 4: Regex fallback (scan full page text)
        full_text = soup.get_text()
        match = re.search(r"(Best Sellers Rank|Amazon Bestseller-Rang).*?#\d[\d,]*( in .+?)?(?=\n|$)", full_text, re.IGNORECASE)
        if match:
            print("[✅] Found BSR using regex fallback")
            return match.group(0).strip()

        print("[❌] No BSR data found using known methods.")
        return ""

    except Exception as e:
        print(f"[extract_bsr_from_amazon] Error: {e}")
        return ""
