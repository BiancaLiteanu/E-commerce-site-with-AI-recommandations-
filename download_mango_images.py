import pandas as pd
import ast
import os
import requests
import json
from concurrent.futures import ThreadPoolExecutor
from deep_translator import GoogleTranslator

# --- Configuration ---
CSV_PATH = 'd:/Meditatii/Rumy_licenta/datasets/Mango Products.csv'
BASE_DIR = 'd:/Meditatii/Rumy_licenta/datasets/mango'
CACHE_FILE = 'translation_cache.json'
MAX_WORKERS = 30

os.makedirs(BASE_DIR, exist_ok=True)

# Load translation cache if it exists
if os.path.exists(CACHE_FILE):
    with open(CACHE_FILE, 'r', encoding='utf-8') as f:
        translation_cache = json.load(f)
else:
    translation_cache = {}

# We define keywords that indicate the item is likely homeware/decor
# Produse pe care NU le vrem - articole de casa/decor din catalogul Mango Home
BLACKLIST_KEYWORDS = [
    'bed', 'duvet', 'pillow', 'cushion', 'towel', 'blanket', 'sheet',
    'case', 'cover', 'quilt', 'rug', 'mat', 'furniture', 'decor',
    'scent', 'candle', 'fragrance', 'plate', 'glass', 'mug', 'cup',
    'bowl', 'tray', 'napkin', 'tablecloth', 'home', 'room'
]

# We define keywords that indicate it's definitely clothing/shoes/accessories
WHITELIST_KEYWORDS = [
    'shirt', 't-shirt', 'top', 'blouse', 'sweater', 'cardigan',
    'jacket', 'coat', 'blazer', 'vest', 'pullover', 'hoodie',
    'dress', 'skirt', 'pant', 'trouser', 'jeans', 'short', 'legging',
    'suit', 'jumpsuit', 'romper', 'swim', 'bikini', 'underwear',
    'bra', 'panties', 'socks', 'shoe', 'boot', 'sneaker', 'sandal',
    'heel', 'bag', 'purse', 'wallet', 'belt', 'hat', 'cap', 'scarf',
    'glove', 'jewel', 'necklace', 'bracelet', 'ring', 'earring',
    'watch', 'glasses', 'sunglasses', 'tie', 'pajama', 'nightwear'
]

def translate_text(text):
    if not isinstance(text, str) or not text.strip():
        return ""
        
    text_lower = text.lower().strip()
    if text_lower in translation_cache:
        return translation_cache[text_lower]
        
    try:
        translated = GoogleTranslator(source='auto', target='en').translate(text_lower)
        translated_lower = translated.lower()
        translation_cache[text_lower] = translated_lower
        return translated_lower
    except Exception as e:
        print(f"Translation failed for '{text}': {e}")
        return text_lower # fallback to original if failed

def is_valid_product(row):
    """
    Determines if a product should be downloaded based on family, name, and description.
    Focuses on keeping clothes, accessories, and shoes.
    """
    family = str(row.get('product_family', '')).lower()
    name = str(row.get('product_name', '')).lower()
    desc = str(row.get('description', '')).lower()
    
    # 1. Translate family
    translated_family = translate_text(family)
    
    # Check blacklist in family
    for word in BLACKLIST_KEYWORDS:
        if word in translated_family:
            # Let's double check if it's not accidentally a clothing item
            # e.g., "bed cover" vs "cover up"
            msg = f"Skipping product {row['product_id']}: family '{family}' translated to '{translated_family}' matched blacklist '{word}'"
            return False, msg

    # Quick check whitelist in family
    for word in WHITELIST_KEYWORDS:
        if word in translated_family:
            return True, ""
            
    # 2. If family wasn't enough, translate name
    translated_name = translate_text(name)
    
    # Check blacklist in name
    for word in BLACKLIST_KEYWORDS:
        if word in translated_name:
            msg = f"Skipping product {row['product_id']}: name '{name}' translated to '{translated_name}' matched blacklist '{word}'"
            return False, msg
            
    # Quick check whitelist in name
    for word in WHITELIST_KEYWORDS:
        if word in translated_name:
            return True, ""
            
    # 3. Default to True if it doesn't clearly match blacklist, but we checked family & name
    # We don't want to over-filter
    return True, ""

def download_image(url, save_path):
    # Nu descarcam daca fisierul exista deja si nu e gol - permite reluarea dupa intrerupere
    if os.path.exists(save_path) and os.path.getsize(save_path) > 0:
        return True
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Referer': 'https://shop.mango.com/'
        }
        response = requests.get(url, headers=headers, timeout=15)
        if response.status_code == 200:
            with open(save_path, 'wb') as f:
                f.write(response.content)
            return True
        else:
            # print(f"Failed status {response.status_code} for {url}")
            return False
    except Exception as e:
        # print(f"Exception downloading {url}: {e}")
        return False

