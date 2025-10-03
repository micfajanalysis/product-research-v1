import streamlit as st
from amazon_lookup import (
    get_amazon_search_results,
    get_amazon_product_details
)
from profit_calc import calculate_profitability
from PIL import Image
import requests
from io import BytesIO
import os
import logging
from logging.handlers import RotatingFileHandler
import pandas as pd

# --- Setup Directories ---
os.makedirs("exports/logs", exist_ok=True)
os.makedirs("exports/csv", exist_ok=True)

# --- Logging Setup ---
log_path = "exports/logs/main_app.log"
log_formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
file_handler = RotatingFileHandler(log_path, maxBytes=1_000_000, backupCount=3)
file_handler.setFormatter(log_formatter)

logger = logging.getLogger("main_app")
logger.setLevel(logging.INFO)
logger.addHandler(file_handler)
logger.propagate = False

# --- Streamlit Config ---
st.set_page_config(page_title="Amazon Product Research", layout="wide")
st.sidebar.image("https://opmet.de/wp-content/uploads/2025/01/opmet_logo_black_red.png", width=200)
st.sidebar.title("Navigation")

nav = st.sidebar.radio("Select Tool", ["Amazon Lookup", "Idealo Lookup", "Google Shopping"])

# --- Amazon Product Lookup ---
if nav == "Amazon Lookup":
    st.title("🔍 Amazon Product Lookup")

    st.markdown("""
    ## 🧠 How to Research the Best Product for Your Ecommerce Business

    To succeed in ecommerce, product research is everything. Focus on:
    - Products with steady demand and low competition
    - Lightweight and durable products to reduce shipping issues
    - Products you can add branding value to

    ### 💡 Business Tip: Understand Key Metrics

    **Total Cost** = Supplier + Shipping + Platform Fees + Other Costs  
    **Gross Turnover** = Selling Price × Quantity  
    **Net Turnover** = Gross Turnover - VAT  
    **Gross Profit** = Selling Price - Total Cost  
    **Net Profit** = Gross Profit - VAT

    Be sure to know your margins and ROI before listing!

    ---
    """)

    # --- Sidebar Inputs ---
    ean = st.sidebar.text_input("Enter GTIN/EAN", placeholder="e.g. 7899572802289")
    max_results = st.sidebar.slider("Number of Products to Show", 1, 10, 5, help="Maximum number of top search results to consider.")

    if st.sidebar.button("Search Amazon") and ean:
        logger.info(f"Searching for EAN: {ean}")
        st.session_state.ean = ean
        st.session_state.results = get_amazon_search_results(ean, max_results)
        if "selected_url" in st.session_state:
            del st.session_state["selected_url"]

    st.subheader("🧺 Search Results")
    if "results" in st.session_state:
        results = st.session_state.results
        if not results:
            st.error("No matching products found on Amazon.")
        else:
            columns = st.columns(2)
            for i, product in enumerate(results):
                with columns[i % 2]:
                    st.image(product["image_url"], width=150)
                    st.markdown(f"**{product['title'][:80]}**")
                    st.caption(f"ASIN: {product['asin']}")
                    st.caption(f"Price: €{product['price']}")

                match_score = product.get("match_score")
                if match_score is not None:
                    st.caption(f"Match Score: {round(match_score * 100)}%")

                # Logging for debug
                logger.warning(f"Card #{i+1}: Keys = {list(product.keys())}, URL = {product.get('product_url') or product.get('url')}")

                if st.button("Select", key=f"select_{i}"):
                    url = product.get("product_url") or product.get("url")
                    if not url and product.get("asin"):
                        url = f"https://www.amazon.de/dp/{product['asin']}"
                        logger.info(f"Fallback URL constructed using ASIN: {url}")
                    if url:
                        st.session_state.selected_url = url
                        st.session_state.results = results
                        st.switch_page("pages/amazon_product_details.py")  # Switch to product details page
                    else:
                        logger.warning(f"Card #{i+1}: No product URL or ASIN available")
                        st.warning(f"Product #{i+1} has no URL or ASIN to construct fallback.")
    else:
        st.info("Enter an EAN and click 'Search Amazon' to see results.")

    if "selected_url" in st.session_state and st.session_state.get("selected_url"):
        product_url = st.session_state["selected_url"]
        try:
            product = get_amazon_product_details(product_url)
        except Exception as e:
            logger.error(f"Failed to fetch product details: {e}")
            st.error("Could not fetch product details.")
            product = None

        if product:
            try:
                if product.get("image_url"):
                    st.image(product["image_url"], width=240)
                else:
                    st.image("https://via.placeholder.com/240?text=No+Image", width=240)
            except Exception:
                st.image("https://via.placeholder.com/240?text=No+Image", width=240)

            st.markdown(f"**{product.get('title') or 'No title available'}**")
            st.write(f"ASIN: `{product.get('asin','N/A')}`")
            st.write(f"EAN: {product.get('ean','N/A')}")
            price_val = product.get('price')
            st.write(f"Amazon Price: €{price_val if price_val is not None else 'N/A'}")
            st.write(f"BSR: {product.get('bsr','N/A')}")
            st.markdown(f"[🔗 View on Amazon]({product.get('url')})")

            st.markdown('---')
            st.subheader("💰 Profitability Calculator")

            supplier_price_val = supplier_price
            shipping_cost_val = shipping_cost
            platform_fee_val = platform_fee
            margin_goal_val = margin_goal

            supplier_price_val = st.number_input("Supplier Price (€)", min_value=0.0, step=0.01, value=float(supplier_price_val))
            shipping_cost_val = st.number_input("Shipping Cost (€)", min_value=0.0, step=0.01, value=float(shipping_cost_val))
            platform_fee_val = st.slider("Platform Fee (%)", 0, 50, int(platform_fee_val))
            margin_goal_val = st.slider("Target Margin (%)", 0, 100, int(margin_goal_val))

            if price_val and supplier_price_val > 0:
                result = calculate_profitability(
                    amazon_price=price_val,
                    supplier_price=supplier_price_val,
                    shipping_cost=shipping_cost_val,
                    platform_fee_percent=platform_fee_val,
                    target_margin_percent=margin_goal_val,
                    ean=product.get("ean",""),
                    asin=product.get("asin","")
                )

                st.success(f"**Net Profit:** €{result['net_profit']}")
                st.write(f"**Profit Margin:** {result['profit_margin']}%")
                st.write(f"**ROI:** {result['roi']}%")
                st.write(f"**Suggestion:** {result['recommendation']}")
                st.info(f"Suggested Max Purchase Price: €{result['suggested_max_purchase_price']}")

                csv_path = "exports/csv/profit_logs.csv"
                os.makedirs(os.path.dirname(csv_path), exist_ok=True)
                try:
                    row = {
                        "EAN": product.get("ean",""),
                        "ASIN": product.get("asin",""),
                        "Amazon Price": price_val,
                        "Supplier Price": supplier_price_val,
                        "Shipping Cost": shipping_cost_val,
                        "Platform Fee %": platform_fee_val,
                        "Target Margin %": margin_goal_val,
                        "Net Profit": result['net_profit'],
                        "Profit Margin %": result['profit_margin'],
                        "ROI %": result['roi'],
                        "Suggested Max Purchase": result['suggested_max_purchase_price'],
                        "Recommendation": result['recommendation']
                    }
                    df_row = pd.DataFrame([row])
                    if os.path.exists(csv_path):
                        df_row.to_csv(csv_path, mode='a', index=False, header=False)
                    else:
                        df_row.to_csv(csv_path, index=False)
                except Exception as e:
                    logger.error(f"Failed to write profit CSV: {e}")
                    st.error("Could not save profit log.")

                if os.path.exists(csv_path):
                    try:
                        with open(csv_path, "rb") as f:
                            st.download_button("📥 Download Profit Logs CSV", data=f, file_name="profit_logs.csv", mime="text/csv")
                    except Exception as e:
                        logger.error(f"CSV download error: {e}")
                        st.error("Could not prepare CSV download.")
        else:
            st.error("Selected product details could not be loaded. Please select another product.")
    else:
        st.info("Select a product from the above results to see details and profitability analysis.")

# --- Coming Soon Pages ---
elif nav == "Idealo Lookup":
    st.title("🛒 Idealo Lookup (Coming Soon)")

elif nav == "Google Shopping":
    st.title("🌐 Google Shopping Lookup (Coming Soon)")