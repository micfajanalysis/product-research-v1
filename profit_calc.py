"""
profit_calc.py — Production Version with VAT, Turnover, Total Cost and CSV Logging
---------------------------------------------------------------------------------
This module calculates detailed profitability metrics per product and logs
every analysis row into `exports/logs/profit_logs.csv`.

It now returns and logs:
 - total_cost                : sum(supplier, shipping, platform fee amount, other costs)
 - vat_amount                : VAT portion of the Amazon price (configurable)
 - gross_profit              : amazon_price - total_cost
 - net_turnover              : amazon_price without VAT
 - gross_turnover            : amazon_price (gross)
 - net_profit               : net_turnover - total_cost
 - profit_margin (on net_turnover)
 - roi (on invested capital: supplier + shipping + other costs)
 - recommendation
 - suggested_max_purchase_price

Designed to be easy to read and commented for students (high-school level).
"""

import logging
import os
import csv
from datetime import datetime
from typing import Dict

# Create log folder if not exists
LOG_DIR = "exports/logs"
os.makedirs(LOG_DIR, exist_ok=True)

PROFIT_LOG_CSV = os.path.join(LOG_DIR, "profit_logs.csv")

# -----------------------------------------------------------------------------
# Helper: Safe rounding/formatting
# -----------------------------------------------------------------------------
def _safe_round(value, ndigits=2):
    try:
        return round(float(value), ndigits)
    except Exception:
        return 0.0

