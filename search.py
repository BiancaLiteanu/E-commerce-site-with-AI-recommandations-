# Acest script e apelat de upload_and_search.php prin shell_exec()
# Primeste calea imaginii uploadate ca argument si returneaza JSON cu product ID-uri similare
import os
import csv
import torch
import sys
import ast
import json
import warnings

warnings.filterwarnings("ignore")

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from trendyol import get_embeddings
    import torch.nn.functional as F
except ImportError as e:
    print(json.dumps({"error": f"Import error: {str(e)}. Make sure torch and trendyol are accessible."}))
    sys.exit(1)

# Configuration
EMBEDDINGS_CSV = os.path.join('datasets', 'embeddings.csv')
PRODUCTS_CSV = os.path.join('datasets', 'processed_products.csv')

def load_products(csv_path):
    image_to_product = {}
    product_info = {}
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            pid = row['product_id'].strip()
            category = row.get('category', '').strip()
            subcategory = row.get('subcategory', '').strip()
            product_info[pid] = (category, subcategory)
            
            images_str = row.get('images', '[]')
            try:
                images = ast.literal_eval(images_str)
                for img_path in images:
                    norm_path = img_path.replace('\\', '/')
                    image_to_product[norm_path] = pid
            except:
                continue
    return image_to_product, product_info

def load_embeddings(csv_path, image_to_product, product_info, category_filter, subcategory_filter):
    embeddings = []
    image_paths = []
    product_ids = []

    if not os.path.exists(csv_path):
        return None, None, None

    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            path = row['image_path'].replace('\\', '/')
            pid = image_to_product.get(path)

            if pid is None:
                continue
            info = product_info.get(pid)
            if info is None:
                continue
            cat, subcat = info
            if category_filter and cat != category_filter:
                continue
            if subcategory_filter and subcat != subcategory_filter:
                continue

            emb_str = row['output_embeddings']
            try:
                emb_list = ast.literal_eval(emb_str)
                embeddings.append(emb_list)
                image_paths.append(path)
                product_ids.append(pid)
            except:
                continue

    if not embeddings:
        return None, None, None

    # Convertim lista de liste in tensor PyTorch pentru operatii vectorizate
    embeddings_tensor = torch.tensor(embeddings)
    return image_paths, embeddings_tensor, product_ids

def find_similar_images(input_image_path, image_paths, embeddings_tensor, product_ids, top_k=7):
    try:
        # Generam embedding-ul pentru imaginea uploadata de user
        input_emb = get_embeddings(input_image_path)
        input_emb = F.normalize(input_emb, p=2, dim=1)
        embeddings_tensor = F.normalize(embeddings_tensor, p=2, dim=1)
        embeddings_tensor = embeddings_tensor.to(input_emb.device)

        # (1, 512) x (N, 512).T = (1, N) → similaritatea fata de fiecare imagine din catalog
        similarities = torch.mm(input_emb, embeddings_tensor.t()).squeeze()
        scores, indices = torch.sort(similarities, descending=True)

        norm_input = input_image_path.replace('\\', '/')
        input_pid = None
        parts = norm_input.replace('\\', '/').split('/')
        for i, part in enumerate(parts):
            if part in ('mango', 'zara') and i + 1 < len(parts):
                input_pid = parts[i + 1]
                break

        results = []
        seen_products = set()

        for score, idx in zip(scores, indices):
            idx = idx.item()
            pid = product_ids[idx]

            if pid == input_pid:
                continue  # sarim produsul din care provine imaginea uploadata
            if pid in seen_products:
                continue  # deduplicare - un produs poate aparea de mai multe ori (imagini multiple)

            seen_products.add(pid)
            results.append((image_paths[idx], score.item(), pid))

            if len(results) >= top_k:
                break

        return results

    except Exception as e:
        # Error during prediction
        return []

def main():
    # argv[1] = calea imaginii, argv[2] = category, argv[3] = subcategory (optionale)
    if len(sys.argv) < 2:
        print(json.dumps({"error": "No image path provided."}))
        sys.exit(1)

    input_path = os.path.normpath(sys.argv[1])

    category_filter = ""
    subcategory_filter = ""
    if len(sys.argv) >= 3:
        category_filter = sys.argv[2]
    if len(sys.argv) >= 4:
        subcategory_filter = sys.argv[3]

    # Ne mutam in directorul proiectului ca caile relative (datasets/) sa functioneze
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    image_to_product, product_info = load_products(PRODUCTS_CSV)
    
    image_paths, embeddings_tensor, product_ids = load_embeddings(
        EMBEDDINGS_CSV, image_to_product, product_info, category_filter, subcategory_filter
    )
    
    if image_paths is None:
        print(json.dumps([]))
        return

    results = find_similar_images(input_path, image_paths, embeddings_tensor, product_ids)

    detected_pids = [pid for path, score, pid in results]
    
    # Print exactly the JSON output so PHP can grab it purely
    print(json.dumps(detected_pids))

if __name__ == "__main__":
    main()
