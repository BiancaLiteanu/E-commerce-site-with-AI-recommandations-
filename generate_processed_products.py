"""
Generate processed_products.csv from Zara and Mango source CSVs.

- One row per product (not per image)
- product_id matches the folder names in embeddings.csv
- Images aggregated as a JSON list per product
- Category and subcategory assigned from clothing_categories.csv mapping
  plus keyword-based inference on translated names/descriptions
- Prices converted to USD via live exchange rates, with minor-unit detection
- Names and descriptions translated to English via Google Translate
- Newlines stripped from descriptions
"""

import csv
import json
import random
import re
import sys
import urllib.parse
from collections import defaultdict

import requests
from deep_translator import GoogleTranslator

# ========================= Configuration =========================
EMBEDDINGS_CSV = "datasets/embeddings.csv"
ZARA_CSV = "datasets/Zara - Products .csv"
MANGO_CSV = "datasets/Mango Products.csv"
CATEGORIES_CSV = "datasets/clothing_categories.csv"
OUTPUT_CSV = "datasets/processed_products.csv"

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
    'RU': 'RUB', 'CZ': 'CZK', 'HU': 'HUF', 'SE': 'SEK', 'NO': 'NOK',
    'PL': 'PLN', 'DK': 'DKK',
    'AD': 'EUR', 'MC': 'EUR', 'GF': 'EUR', 'GP': 'EUR', 'MQ': 'EUR',
    'AU': 'AUD', 'NZ': 'NZD', 'JP': 'JPY', 'BR': 'BRL', 'ZA': 'ZAR',
    'TH': 'THB', 'PH': 'PHP', 'VN': 'VND', 'SG': 'SGD', 'MY': 'MYR',
    'HK': 'HKD', 'CN': 'CNY', 'IL': 'ILS', 'QA': 'QAR', 'BH': 'BHD',
    'OM': 'OMR', 'JO': 'JOD', 'LB': 'LBP', 'KZ': 'KZT', 'NC': 'XPF',
    'NI': 'NIO', 'PA': 'PAB', 'GT': 'GTQ', 'BY': 'BYN', 'BZ': 'BZD',
    'AL': 'ALL', 'LI': 'CHF',
}

# Monede cu valori mari in mod natural (ex: 1 USD = 1330 KRW)
# Pentru acestea nu aplicam corectia /100 chiar daca pretul pare mare
HIGH_VALUE_CURRENCIES = {
    'KRW', 'JPY', 'VND', 'IDR', 'COP', 'CLP', 'KZT', 'LBP',
    'MMK', 'PYG', 'UGX', 'XOF', 'XAF', 'XPF', 'CRC',
}

# Zara URL country code → currency (for rows missing the currency column)
ZARA_URL_COUNTRY_CURRENCY = {
    'us': 'USD', 'uk': 'GBP', 'gb': 'GBP',
    'es': 'EUR', 'fr': 'EUR', 'de': 'EUR', 'it': 'EUR', 'pt': 'EUR',
    'nl': 'EUR', 'be': 'EUR', 'at': 'EUR', 'ie': 'EUR', 'fi': 'EUR',
    'gr': 'EUR', 'lu': 'EUR', 'mt': 'EUR', 'cy': 'EUR', 'sk': 'EUR',
    'si': 'EUR', 'ee': 'EUR', 'lv': 'EUR', 'lt': 'EUR', 'hr': 'EUR',
    'dk': 'DKK', 'se': 'SEK', 'no': 'NOK',
    'pl': 'PLN', 'cz': 'CZK', 'ch': 'CHF', 'hu': 'HUF',
    'ca': 'CAD', 'au': 'AUD', 'nz': 'NZD',
    'mx': 'MXN', 'br': 'BRL', 'tr': 'TRY',
    'ro': 'RON', 'bg': 'BGN', 'rs': 'RSD',
    'ru': 'RUB', 'ua': 'UAH',
    'kr': 'KRW', 'jp': 'JPY', 'cn': 'CNY',
    'in': 'INR', 'sa': 'SAR', 'ae': 'AED',
    'il': 'ILS', 'za': 'ZAR',
}

