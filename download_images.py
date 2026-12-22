import csv
import os
import json
import requests
import time
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed

# Configuration
CSV_FILE = 'Mango Products.csv'
OUTPUT_DIR = 'images'
MAX_WORKERS = 10 

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    'Accept': 'image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
    'Referer': 'https://shop.mango.com/'
}

def download_image(url, filepath):
    if os.path.exists(filepath):
        return True 
        
    try:
        response = requests.get(url, headers=HEADERS, stream=True, timeout=10)
        response.raise_for_status()
        with open(filepath, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        return True
    except Exception as e:
        # Print only first few errors to avoid spamming
        pass
        return False

def process_product(row, row_idx):
    product_id = row.get('product_id', f'row_{row_idx}')
    image_field = row.get('image', '[]')
    
    if not image_field or image_field.lower() == 'nan':
        return 0, 0

    try:
        try:
            image_urls = json.loads(image_field)
        except json.JSONDecodeError:
            import ast
            try:
                image_urls = ast.literal_eval(image_field)
            except:
                return 0, 0

        if not isinstance(image_urls, list):
            return 0, 0

        local_downloads = 0
        local_errors = 0
        
        for img_idx, url in enumerate(image_urls):
            if not url:
                continue
                
            path = urlparse(url).path
            ext = os.path.splitext(path)[1]
            if not ext:
                ext = '.jpg'
            
            clean_id = "".join([c for c in product_id if c.isalnum() or c in ('-','_')])
            filename = f"{clean_id}_{img_idx}{ext}"
            filepath = os.path.join(OUTPUT_DIR, filename)
            
            if download_image(url, filepath):
                local_downloads += 1
            else:
                local_errors += 1
                
        return local_downloads, local_errors

    except Exception as e:
        return 0, 1

def main():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        print(f"Created directory: {OUTPUT_DIR}")

    rows = []
    with open(CSV_FILE, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    print(f"Found {len(rows)} products. Starting download with {MAX_WORKERS} threads...")
    
    total_downloads = 0
    total_errors = 0
    
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_to_row = {executor.submit(process_product, row, idx+1): idx for idx, row in enumerate(rows)}
        
        for i, future in enumerate(as_completed(future_to_row)):
            d, e = future.result()
            total_downloads += d
            total_errors += e
            
            if (i+1) % 50 == 0:
                print(f"Processed {i+1}/{len(rows)} products... (Downloads: {total_downloads}, Errors: {total_errors})")

    print(f"\nDownload finished.")
    print(f"Total downloaded: {total_downloads}")
    print(f"Total errors: {total_errors}")

if __name__ == "__main__":
    main()
