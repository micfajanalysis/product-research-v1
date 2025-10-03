# product_details.py
# Page that displays the selected Amazon product in full detail
# and runs the profitability analysis using values the user entered

"""
This Streamlit page expects that the main lookup page set
`st.session_state['selected_url']` to a valid Amazon product URL.

Behavior:
- If no selected URL exists, redirect back to the Amazon Lookup page.
- Fetch full product details (title, price, ASIN, EAN, BSR, image) using
  the shared `get_amazon_product_details` function.
- Show full product information and allow the user to run profitability
  analysis using the same sidebar values (supplier price, shipping, fees).
- Log results to CSV and offer a download button.

This file is intentionally verbose and commented for learning purposes.
"""
import sys
import os
import streamlit as st
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from amazon_lookup import get_amazon_product_details
from profit_calc import calculate_profitability
import pandas as pd
import logging
from datetime import datetime

# --- Page setup ---
st.set_page_config(page_title="Product Details", layout="wide")

# --- Basic logging setup for this page ---
os.makedirs("exports/logs", exist_ok=True)
LOG_PATH = "exports/logs/product_details.log"
logging.basicConfig(filename=LOG_PATH, level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')

# --- Safety: ensure we have a selected product URL ---
selected_product_url = st.session_state.get("selected_url")
if not selected_product_url:
    # If there is no selected product URL we redirect the user back
    # to the Amazon Lookup page so they can choose a product first.
    st.warning("No product selected — redirecting to Amazon Lookup...")
    if "selected_url" in st.session_state:
        del st.session_state["selected_url"]
    st.rerun()

# --- Fetch product details using the shared scraper ---
with st.spinner("Fetching product details..."):
    try:
        product_data = get_amazon_product_details(selected_product_url)
    except Exception as e:
        logging.error(f"Failed to fetch product details: {e}")
        st.error("Could not fetch product details from Amazon. Try again.")
        st.stop()

    # Ensure keys are explicitly set from the scraped data
    product_title = product_data.get("title") or "No title available"
    product_brand = product_data.get("brand") or "N/A"
    product_asin = product_data.get("asin") or "N/A"
    product_ean = product_data.get("ean") or "N/A"
    product_price = product_data.get("price")
    product_image_url = product_data.get("image_url") or ""
    product_bsr = product_data.get("bsr") or "N/A"

    product_data["title"] = product_title
    product_data["brand"] = product_brand
    product_data["asin"] = product_asin
    product_data["ean"] = product_ean
    product_data["price"] = product_price
    product_data["image_url"] = product_image_url
    product_data["bsr"] = product_bsr

# --- Header and back button ---
col_left, col_right = st.columns([3, 1])
with col_left:
    st.title("📦 Product Details & Profitability")
with col_right:
    if st.button("🔙 Back to Amazon Lookup"):
        # Clean up selected_url so the lookup page doesn't auto-open details
        if "selected_url" in st.session_state:
            del st.session_state["selected_url"]
        st.experimental_rerun()

# --- Display product information ---
st.markdown("---")
if not product_data:
    st.error("Product details were empty. Please go back and select a different product.")
    st.stop()

# Defensive default values
product_title = product_data.get("title") or "No title available"
product_brand = product_data.get("brand", "N/A")
product_asin = product_data.get("asin") or "N/A"
product_ean = product_data.get("ean") or "N/A"
product_price = product_data.get("price")
product_image_url = product_data.get("image_url") or ""
product_bsr = product_data.get("bsr") or "N/A"

# Layout: image on the left, details on the right
col_image, col_info = st.columns([1, 2])
with col_image:
    if product_image_url:
        try:
            st.image(product_image_url, width=300)
        except Exception:
            st.image("https://via.placeholder.com/300?text=No+Image", width=300)
    else:
        st.image("https://via.placeholder.com/300?text=No+Image", width=300)

with col_info:
    st.subheader(product_title)
    st.write(f"**Brand:** {product_brand}")
    st.write(f"**ASIN:** {product_asin}")
    st.write(f"**EAN/GTIN:** {product_ean}")
    if product_price:
        st.write(f"**Amazon Price:** €{product_price:.2f}")
    else:
        st.write("**Amazon Price:** N/A")
    st.write(f"**Best Seller Rank (BSR):** {product_bsr}")
    st.markdown(f"[🔗 View on Amazon]({selected_product_url})")

    if 'raw_details' in product_data:
        st.markdown("### ℹ️ Additional Product Info")
        for key, val in product_data['raw_details'].items():
            st.write(f"**{key}:** {val}")

st.markdown("---")

# --- Profitability Inputs (reuse values the user set in sidebar) ---
# We use the values stored in session_state if available; otherwise fall back to defaults.
supplier_price = st.session_state.get("supplier_price", 0.0)
shipping_cost = st.session_state.get("shipping_cost", 0.0)
platform_fee_percent = st.session_state.get("platform_fee", 15)
target_margin_percent = st.session_state.get("margin_goal", 60)
other_costs = st.session_state.get("other_costs", 0.0)

# Also allow the user to edit these values here on the details page
st.subheader("💰 Profitability Calculator")

input_cols = st.columns([0.6, 0.6, 0.6, 0.6, 0.6, 0.6, 0.4])

with input_cols[0]:
    supplier_price = st.number_input("Supplier (€)", min_value=0.0, step=0.01, value=float(supplier_price), key="supplier_price_detail")
with input_cols[1]:
    shipping_cost = st.number_input("Shipping (€)", min_value=0.0, step=0.01, value=float(shipping_cost), key="shipping_cost_detail")
with input_cols[2]:
    platform_fee_percent = st.number_input("Fee (%)", min_value=0.0, step=1.0, value=float(platform_fee_percent), key="platform_fee_detail")
with input_cols[3]:
    target_margin_percent = st.number_input("Margin (%)", min_value=0.0, step=1.0, value=float(target_margin_percent), key="target_margin_detail")
with input_cols[4]:
    other_costs = st.number_input("Other (€)", min_value=0.0, step=0.01, value=float(other_costs), key="other_costs_detail")
with input_cols[6]:
    calculate_button = st.button("Calculate", use_container_width=True)

# Update session_state with current inputs for persistence
st.session_state["supplier_price"] = supplier_price
st.session_state["shipping_cost"] = shipping_cost
st.session_state["platform_fee"] = platform_fee_percent
st.session_state["margin_goal"] = target_margin_percent
st.session_state["other_costs"] = other_costs

# Button to run analysis
if calculate_button:
    # Calculate total_cost, gross_turnover, gross_profit, net_turnover, net_profit explicitly
    platform_fee_amount = (platform_fee_percent / 100.0) * (product_price or 0.0)
    total_cost = supplier_price + shipping_cost + other_costs + platform_fee_amount
    gross_turnover = product_price or 0.0
    gross_profit = gross_turnover - total_cost
    net_turnover = gross_turnover / 1.19  # assuming 19% VAT
    vat_amount = gross_turnover - net_turnover
    net_profit = gross_profit - vat_amount

    # Call the core calculate function (it returns a dict with metrics)
    try:
        # Pass other_costs if supported; if not supported, ignore but keep in session_state
        # Assuming calculate_profitability supports other_costs, add it here
        analysis = calculate_profitability(
            amazon_price=product_price or 0.0,
            supplier_price=supplier_price,
            shipping_cost=shipping_cost,
            platform_fee_percent=platform_fee_percent,
            target_margin_percent=target_margin_percent,
            ean=product_ean,
            asin=product_asin,
            other_costs=other_costs
        )
    except TypeError:
        # fallback if other_costs not supported
        try:
            analysis = calculate_profitability(
                amazon_price=product_price or 0.0,
                supplier_price=supplier_price,
                shipping_cost=shipping_cost,
                platform_fee_percent=platform_fee_percent,
                target_margin_percent=target_margin_percent,
                ean=product_ean,
                asin=product_asin
            )
        except Exception as e:
            logging.error(f"Profitability calculation failed: {e}")
            st.error("Could not calculate profitability. See logs.")
            st.stop()
    except Exception as e:
        logging.error(f"Profitability calculation failed: {e}")
        st.error("Could not calculate profitability. See logs.")
        st.stop()

    # Show results in a clear two-row metric layout with new calculated fields
    st.markdown("---")
    st.subheader("📊 Results")
    row1_col1, row1_col2, row1_col3, row1_col4 = st.columns(4)
    row1_col1.metric("Net Profit (€)", f"{net_profit:.2f}")
    row1_col2.metric("Profit Margin (%)", f"{analysis['profit_margin']:.1f}%")
    row1_col3.metric("ROI (%)", f"{analysis['roi']:.1f}%")
    row1_col4.metric("Total Cost (€)", f"{total_cost:.2f}")

    row2_col1, row2_col2, row2_col3 = st.columns(3)
    row2_col1.metric("Gross Profit (€)", f"{gross_profit:.2f}")
    row2_col2.metric("Gross Turnover (€)", f"{gross_turnover:.2f}")
    row2_col3.metric("Net Turnover (€)", f"{net_turnover:.2f}")

    st.info(f"Recommendation: {analysis['recommendation']}")
    st.success(f"Suggested Max Purchase Price: €{analysis['suggested_max_purchase_price']}")

    # --- Persist log to CSV for reporting (safe and idempotent) ---
    csv_folder = "exports/csv"
    os.makedirs(csv_folder, exist_ok=True)
    csv_file_path = os.path.join(csv_folder, "profit_logs.csv")

    log_row = {
        "timestamp": datetime.utcnow().isoformat(),
        "ean": product_ean,
        "asin": product_asin,
        "amazon_price": product_price,
        "supplier_price": supplier_price,
        "shipping_cost": shipping_cost,
        "platform_fee_percent": platform_fee_percent,
        "target_margin_percent": target_margin_percent,
        "other_costs": other_costs,
        "net_profit": net_profit,
        "profit_margin_percent": analysis['profit_margin'],
        "roi_percent": analysis['roi'],
        "recommendation": analysis['recommendation']
    }

    try:
        df_new = pd.DataFrame([log_row])
        if os.path.exists(csv_file_path):
            df_new.to_csv(csv_file_path, mode='a', index=False, header=False)
        else:
            df_new.to_csv(csv_file_path, index=False)
    except Exception as e:
        logging.error(f"Failed to append profit log CSV: {e}")
        st.error("Failed to save log — check server permissions.")

    # Download button for the consolidated CSV (show only if file exists)
    if os.path.exists(csv_file_path):
        with open(csv_file_path, "rb") as f:
            st.download_button(label="📥 Download Full Profit Log CSV", data=f, file_name="profit_logs.csv", mime="text/csv")

# Footer link back
st.markdown("---")
if st.button("🔙 Back to Amazon Lookup (same as header)"):
    if "selected_url" in st.session_state:
        del st.session_state["selected_url"]
    st.rerun()