def process_product(row_tuple):
    idx, row = row_tuple
    
    # 1. Check if we have valid images
    try:
        images_str = row['image']
        if pd.isna(images_str):
            return {"status": "skipped_no_images", "id": row.get('product_id')}
        images = ast.literal_eval(images_str)
        if not isinstance(images, list) or len(images) == 0:
            return {"status": "skipped_empty_images", "id": row.get('product_id')}
    except:
        return {"status": "skipped_parse_error", "id": row.get('product_id')}

    # 2. Extract Product ID
    try:
        product_id = str(int(row['product_id']))
    except ValueError:
        # If product_id is empty or invalid, try to extract from url
        if len(images) > 0:
            first_url = images[0]
            filename = first_url.split('/')[-1].split('?')[0]
            product_id = filename.split('_')[0]
        else:
            return {"status": "skipped_no_id", "id": "unknown"}

    # 3. Filter non-clothing items
    is_valid, msg = is_valid_product(row)
    if not is_valid:
        # print(msg)
        return {"status": "skipped_filtered", "id": product_id, "msg": msg}

    # 4. Create Product Folder
    product_dir = os.path.join(BASE_DIR, product_id)
    os.makedirs(product_dir, exist_ok=True)
    
    # 5. Download Images
    downloaded_count = 0
    expected_images = []
    
    for url in images:
        filename = url.split('/')[-1].split('?')[0]
        
        # Sometime the filename is missing the extension or something weird.
        if not filename:
            continue
            
        save_path = os.path.join(product_dir, filename)
        expected_images.append(save_path)
        
        success = download_image(url, save_path)
        if success:
            downloaded_count += 1
            
    return {
        "status": "success", 
        "id": product_id, 
        "downloaded": downloaded_count,
        "expected": len(expected_images),
        "expected_paths": expected_images
    }


def main():
    print(f"Loading CSV: {CSV_PATH}")
    df = pd.read_csv(CSV_PATH)
    
    rows = list(df.iterrows())
    total_products = len(rows)
    print(f"Found {total_products} products in CSV.")
    
    completed = 0
    filtered = 0
    success = 0
    
    expected_all_paths = set()
    
    # Optional: We can do a pre-translation pass if we want, but doing it on the fly is fine too
    # because of caching, it will be fast after first items
    
    def on_done(future):
        nonlocal completed, filtered, success, expected_all_paths
        completed += 1
        res = future.result()
        
        if res["status"] == "skipped_filtered":
            filtered += 1
        elif res["status"] == "success":
            success += 1
            for p in res.get("expected_paths", []):
                expected_all_paths.add(p)
                
        if completed % 100 == 0 or completed == total_products:
            print(f"Processed {completed}/{total_products} | Success: {success} | Filtered: {filtered}", flush=True)
            # Save cache periodically
            with open(CACHE_FILE, 'w', encoding='utf-8') as f:
                json.dump(translation_cache, f, ensure_ascii=False, indent=2)

    # MAX_WORKERS=30 fire paralele de download - mult mai rapid decat unul cate unul
    print("Starting downloads...")
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = [executor.submit(process_product, row) for row in rows]
        for future in futures:
            future.add_done_callback(on_done)
            
        for future in futures:
            future.result()

    print("\n--- Download Phase Complete ---")
    print(f"Total processed: {total_products}")
    print(f"Successfully downloaded products: {success}")
    print(f"Filtered (Home/Decor/Non-Clothing): {filtered}")
    
    # Save final cache
    with open(CACHE_FILE, 'w', encoding='utf-8') as f:
        json.dump(translation_cache, f, ensure_ascii=False, indent=2)
        
    print("\n--- Verifying Missing Images ---")
    
    missing_images = []
    for expected_path in expected_all_paths:
        if not os.path.exists(expected_path) or os.path.getsize(expected_path) == 0:
            missing_images.append(expected_path)
            
    if len(missing_images) > 0:
        print(f"Found {len(missing_images)} missing images!")
        for m in missing_images[:20]:
            print(f"  Missing: {m}")
        if len(missing_images) > 20:
             print(f"  ... and {len(missing_images) - 20} more.")
             
        # Save to missing txt file
        missing_file = 'mango_missing_images.txt'
        with open(missing_file, 'w', encoding='utf-8') as f:
            for m in missing_images:
                f.write(m + "\n")
        print(f"List of missing images saved to '{missing_file}'")
    else:
        print("All expected images are present! No missing images.")

if __name__ == '__main__':
    main()