# Mango URL section → normalized category
MANGO_SECTION_MAP = {
    # Women
    'women': 'Woman', 'mujer': 'Woman', 'femme': 'Woman', 'donna': 'Woman',
    'dam': 'Woman', 'mulher': 'Woman', 'kadın': 'Woman', 'kadin': 'Woman',
    'النساء': 'Woman', 'γυναικα': 'Woman', 'γυναίκα': 'Woman', '女式': 'Woman',
    'kobiety': 'Woman', 'zeny': 'Woman',
    # Men
    'men': 'Man', 'hombre': 'Man', 'homme': 'Man', 'uomo': 'Man',
    'herr': 'Man', 'homem': 'Man', 'erkek': 'Man', 'الرجال': 'Man',
    'мужчины': 'Man', 'чоловіки': 'Man', '男式': 'Man', 'mezczyzni': 'Man',
    # Kids
    'teen': 'Kid', 'nina': 'Kid', 'nino': 'Kid', 'fille': 'Kid', 'garcon': 'Kid',
    'girls': 'Kid', 'boys': 'Kid', 'baby-girls': 'Kid', 'baby-boys': 'Kid',
    'bebe-nino': 'Kid', 'bebe-nina': 'Kid', 'bebe-nena': 'Kid',
    'bebe-fille': 'Kid', 'bebe-garcon': 'Kid',
    'bambina': 'Kid', 'bambino': 'Kid', 'neonato': 'Kid',
    'recien-nacido': 'Kid', 'novorođencad': 'Kid', 'novorodencad': 'Kid',
    'madchen': 'Kid', 'junge': 'Kid', 'baby-madchen': 'Kid', 'baby-junge': 'Kid',
    'dziewczynka': 'Kid', 'chlopiec': 'Kid',
    'κοριτσι': 'Kid', 'αγορι': 'Kid',
    'djevojcica': 'Kid', 'djecak': 'Kid', 'beba-djevojcica': 'Kid', 'beba-djecak': 'Kid',
    'kız-cocuk': 'Kid', 'erkek-cocuk': 'Kid', 'kız-bebek': 'Kid', 'erkek-bebek': 'Kid',
    'kiz-cocuk': 'Kid', 'kiz-bebek': 'Kid',
    'lany': 'Kid', 'kisfiu': 'Kid',
    'بنات': 'Kid', 'اولاد': 'Kid', 'اولاد-صغار': 'Kid',
    'момчета': 'Kid', 'момичета': 'Kid', 'бебе': 'Kid',
    'мальчики': 'Kid', 'девочки': 'Kid',
    'малыши-девочки': 'Kid', 'малыши-мальчики': 'Kid',
    'малюк-дівчинка': 'Kid', 'малюк-хлопчик': 'Kid',
    'menino': 'Kid', 'menina': 'Kid', 'bebe-menino': 'Kid', 'bebe-menina': 'Kid',
    'baby-flicka': 'Kid', 'baby-pojke': 'Kid', 'flicka': 'Kid', 'pojke': 'Kid',
    '남아': 'Kid', '여아': 'Kid',
    'anak-lelaki': 'Kid', 'anak-perempuan': 'Kid',
    'bebe-baieti': 'Kid', 'bebe-fete': 'Kid', 'baieti': 'Kid', 'fete': 'Kid',
    # Home
    'home': 'Home', 'casa': 'Home', 'maison': 'Home', 'hogar': 'Home',
}

