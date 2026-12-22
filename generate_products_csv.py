import os
import csv
import json
import urllib.parse
import random
import requests
from deep_translator import GoogleTranslator

# ================= Configuration =================
CSV_FILE_IN = "datasets/Mango Products.csv"
CSV_FILE_OUT = "datasets/processed_products.csv"
IMAGE_DIR = "datasets/mango"
# =================================================

# Mapping of ISO Country Codes (Alpha-2) to Currency Codes
COUNTRY_TO_CURRENCY = {
    'US': 'USD', 'GB': 'GBP', 'PT': 'EUR', 'GR': 'EUR', 'NL': 'EUR', 
    'LU': 'EUR', 'ES': 'EUR', 'IE': 'EUR', 'IT': 'EUR', 'BE': 'EUR', 
    'FR': 'EUR', 'DE': 'EUR', 'AT': 'EUR', 'FI': 'EUR', 'MT': 'EUR', 
    'HR': 'EUR', 'CY': 'EUR', 'SK': 'EUR', 'SI': 'EUR', 'EE': 'EUR', 
    'LV': 'EUR', 'LT': 'EUR', 'KR': 'KRW', 'SA': 'SAR', 'MX': 'MXN', 
    'TR': 'TRY', 'CR': 'CRC', 'EG': 'EGP', 'AE': 'AED', 'KW': 'KWD', 
    'RO': 'RON', 'SN': 'XOF', 'BG': 'BGN', 'CA': 'CAD', 'CM': 'XAF', 
    'SV': 'USD', 'IS': 'ISK', 'MM': 'MMK', 'UA': 'UAH', 'CO': 'COP', 
    'ID': 'IDR', 'RS': 'RSD', 'MO': 'MOP', 'IN': 'INR', 'CH': 'CHF', 
    'RU': 'RUB', 'CZ': 'CZK', 'HU': 'HUF'
}

def get_exchange_rates():
    """Fetch latest exchange rates relative to USD."""
    try:
        response = requests.get('https://open.er-api.com/v6/latest/USD')
        data = response.json()
        return data.get('rates', {})
    except Exception as e:
        print(f"Failed to fetch exchange rates: {e}")
        return {}

def main():
    # 1. Fetch exchange rates
    print("Fetching exchange rates...")
    rates = get_exchange_rates()
    translator = GoogleTranslator(source='auto', target='en')
    
    # Define columns to match your database schema
    columns = ['id', 'name', 'description', 'price', 'images', 'stock']

    # 2. Read CSV and insert data into new CSV
    print(f"Reading {CSV_FILE_IN} and writing to {CSV_FILE_OUT}...")
    try:
        # Using 'utf-8-sig' to handle BOM if present
        with open(CSV_FILE_IN, mode='r', encoding='utf-8-sig') as f_in, \
             open(CSV_FILE_OUT, mode='w', encoding='utf-8', newline='') as f_out:
            
            reader = csv.DictReader(f_in)
            writer = csv.writer(f_out)
            
            # Write header row
            writer.writerow(columns)
            
            count = 0
            for row in reader:
                count += 1
                product_id_num = count # Sequential ID (similar to AUTO_INCREMENT)
                
                # ----------------- Translate Name & Description -----------------
                original_name = str(row.get('product_name') or "").strip()
                original_desc = str(row.get('description') or "").strip()
                
                try:
                    eng_name = translator.translate(original_name) if original_name else ""
                    eng_desc = translator.translate(original_desc) if original_desc else ""
                except Exception as e:
                    # Silently fallback to original text if translation fails to avoid spam
                    eng_name = original_name
                    eng_desc = original_desc
                
                # ----------------- Price Conversion to USD -----------------
                price_str = row.get('price', '')
                country_code = row.get('country_code', 'US')
                
                price_usd = 0.0
                if price_str:
                    try:
                        price_val = float(price_str)
                        currency = COUNTRY_TO_CURRENCY.get(country_code, 'USD')
                        
                        if currency in rates and currency != 'USD':
                            price_usd = price_val / rates[currency]
                        else:
                            price_usd = price_val
                    except Exception:
                        price_usd = 0.0
                
                # ----------------- Images Parsing -----------------
                images_json = row.get('image', '[]')
                try:
                    urls = json.loads(images_json)
                    if not isinstance(urls, list):
                        urls = []
                except json.JSONDecodeError:
                    urls = []
                
                image_paths = []
                if urls:
                    first_url_path = urllib.parse.urlparse(urls[0]).path
                    first_filename = os.path.basename(first_url_path)
                    dir_name = os.path.splitext(first_filename)[0]
                    
                    for url in urls:
                        parsed_url = urllib.parse.urlparse(url)
                        filename = os.path.basename(parsed_url.path)
                        if not filename:
                            continue
                            
                        # Correcting the image path logic for multiple images
                        if len(urls) > 1:
                            rel_path = f"{IMAGE_DIR}/{dir_name}/{filename}"
                        else:
                            rel_path = f"{IMAGE_DIR}/{filename}"
                        
                        image_paths.append(rel_path)
                
                # Serialize JSON array for images to keep format consistent with DB
                images_db_val = json.dumps(image_paths)
                
                # ----------------- Stock -----------------
                stock = random.randint(0, 100)
                
                # ----------------- Write to CSV -----------------
                writer.writerow([
                    product_id_num, 
                    eng_name[:255], 
                    eng_desc, 
                    round(price_usd, 2), 
                    images_db_val, 
                    stock
                ])
                
                # Periodically print progress
                if count % 10 == 0:
                    print(f"Processed {count} products...", end='\r', flush=True)
            
            print(f"\nSuccessfully populated {count} products into {CSV_FILE_OUT}.")

    except FileNotFoundError:
        print(f"CSV file not found at path: {CSV_FILE_IN}")
    except Exception as e:
        print(f"An error occurred while reading/writing data: {e}")

if __name__ == "__main__":
    main()