# -----------------------------------------------------------------------------
# Core Function
# -----------------------------------------------------------------------------
def calculate_profitability(
    amazon_price: float,
    supplier_price: float,
    shipping_cost: float,
    platform_fee_percent: float,
    target_margin_percent: float,
    other_costs: float = 0.0,
    vat_percent: float = 19.0,
    vat_included_in_price: bool = True,
    ean: str = "",
    asin: str = ""
) -> Dict:
    """
    Calculates extended profitability metrics and logs the analysis.

    Parameters
    ----------
    amazon_price : float
        The listing price on Amazon (by default treated as GROSS price — includes VAT).
    supplier_price : float
        The purchase price from your supplier (per unit).
    shipping_cost : float
        Average shipping cost per unit.
    platform_fee_percent : float
        Platform fee percentage applied to the amazon_price (e.g. Amazon fees).
    target_margin_percent : float
        Desired margin % (used for recommendation and suggested max purchase).
    other_costs : float, optional
        Any additional per-unit costs (packaging, labeling, returns buffer, etc.).
    vat_percent : float, optional
        VAT percentage (default 19%).
    vat_included_in_price : bool, optional
        If True, amazon_price is considered inclusive of VAT and net price is derived.
    ean, asin : str, optional
        Identifiers for logging.

    Returns
    -------
    dict
        Many computed metrics (net/gross, margins, suggested max purchase price, etc.)
    """

    # -----------------------
    # 1) Normalize inputs
    # -----------------------
    amazon_price = float(amazon_price or 0.0)
    supplier_price = float(supplier_price or 0.0)
    shipping_cost = float(shipping_cost or 0.0)
    platform_fee_percent = float(platform_fee_percent or 0.0)
    target_margin_percent = float(target_margin_percent or 0.0)
    other_costs = float(other_costs or 0.0)
    vat_percent = float(vat_percent or 0.0)

    # -----------------------
    # 2) VAT calculations
    # -----------------------
    # If the listed Amazon price already includes VAT (typical for consumer-facing prices),
    # we must extract the VAT portion. If it does NOT include VAT, calculate VAT on top.
    if vat_included_in_price and vat_percent > 0:
        # VAT portion when price is gross: vat_amount = gross * vat/(100 + vat)
        vat_amount = amazon_price * (vat_percent / (100.0 + vat_percent))
        print("vat_amount", vat_amount)
        net_turnover = amazon_price - vat_amount
    elif vat_percent > 0:
        # VAT is not included (price is net), calculate vat on top
        vat_amount = amazon_price * (vat_percent / 100.0)
        net_turnover = amazon_price  # price is net already
    else:
        vat_amount = 0.0
        net_turnover = amazon_price

    gross_turnover = amazon_price  # gross revenue per unit (what customer pays)

    # -----------------------
    # 3) Platform fee amount
    # -----------------------
    platform_fee_amount = (platform_fee_percent / 100.0) * amazon_price

    # -----------------------
    # 4) Total cost of goods (all costs per unit)
    # -----------------------
    total_cost = supplier_price + shipping_cost + platform_fee_amount + other_costs

    # -----------------------
    # 5) Profit calculations
    # -----------------------
    # Gross profit = what is left from gross revenue after costs (including VAT still present in gross)
    gross_profit = gross_turnover - total_cost

    # Net profit = what remains once VAT is removed from turnover (so we compare net revenue to costs)
    # NOTE: Many businesses evaluate margin on net revenue (excl. VAT) since VAT is not earned.
    net_profit = net_turnover - total_cost

    # Margin: expressed on net_turnover (profit relative to net sales). Avoid divide by zero.
    profit_margin_percent = (net_profit / net_turnover * 100.0) if (net_turnover > 0) else 0.0

    # ROI: Return on invested capital. Investment is supplier + shipping + other costs (capital outlay).
    invested_capital = supplier_price + shipping_cost + other_costs
    roi_percent = (net_profit / invested_capital * 100.0) if invested_capital > 0 else 0.0

    # -----------------------
    # 6) Recommendation & suggested max purchase price
    # -----------------------
    recommendation = "BUY ✅" if profit_margin_percent >= target_margin_percent else "AVOID ❌"

    # Calculate suggested maximum supplier purchase price that would satisfy target margin.
    # We solve for supplier_price_allowed:
    # target_margin_percent% on net_turnover:
    # net_profit_target = net_turnover * (target_margin_percent/100)
    # net_profit_target = net_turnover - (supplier_price_allowed + shipping + platform_fee + other)
    # supplier_price_allowed = net_turnover - net_profit_target - shipping - platform_fee - other
    net_profit_target = net_turnover * (target_margin_percent / 100.0)
    supplier_allowed = net_turnover - net_profit_target - shipping_cost - platform_fee_amount - other_costs
    suggested_max_purchase_price = max(0.0, round(supplier_allowed, 2))

    # -----------------------
    # 7) Round values for readability
    # -----------------------
    rounded = {
        "amazon_price": _safe_round(amazon_price, 2),
        "vat_amount": _safe_round(vat_amount, 2),
        "net_turnover": _safe_round(net_turnover, 2),
        "gross_turnover": _safe_round(gross_turnover, 2),
        "platform_fee_amount": _safe_round(platform_fee_amount, 2),
        "total_cost": _safe_round(total_cost, 2),
        "gross_profit": _safe_round(gross_profit, 2),
        "net_profit": _safe_round(net_profit, 2),
        "profit_margin_percent": _safe_round(profit_margin_percent, 1),
        "roi_percent": _safe_round(roi_percent, 1),
        "suggested_max_purchase_price": _safe_round(supplier_allowed, 2)
    }

    # -----------------------
    # 8) Logging (console + CSV)
    # -----------------------
    logging.info(
        f"[PROFIT] EAN:{ean} ASIN:{asin} Price:€{rounded['amazon_price']} VAT:€{rounded['vat_amount']} "
        f"TotalCost:€{rounded['total_cost']} NetProfit:€{rounded['net_profit']} Margin:{rounded['profit_margin_percent']}% ROI:{rounded['roi_percent']}% => {recommendation}"
    )

    try:
        # Ensure CSV exists and write header when empty
        with open(PROFIT_LOG_CSV, mode="a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            if file.tell() == 0:
                writer.writerow([
                    "Timestamp", "EAN", "ASIN",
                    "Amazon Price (gross)", "VAT Amount", "Net Turnover (excl VAT)", "Gross Turnover",
                    "Supplier Price", "Shipping Cost", "Platform Fee (%)", "Platform Fee (amt)", "Other Costs",
                    "Total Cost", "Gross Profit", "Net Profit", "Profit Margin (%)", "ROI (%)",
                    "Recommendation", "Suggested Max Purchase Price"
                ])
            writer.writerow([
                datetime.now().isoformat(), ean, asin,
                rounded["amazon_price"], rounded["vat_amount"], rounded["net_turnover"], rounded["gross_turnover"],
                _safe_round(supplier_price, 2), _safe_round(shipping_cost, 2), _safe_round(platform_fee_percent, 2), rounded["platform_fee_amount"], _safe_round(other_costs, 2),
                rounded["total_cost"], rounded["gross_profit"], rounded["net_profit"], rounded["profit_margin_percent"], rounded["roi_percent"],
                recommendation, rounded["suggested_max_purchase_price"]
            ])
    except Exception as e:
        logging.error(f"Failed to write profit log CSV: {e}")

    # -----------------------
    # 9) Return structured result
    # -----------------------
    return {
        "amazon_price": rounded["amazon_price"],
        "vat_amount": rounded["vat_amount"],
        "net_turnover": rounded["net_turnover"],
        "gross_turnover": rounded["gross_turnover"],
        "platform_fee_amount": rounded["platform_fee_amount"],
        "total_cost": rounded["total_cost"],
        "gross_profit": rounded["gross_profit"],
        "net_profit": rounded["net_profit"],
        "profit_margin": rounded["profit_margin_percent"],
        "roi": rounded["roi_percent"],
        "recommendation": recommendation,
        "suggested_max_purchase_price": rounded["suggested_max_purchase_price"]
    }