# Mango product_family → subcategory (multilingual)
MANGO_FAMILY_TO_SUBCATEGORY = {
    # English
    'dresses and jumpsuits': 'Dresses', 'dresses': 'Dresses',
    'sweaters and cardigans': 'Sweaters', 'sweaters': 'Sweaters',
    'cardigans': 'Sweaters',
    't-shirts': 'T-Shirts', 't-shirt': 'T-Shirts',
    'blouses and shirts': 'Shirts', 'shirts': 'Shirts',
    'trousers': 'Pants', 'jeans': 'Pants', 'jean': 'Pants',
    'sweatshirts': 'Sweaters',
    'shoes': 'Shoes', 'skirts': 'Skirts', 'blazers': 'Blazers',
    'jackets': 'Jackets', 'jackets and blazers': 'Jackets',
    'coats': 'Coats',
    'bags': 'Accessories', 'accessories': 'Accessories',
    # Spanish
    'vestidos y monos': 'Dresses', 'vestidos': 'Dresses',
    'camisetas': 'T-Shirts', 'pantalones': 'Pants', 'vaqueros': 'Pants',
    'camisas': 'Shirts', 'sudaderas': 'Sweaters',
    'jerséis y cárdigans': 'Sweaters', 'jerseis y cardigans': 'Sweaters',
    'faldas': 'Skirts', 'zapatos': 'Shoes',
    'chaquetas y americanas': 'Jackets', 'abrigos': 'Coats',
    'bolsos': 'Accessories', 'accesorios': 'Accessories',
    # Turkish
    'elbise ve tulum': 'Dresses', 'pantolon': 'Pants',
    'tişört': 'T-Shirts', 'gömlek': 'Shirts', 'etek': 'Skirts',
    'ceketler ve blazer ceketler': 'Jackets', 'ayakkabı': 'Shoes',
    'kazak ve hırka': 'Sweaters', 'sweatshirt': 'Sweaters',
    'mont ve kaban': 'Coats',
    # Bulgarian
    'тениски': 'T-Shirts', 'панталони': 'Pants',
    'рокли и гащеризони': 'Dresses', 'пуловери и жилетки': 'Sweaters',
    'ризи': 'Shirts', 'поли': 'Skirts', 'обувки': 'Shoes',
    # Russian
    'футболки': 'T-Shirts', 'брюки': 'Pants',
    'платья и комбинезоны': 'Dresses', 'джемперы и кардиганы': 'Sweaters',
    'рубашки': 'Shirts', 'юбки': 'Skirts', 'обувь': 'Shoes',
    # French
    'robes et combinaisons': 'Dresses', 'pantalons': 'Pants',
    'chemises': 'Shirts', 'pulls et gilets': 'Sweaters',
    'jupes': 'Skirts', 'chaussures': 'Shoes',
    # Portuguese
    'vestidos e macacões': 'Dresses', 'calças': 'Pants',
    'camisolas e casacos de malha': 'Sweaters', 'sapatos': 'Shoes',
    # Italian
    'vestiti e tute': 'Dresses', 'pantaloni': 'Pants',
    'maglieria': 'Sweaters', 'camicie': 'Shirts',
    'scarpe': 'Shoes', 'gonne': 'Skirts',
    # German
    'kleider und overalls': 'Dresses', 'hosen': 'Pants',
    'pullover und strickjacken': 'Sweaters', 'hemden': 'Shirts',
    'schuhe': 'Shoes', 'röcke': 'Skirts',
    # Ukrainian
    'сукні та комбінезони': 'Dresses', 'штани': 'Pants',
    'светри та кардигани': 'Sweaters',
    # Romanian
    'rochii și salopete': 'Dresses', 'pantaloni': 'Pants',
    'pulovere și cardigane': 'Sweaters',
    # Swedish
    'klänningar och jumpsuits': 'Dresses', 'byxor': 'Pants',
    'tröjor och cardigans': 'Sweaters', 'skor': 'Shoes',
    # Korean
    '원피스 & 점프수트': 'Dresses', '바지': 'Pants',
    '니트 & 가디건': 'Sweaters', '티셔츠': 'T-Shirts',
}

# Reguli de inferenta subcategorie dupa cuvinte cheie, in ordinea prioritatii.
# Cele mai specifice vin primele ca sa evitam false positives.
# Ex: "sweatshirt" e prins la Sweaters INAINTE ca "shirt" sa fie prins la Shirts.
SUBCATEGORY_KEYWORDS = [
    ("Dresses", [
        "dress", "jumpsuit", "dungaree", "romper", "playsuit",
        "vestido", "abito", "kleid", "elbise",
    ]),
    ("Skirts", [
        "skirt", "falda", "jupe", "gonna", "etek", "kjol",
    ]),
    ("Blazers", [
        "blazer", "americana",
    ]),
    ("Coats", [
        "overcoat", "trench", "parka", "duffel", "coat",
        "abrigo", "manteau", "cappotto",
    ]),
    ("Shoes", [
        "sneaker", "shoe", "boot", "sandal", "loafer",
        "trainer", "slipper", "moccasin", "mocasin",
        "espadrille", "ballerina", "clog", "zapato",
        "bambas", "deportivo",
    ]),
    ("Sweaters", [
        "sweatshirt", "hoodie", "sweater", "jumper", "cardigan",
        "pullover", "knitwear", "turtleneck",
        "sudadera", "felpa", "maglione", "fleece",
    ]),
    ("T-Shirts", [
        "t-shirt", "tshirt", "crop top", "tank top",
        "camiseta", "maglietta",
    ]),
    ("Shirts", [
        "overshirt", "blouse", "polo", "shirt",
        "camisa", "chemise", "camicia",
    ]),
    ("Pants", [
        "trouser", "jeans", "jean ", "chino", "jogger",
        "bermuda", "shorts", "legging", "culotte", "palazzo",
        "pantalon", "pants",
    ]),
    ("Jackets", [
        "jacket", "chaqueta", "cazadora", "anorak", "bomber",
        "giubbotto", "blouson", "windbreaker", "gilet",
    ]),
    ("Accessories", [
        "bag", "belt", "bonnet", "beanie", "scarf", "glove",
        "sock", "wallet", "backpack", "earring", "necklace",
        "bracelet", "sunglasses", "purse", "tote", "clutch",
        "bralette", "underwear", "boxer", "tights", "pantyhose",
        "pajama", "pyjama", "nightgown", "nightdress",
        "swimsuit", "bikini", "bodysuit",
        "headband", "jewelry", "jewellery", "pendant",
        "hat ", "cap ", "beret",
    ]),
]

