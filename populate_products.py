import os
import csv
import json
import urllib.parse
import random
import requests
from deep_translator import GoogleTranslator
import mysql.connector

# ================= Configuration =================
# Update these with your MySQL database credentials
DB_HOST = "localhost"
DB_USER = "root"
DB_PASSWORD = "nimeni20" 
DB_NAME = "eshop"

CSV_FILE = "datasets/Mango Products.csv"
# You can change the image directory manually here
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
        # API gratuit, nu necesita autentificare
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
    
    # 2. Connect to MySQL
    print("Connecting to MySQL...")
    try:
        db = mysql.connector.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD
        )
        cursor = db.cursor()
        
        # Create DB if not exists
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
        cursor.execute(f"USE {DB_NAME}")
        
        # Create Products table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Products (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci,
                description TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci,
                price DECIMAL(10, 2),
                images JSON,
                stock INT
            )
        """)
        db.commit()
    except Exception as e:
        print(f"Database connection/creation failed: {e}")
        return

    # 3. Read CSV and insert data
    print("Reading CSV and parsing products...")
    try:
        # Using 'utf-8-sig' to handle BOM if present
        with open(CSV_FILE, mode='r', encoding='utf-8-sig') as file:
            reader = csv.DictReader(file)
            
            insert_query = """
                INSERT INTO Products (name, description, price, images, stock)
                VALUES (%s, %s, %s, %s, %s)
            """
            
            count = 0
            for row in reader:
                # ----------------- Translate Name & Description -----------------
                original_name = str(row.get('product_name') or "").strip()
                original_desc = str(row.get('description') or "").strip()
                
                try:
                    # Traducem in engleza ca site-ul sa fie uniform
                    # Daca traducerea esueaza, pastram textul original
                    eng_name = translator.translate(original_name) if original_name else ""
                    eng_desc = translator.translate(original_desc) if original_desc else ""
                except Exception as e:
                    print(f"Translation failed for '{original_name}': {e}")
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
                        
                        # Convertim pretul in USD: price_in_usd = price_local / rata_locala
                        # Ex: 100 EUR / 0.92 = 108.69 USD
                        if currency in rates and currency != 'USD':
                            price_usd = price_val / rates[currency]
                        else:
                            price_usd = price_val
                    except Exception as e:
                        print(f"Price conversion error for '{price_str}': {e}")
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
                for url in urls:
                    parsed_url = urllib.parse.urlparse(url)
                    filename = os.path.basename(parsed_url.path)
                    if not filename:
                        continue
                    # Create the relative path utilizing the IMAGE_DIR
                    rel_path = f"{IMAGE_DIR}/{filename}"
                    image_paths.append(rel_path)
                
                # We save it as JSON in the database so it's a valid VARCHAR array
                images_db_val = json.dumps(image_paths)
                
                # ----------------- Stock -----------------
                # Stocul nu exista in CSV-ul Mango, il generam aleator
                stock = random.randint(0, 100)
                
                # ----------------- Insert into Database -----------------
                cursor.execute(insert_query, (eng_name[:255], eng_desc, round(price_usd, 2), images_db_val, stock))
                count += 1
                
                # Commit la fiecare 10 randuri - evitam sa pierdem tot daca scriptul cade la jumatate
                if count % 10 == 0:
                    db.commit()
                    print(f"Processed {count} products...")
            
            # Final commit
            db.commit()
            print(f"Successfully populated {count} products into the Products table.")

    except FileNotFoundError:
        print(f"CSV file not found at path: {CSV_FILE}")
    except Exception as e:
        print(f"An error occurred while reading/inserting data: {e}")
    finally:
        if db.is_connected():
            cursor.close()
            db.close()

if __name__ == "__main__":
    main()
