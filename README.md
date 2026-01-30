# Pet Food Scraper 

A production-ready **Python + Selenium** scraper that extracts complete product information 
for pet food items from an e-commerce pet store. The project is designed for 
large-scale scraping (800+ SKUs) with robust handling of dynamic content, product variants, 
and missing data.


## Project Overview

This scraper collects full product-level data and delivers it in a strict spreadsheet-ready 
format, suitable for analytics, pricing comparison, or catalog ingestion.

It was built to handle:
- Dynamic size/price variants
- Tab-based content (Description / Ingredients)
- Deleted or unavailable products
- Anti-bot limitations (rate limiting & delays)

### Extracted Data Fields

For each product:
- Product name
- Brand
- Flavor 
- Guaranteed Analysis:
  - Protein (%)
  - Fat (%)
  - Fiber (%)
  - Moisture (%)
- Full ingredient list
- Bag size variants (up to configurable max)
- Price variants 
- High-resolution product image URL
- Product URL & pagination metadata

All columns exactly match a predefined Google Sheet structure.

### Tech Stack

- Python 3.8+
- Selenium 
- pandas (CSV output)
- dotenv (environment-based configuration)
- logging (detailed logs + partial saves)

### Configuration

All selectors, URLs, regex patterns, and file paths are stored in a .env file. 
This allows easy reuse on similar layouts or future site updates.

### Key Features

✅ Handles multiple size & price variants per product

✅ Supports single and multi-variant products

✅ Detects deleted products (redirected to homepage)

✅ Regex-based nutrition parsing (robust to formatting variations)

✅ Graceful fallback when Ingredients tab is missing

✅ Partial CSV saving to prevent data loss

✅ Clean logging with timestamps

### Output Files

- `item_links.csv` — all product URLs
- `partial_results.csv` — checkpoint saves
- `all_products.csv` — final structured dataset

CSV separator: *

### How to Run
```
python pip install -r requirements.txt
python pet_dry_food.py
```

#### Notes:
- Make sure .env is properly configured before running.
- ChromeDriver must be installed separately and match your Chrome version.

#### Author

Oksana Vityuk

Python Developer | Web Scraping | Data Extraction | Automation