# =================================================================


def get_exchange_rates():
    """Fetch latest exchange rates relative to USD."""
    try:
        response = requests.get('https://open.er-api.com/v6/latest/USD')
        data = response.json()
        return data.get('rates', {})
    except Exception as e:
        print(f"  WARNING: Failed to fetch exchange rates: {e}")
        print("  Using fallback hardcoded rates.")
        return {
            'EUR': 0.92, 'GBP': 0.79, 'DKK': 6.87, 'SEK': 10.45,
            'NOK': 10.55, 'PLN': 3.98, 'CZK': 23.0, 'HUF': 362.0,
            'RON': 4.58, 'BGN': 1.80, 'HRK': 6.94, 'TRY': 32.5,
            'SAR': 3.75, 'AED': 3.67, 'KWD': 0.31, 'EGP': 48.5,
            'MXN': 17.2, 'COP': 3950.0, 'CRC': 510.0, 'BRL': 5.0,
            'KRW': 1330.0, 'INR': 83.5, 'IDR': 15700.0, 'THB': 35.5,
            'CHF': 0.88, 'CAD': 1.37, 'AUD': 1.53, 'RUB': 92.0,
            'UAH': 41.2, 'RSD': 108.0, 'ISK': 138.0, 'MOP': 8.06,
            'MMK': 2100.0, 'XOF': 604.0, 'XAF': 604.0, 'USD': 1.0,
        }


def is_ascii_text(text):
    """Check if text is primarily ASCII (English)."""
    if not text:
        return True
    alpha_chars = [c for c in text if c.isalpha()]
    if not alpha_chars:
        return True
    return all(ord(c) < 128 for c in alpha_chars)


def clean_description(text):
    """Strip newlines, excessive whitespace, and HTML tags from description."""
    if not text:
        return ""
    text = re.sub(r'<[^>]+>', ' ', text)       # remove HTML tags
    text = text.replace('\n', ' ').replace('\r', ' ')
    text = re.sub(r'\s+', ' ', text)           # collapse whitespace
    return text.strip()


def translate_text(translator, text):
    """Translate text to English, falling back to original on failure."""
    if not text or is_ascii_text(text):
        return text
    try:
        result = translator.translate(text)
        return result if result else text
    except Exception:
        return text


def convert_price_to_usd(price_val, currency, rates):
    """Convert a price from any currency to USD using live rates."""
    if currency == 'USD' or currency not in rates:
        return price_val
    return price_val / rates[currency]


def smart_price_to_usd(price_str, currency, rates):
    """Convert price to USD, detecting if the value is in minor units (cents).

    Some scraped prices drop the decimal separator, e.g. 2799 instead of
    27.99 EUR.  We detect this by checking:
      1. Whether the raw string contains a decimal point.
      2. Whether the converted USD value exceeds a reasonable threshold.
    """
    try:
        price_val = float(price_str)
    except (ValueError, TypeError):
        return None

    if price_val <= 0 or not currency or currency not in rates:
        return None

    has_decimal = '.' in str(price_str).strip()
    usd_price = convert_price_to_usd(price_val, currency, rates)

    # If the raw string had an explicit decimal point, trust it as major units
    if has_decimal:
        if 0.50 <= usd_price <= 2000:
            return round(usd_price, 2)
        return None

    # No decimal point — could be major units or minor units (cents)
    if 0.50 <= usd_price <= 500:
        return round(usd_price, 2)

    # USD price is high — try dividing by 100 for non-high-value currencies
    if currency not in HIGH_VALUE_CURRENCIES:
        minor_usd = convert_price_to_usd(price_val / 100, currency, rates)
        if 0.50 <= minor_usd <= 500:
            return round(minor_usd, 2)

    # For high-value currencies, accept larger USD amounts
    if currency in HIGH_VALUE_CURRENCIES and 0.50 <= usd_price <= 1000:
        return round(usd_price, 2)

    return None


