import os
import csv
import torch
import sys
import ast
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from PIL import Image

# Make sure we can import from current directory
sys.path.append(os.getcwd())

from trendyol import get_embeddings
import torch.nn.functional as F

# Configuration
EMBEDDINGS_CSV = os.path.join('datasets', 'embeddings.csv')
PRODUCTS_CSV = os.path.join('datasets', 'processed_products.csv')
TARGET_CATEGORY = "Woman"
TARGET_SUBCATEGORY = "Dresses"


def load_products(csv_path):
    """Load processed_products.csv and build lookup maps.
    Returns:
        image_to_product: dict mapping image_path -> product_id
        product_info: dict mapping product_id -> (category, subcategory)
    """
    image_to_product = {}
    product_info = {}

    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            pid = row['product_id'].strip()
            category = row.get('category', '').strip()
            subcategory = row.get('subcategory', '').strip()
            product_info[pid] = (category, subcategory)

            # Parse the images list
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
    """Load embeddings only for images matching both category and subcategory."""
    embeddings = []
    image_paths = []
    product_ids = []

    if not os.path.exists(csv_path):
        print(f"Error: Embeddings file not found at {csv_path}")
        return None, None, None

    # Only print standard messages if not using json flag but we don't have access to args here. Let's just mute them to keep it safe. 
    # print(f"Loading embeddings for {category_filter} > {subcategory_filter}...")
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
        # print(f"No embeddings found for {category_filter} > {subcategory_filter}.")
        return None, None, None

    # print(f"Loaded {len(embeddings)} embeddings from {len(set(product_ids))} products.")
    embeddings_tensor = torch.tensor(embeddings)
    return image_paths, embeddings_tensor, product_ids


def find_similar_images(input_image_path, image_paths, embeddings_tensor, product_ids, top_k=7):
    """Find top_k similar images, deduplicated by product_id."""
    try:
        input_emb = get_embeddings(input_image_path)
        input_emb = F.normalize(input_emb, p=2, dim=1)
        embeddings_tensor = F.normalize(embeddings_tensor, p=2, dim=1)
        embeddings_tensor = embeddings_tensor.to(input_emb.device)

        # Cosine similarity: (1, 512) x (N, 512).T -> (1, N)
        similarities = torch.mm(input_emb, embeddings_tensor.t()).squeeze()

        # Sort all by score descending
        scores, indices = torch.sort(similarities, descending=True)

        # Figure out the input product_id so we can skip it
        norm_input = input_image_path.replace('\\', '/')
        # Try to extract product_id from path: datasets/{source}/{product_id}/...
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

            # Skip the input product itself
            if pid == input_pid:
                continue
            # Skip already-seen products (dedup)
            if pid in seen_products:
                continue

            seen_products.add(pid)
            results.append((image_paths[idx], score.item(), pid))

            if len(results) >= top_k:
                break

        return results

    except Exception as e:
        print(f"Error processing input image: {e}")
        return []


import argparse
import json

def plot_results(input_image_path, results):
    """Plot input image + top similar images (2 rows x 4 cols)."""
    # Only import matplotlib when plotting is actually requested to avoid backend issues
    import matplotlib.pyplot as plt
    import matplotlib.image as mpimg

    plt.figure(figsize=(15, 8))

    # Plot input image
    plt.subplot(2, 4, 1)
    try:
        img = mpimg.imread(input_image_path)
        plt.imshow(img)
        plt.title("Input Image")
        plt.axis('off')
    except:
        plt.text(0.5, 0.5, "Image not found", ha='center')
        plt.axis('off')

    # Plot similar images
    for i, (path, score, pid) in enumerate(results):
        plt.subplot(2, 4, i + 2)
        try:
            full_path = path
            if not os.path.exists(full_path):
                full_path = os.path.join('datasets', 'images', os.path.basename(path))

            if os.path.exists(full_path):
                img = mpimg.imread(full_path)
                plt.imshow(img)
                plt.title(f"Score: {score:.4f}\n(pid: {pid})")
            else:
                plt.text(0.5, 0.5, "Image not found", ha='center')

            plt.axis('off')
        except Exception as e:
            plt.text(0.5, 0.5, "Error loading", ha='center')
            plt.axis('off')

    plt.tight_layout()
    plt.show()


def main():
    parser = argparse.ArgumentParser(description="Find similar images.")
    parser.add_argument("input_path", type=str, nargs="?", default=r"datasets\zara\204848336\4101010800_6_1_1.jpg", help="Path to the query image")
    parser.add_argument("--json", action="store_true", help="Output results as JSON array of product IDs")
    parser.add_argument("--category", type=str, default="", help="Category filter")
    parser.add_argument("--subcategory", type=str, default="", help="Subcategory filter")
    args = parser.parse_args()

    input_path = os.path.normpath(args.input_path)

    # Load product metadata
    image_to_product, product_info = load_products(PRODUCTS_CSV)
    
    if not args.json:
        print(f"Loaded {len(product_info)} products, {len(image_to_product)} image mappings.")

    # Load embeddings filtered to target category + subcategory
    image_paths, embeddings_tensor, product_ids = load_embeddings(
        EMBEDDINGS_CSV, image_to_product, product_info, args.category, args.subcategory
    )
    if image_paths is None:
        if args.json:
            print(json.dumps([]))
        return

    results = find_similar_images(input_path, image_paths, embeddings_tensor, product_ids)

    if args.json:
        # Output raw json array of product IDs
        detected_pids = [pid for path, score, pid in results]
        print(json.dumps(detected_pids))
        return

    label = f"{args.category} > {args.subcategory}"
    print(f"\nTop {len(results)} similar {label} (unique products):")
    for path, score, pid in results:
        print(f"  {path} (product: {pid}, score: {score:.4f})")

    plot_results(input_path, results)


if __name__ == "__main__":
    main()