# =================================================================


def infer_subcategory(name, description):
    """Infer subcategory from product name and description using keywords."""
    text = f" {name} {description} ".lower()

    for subcategory, keywords in SUBCATEGORY_KEYWORDS:
        for keyword in keywords:
            if keyword in text:
                return subcategory

    return "Other"


def get_mango_section_from_url(url):
    """Extract section from Mango URL using multilingual section mapping."""
    if not url:
        return None
    try:
        parts = url.split("/")
        idx = next(
            (i for i, p in enumerate(parts) if "mango.com" in p), None
        )
        if idx is None:
            return None
        remaining = parts[idx + 1:]
        for seg in remaining[1:4]:
            decoded = urllib.parse.unquote(seg).lower().strip()
            if decoded in MANGO_SECTION_MAP:
                return MANGO_SECTION_MAP[decoded]
    except Exception:
        pass
    return None


def get_mango_section_from_family(product_family):
    """Try to extract section from product_family field."""
    decoded = urllib.parse.unquote(product_family).lower().strip()
    return MANGO_SECTION_MAP.get(decoded)


def get_mango_subcategory_from_family(product_family):
    """Try to match a Mango product_family value to a subcategory."""
    decoded = urllib.parse.unquote(product_family).lower().strip()
    return MANGO_FAMILY_TO_SUBCATEGORY.get(decoded)


def get_mango_subcategory_from_url(url):
    """Try to extract subcategory hints from Mango URL path segments."""
    if not url:
        return None
    try:
        parts = url.split("/")
        for i, p in enumerate(parts):
            if p == 'p' and i + 2 < len(parts):
                group = urllib.parse.unquote(parts[i + 2]).lower()
                # Match URL group against known subcategory keywords
                url_hints = {
                    'dresses': 'Dresses', 'vestidos': 'Dresses',
                    'robes': 'Dresses', 'kleider': 'Dresses',
                    'skirts': 'Skirts', 'faldas': 'Skirts',
                    'jupes': 'Skirts',
                    't-shirts': 'T-Shirts', 'camisetas': 'T-Shirts',
                    'shirts': 'Shirts', 'camisas': 'Shirts',
                    'chemises': 'Shirts', 'blouses': 'Shirts',
                    'sweaters': 'Sweaters', 'pulls': 'Sweaters',
                    'sweatshirts': 'Sweaters',
                    'jackets': 'Jackets', 'chaquetas': 'Jackets',
                    'coats': 'Coats', 'abrigos': 'Coats',
                    'manteaux': 'Coats',
                    'blazers': 'Blazers',
                    'shoes': 'Shoes', 'zapatos': 'Shoes',
                    'chaussures': 'Shoes',
                    'trousers': 'Pants', 'pantalones': 'Pants',
                    'jeans': 'Pants',
                    'bags': 'Accessories', 'accessories': 'Accessories',
                }
                for key, sub in url_hints.items():
                    if key in group:
                        return sub
                break
    except Exception:
        pass
    return None


def get_zara_currency_from_row(row):
    """Determine currency for a Zara row: explicit column → URL country → None."""
    currency = row.get('currency', '').strip()
    if currency:
        return currency

    url = row.get('url', '').strip()
    if url and 'zara.com' in url:
        parts = url.split('/')
        for i, p in enumerate(parts):
            if 'zara.com' in p:
                if i + 1 < len(parts):
                    country = parts[i + 1].lower()
                    return ZARA_URL_COUNTRY_CURRENCY.get(country)
                break

    return None


# =================================================================


def load_embeddings_products():
    """Extract unique products and their image paths from embeddings.csv."""
    products = defaultdict(lambda: {"source": None, "images": []})

    with open(EMBEDDINGS_CSV, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        next(reader)  # skip header
        for row in reader:
            image_path = row[0]
            parts = image_path.split("/")
            source = parts[1]  # 'mango' or 'zara'
            product_folder = parts[2]  # product_id

            products[product_folder]["source"] = source
            products[product_folder]["images"].append(image_path)

    return products


def load_categories():
    """Load clothing_categories.csv into a lookup structure."""
    categories = []
    with open(CATEGORIES_CSV, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            families = row["product_family_match"].split("|")
            categories.append({
                "category": row["category"],
                "subcategory": row["subcategory"],
                "families": [fam.strip().upper() for fam in families],
            })
    return categories


def match_category(section, product_family, categories):
    """Match a product to category/subcategory using section and product_family."""
    pf_upper = product_family.strip().upper()

    section_upper = section.strip().upper()
    category_map = {"MAN": "Man", "WOMAN": "Woman", "KID": "Kid"}
    normalized_cat = category_map.get(section_upper, None)

    if normalized_cat:
        for cat_entry in categories:
            if cat_entry["category"] == normalized_cat:
                if pf_upper in cat_entry["families"]:
                    return normalized_cat, cat_entry["subcategory"]
        return normalized_cat, "Other"

    return "Other", "Other"


# =================================================================


def load_zara_products(embeddings_products, categories, rates, translator):
    """Load Zara product metadata with improved price and subcategory handling."""
    zara_pids = {
        pid for pid, info in embeddings_products.items() if info["source"] == "zara"
    }

    # Collect ALL rows per product_id for better price/data selection
    zara_rows = defaultdict(list)
    with open(ZARA_CSV, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            pid = row.get("product_id", "").strip()
            if pid in zara_pids:
                zara_rows[pid].append(row)

    zara_data = {}
    for pid, rows in zara_rows.items():
        # --- Pick best row for name/description (prefer English) ---
        best_row = None
        english_row = None
        for r in rows:
            name = r.get("product_name", "").strip()
            if is_ascii_text(name) and name:
                english_row = r
                break
            if best_row is None and name:
                best_row = r
        best_row = english_row or best_row or rows[0]

        name = best_row.get("product_name", "").strip()
        description = clean_description(best_row.get("description", ""))
        section = best_row.get("section", "").strip()
        product_family = best_row.get("product_family", "").strip()

        # --- Price: try all rows, prefer explicit currency, then USD>GBP>EUR ---
        price_candidates = []
        for r in rows:
            price_str = r.get("price", "").strip()
            if not price_str:
                continue

            currency = get_zara_currency_from_row(r)
            if not currency:
                currency = "EUR"  # last-resort default
                currency_confidence = 4
            elif currency == 'USD':
                currency_confidence = 0
            elif currency == 'GBP':
                currency_confidence = 1
            elif currency == 'EUR':
                # explicit EUR from column vs inferred from URL
                explicit = r.get('currency', '').strip()
                currency_confidence = 2 if explicit else 3
            else:
                currency_confidence = 3

            converted = smart_price_to_usd(price_str, currency, rates)
            if converted is not None:
                price_candidates.append((currency_confidence, converted))

        price_usd = 0.0
        if price_candidates:
            price_candidates.sort()
            price_usd = price_candidates[0][1]

        # --- Category / Subcategory ---
        category, subcategory = match_category(section, product_family, categories)

        # Keyword fallback on original (possibly non-English) text
        if subcategory == "Other":
            subcategory = infer_subcategory(name, description)

        zara_data[pid] = {
            "name": name,
            "description": description,
            "price": round(price_usd, 2),
            "section": section,
            "product_family": product_family,
            "category": category,
            "subcategory": subcategory,
        }

    # --- Translate non-English names/descriptions, then re-match subcategory ---
    translated = 0
    for pid, data in zara_data.items():
        changed = False
        if not is_ascii_text(data["name"]):
            data["name"] = translate_text(translator, data["name"])
            changed = True
        if not is_ascii_text(data["description"]):
            data["description"] = translate_text(translator, data["description"])
            changed = True
        if changed:
            translated += 1
            if translated % 25 == 0:
                print(f"    Translated {translated} Zara products...", flush=True)
            # Re-run keyword matching on translated text
            if data["subcategory"] == "Other":
                data["subcategory"] = infer_subcategory(
                    data["name"], data["description"]
                )

    if translated:
        print(f"    Translated {translated} Zara products total.")

    return zara_data


def load_mango_products(embeddings_products, categories, rates, translator):
    """Load Mango product metadata with improved price and subcategory handling."""
    mango_pids = {
        pid for pid, info in embeddings_products.items() if info["source"] == "mango"
    }

    # Collect all rows per product_id
    mango_rows = defaultdict(list)
    with open(MANGO_CSV, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            pid = row.get("product_id", "").strip()
            if pid in mango_pids:
                mango_rows[pid].append(row)

    mango_data = {}
    for pid, rows in mango_rows.items():
        # --- Determine section and subcategory hints from all rows ---
        section = None
        subcategory_hint = None

        best_row = None
        english_row = None
        eur_row = None

        for r in rows:
            country = r.get("country_code", "")
            url = r.get("url", "")
            pf = r.get("product_family", "")

            # Section from URL
            s = get_mango_section_from_url(url)
            if s:
                section = s
            if not section:
                s = get_mango_section_from_family(pf)
                if s:
                    section = s

            # Subcategory from product_family (multilingual mapping)
            if not subcategory_hint:
                sub = get_mango_subcategory_from_family(pf)
                if sub:
                    subcategory_hint = sub

            # Subcategory from URL path
            if not subcategory_hint:
                sub = get_mango_subcategory_from_url(url)
                if sub:
                    subcategory_hint = sub

            # Row selection: prefer US/GB → EUR countries → others
            if country in ("US", "GB"):
                english_row = r
            elif country in ("ES", "FR", "DE", "IT", "PT", "NL", "IE"):
                if eur_row is None:
                    eur_row = r
            elif best_row is None:
                best_row = r

        best_row = english_row or eur_row or best_row
        if best_row is None:
            continue

        name = best_row.get("product_name", "").strip()
        description = clean_description(best_row.get("description", ""))

        # --- Price: try all rows with smart conversion ---
        price_candidates = []
        for r in rows:
            price_str = r.get("price", "").strip()
            if not price_str:
                continue

            country = r.get("country_code", "US")
            currency = COUNTRY_TO_CURRENCY.get(country, "USD")

            converted = smart_price_to_usd(price_str, currency, rates)
            if converted is not None:
                # Priority: US(0) > GB(1) > EUR-zone(2) > others(3)
                if country == 'US':
                    priority = 0
                elif country == 'GB':
                    priority = 1
                elif country in ('ES', 'FR', 'DE', 'IT', 'PT', 'NL', 'IE'):
                    priority = 2
                else:
                    priority = 3
                price_candidates.append((priority, converted))

        price_usd = 0.0
        if price_candidates:
            price_candidates.sort()
            price_usd = price_candidates[0][1]

        # --- Category ---
        if not section:
            section = "Woman"

        # --- Subcategory ---
        subcategory = subcategory_hint or "Other"

        # Try CSV-based matching on each row's product_family
        if subcategory == "Other":
            section_to_zara = {
                "Woman": "WOMAN", "Man": "MAN", "Kid": "KID", "Home": "HOME",
            }
            for r in rows:
                pf = r.get("product_family", "").strip()
                decoded_pf = urllib.parse.unquote(pf)
                _, sub = match_category(
                    section_to_zara.get(section, ""), decoded_pf, categories
                )
                if sub != "Other":
                    subcategory = sub
                    break

        # If still Other, try keyword matching on current name/description
        if subcategory == "Other":
            subcategory = infer_subcategory(name, description)

        mango_data[pid] = {
            "name": name,
            "description": description,
            "price": round(price_usd, 2),
            "category": section,
            "subcategory": subcategory,
        }

    # --- Translate non-English names/descriptions, then re-match subcategory ---
    translated = 0
    for pid, data in mango_data.items():
        changed = False
        if not is_ascii_text(data["name"]):
            data["name"] = translate_text(translator, data["name"])
            changed = True
        if not is_ascii_text(data["description"]):
            data["description"] = translate_text(translator, data["description"])
            changed = True
        if changed:
            translated += 1
            if translated % 25 == 0:
                print(f"    Translated {translated} Mango products...", flush=True)
            # Re-run keyword matching on translated text
            if data["subcategory"] == "Other":
                data["subcategory"] = infer_subcategory(
                    data["name"], data["description"]
                )

    if translated:
        print(f"    Translated {translated} Mango products total.")

    return mango_data


# =================================================================


def main():
    print("=" * 60)
    print("Generating processed_products.csv")
    print("=" * 60)

    # Step 1: Fetch exchange rates
    print("\n[1/6] Fetching exchange rates...")
    rates = get_exchange_rates()
    if rates:
        print(f"  Got {len(rates)} currency rates (1 USD = {rates.get('EUR', '?')} EUR)")

    # Step 2: Initialize translator
    print("\n[2/6] Initializing translator...")
    translator = GoogleTranslator(source='auto', target='en')
    print("  GoogleTranslator ready (auto -> en)")

    # Step 3: Load products from embeddings.csv
    print("\n[3/6] Loading products from embeddings.csv...")
    emb_products = load_embeddings_products()
    mango_count = sum(1 for v in emb_products.values() if v["source"] == "mango")
    zara_count = sum(1 for v in emb_products.values() if v["source"] == "zara")
    print(f"  Found {len(emb_products)} products ({mango_count} Mango, {zara_count} Zara)")
    print(f"  Total image references: {sum(len(v['images']) for v in emb_products.values())}")

    # Step 4: Load categories
    print("\n[4/6] Loading clothing categories...")
    categories = load_categories()
    print(f"  Loaded {len(categories)} category/subcategory mappings")

    # Step 5: Load Zara + Mango product metadata (with translation)
    print("\n[5/6] Loading Zara product metadata...")
    zara_data = load_zara_products(emb_products, categories, rates, translator)
    print(f"  Matched {len(zara_data)}/{zara_count} Zara products")

    print("\n[6/6] Loading Mango product metadata...")
    mango_data = load_mango_products(emb_products, categories, rates, translator)
    print(f"  Matched {len(mango_data)}/{mango_count} Mango products")

    # Build final product list, skipping Home/Other categories
    print("\nBuilding product list (excluding Home & Other categories)...")
    all_products = []
    skipped = 0

    for product_folder, info in sorted(emb_products.items()):
        source = info["source"]
        images = sorted(info["images"])

        if source == "zara" and product_folder in zara_data:
            meta = zara_data[product_folder]
        elif source == "mango" and product_folder in mango_data:
            meta = mango_data[product_folder]
        else:
            meta = {
                "name": f"Product {product_folder}",
                "description": "",
                "price": 0.0,
                "category": "Other",
                "subcategory": "Other",
            }

        # Excludem produsele non-vestimentare (Home, accesorii necategorizate)
        if meta["category"] in ("Other", "Home"):
            skipped += 1
            continue

        all_products.append({
            "product_id": product_folder,
            "meta": meta,
            "images": images,
            "source": source,
        })

    print(f"  Kept {len(all_products)} clothing products, skipped {skipped} Home/Other")

    # Write processed_products.csv with new sequential IDs
    print("\nWriting processed_products.csv...")
    columns = [
        "id", "product_id", "name", "description", "price",
        "images", "stock", "source", "category", "subcategory",
    ]

    cat_stats = defaultdict(int)
    sub_stats = defaultdict(int)
    zero_price_count = 0

    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(columns)

        for idx, prod in enumerate(all_products):
            meta = prod["meta"]
            stock = random.randint(5, 100)

            if meta["price"] == 0:
                zero_price_count += 1

            writer.writerow([
                idx,                           # id (new sequential)
                prod["product_id"],            # product_id (matches embeddings folder)
                meta["name"][:255],            # name (translated to English)
                meta["description"],           # description (translated, no newlines)
                meta["price"],                 # price in USD
                json.dumps(prod["images"]),    # images as JSON array
                stock,                         # stock
                prod["source"],                # source (mango/zara)
                meta["category"],              # category
                meta["subcategory"],           # subcategory
            ])

            cat_stats[meta["category"]] += 1
            sub_stats[(meta["category"], meta["subcategory"])] += 1

    print(f"  Wrote {len(all_products)} products (IDs 0-{len(all_products)-1})")
    if zero_price_count:
        print(f"  WARNING: {zero_price_count} products have price = $0.00")

    # Reconstruim embeddings.csv pastrand doar produsele care au trecut de filtrare
    # Daca nu facem asta, precompute_similarities.py va procesa si produse care nu mai exista in DB
    print("\nRebuilding embeddings.csv (removing excluded products)...")
    kept_product_ids = {p["product_id"] for p in all_products}
    emb_kept = 0
    emb_removed = 0

    # Read original embeddings
    emb_rows = []
    with open(EMBEDDINGS_CSV, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        emb_header = next(reader)
        for row in reader:
            image_path = row[0]
            parts = image_path.split("/")
            product_folder = parts[2]
            if product_folder in kept_product_ids:
                emb_rows.append(row)
                emb_kept += 1
            else:
                emb_removed += 1

    # Write filtered embeddings
    with open(EMBEDDINGS_CSV, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(emb_header)
        writer.writerows(emb_rows)

    print(f"  Kept {emb_kept} image rows, removed {emb_removed}")

    # Summary
    print(f"\n{'=' * 60}")
    print(f"DONE!")
    print(f"  processed_products.csv: {len(all_products)} products")
    print(f"  embeddings.csv: {emb_kept} image rows")
    print(f"  Removed: {skipped} Home/Other products ({emb_removed} image rows)")
    print(f"\n  Category distribution:")
    for cat, count in sorted(cat_stats.items()):
        print(f"    {cat}: {count}")
    print(f"\n  Subcategory distribution:")
    for (cat, sub), count in sorted(sub_stats.items()):
        print(f"    {cat} / {sub}: {count}")


if __name__ == "__main__":
    main()
