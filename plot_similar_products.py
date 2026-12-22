"""
Plot a product and its top similar products from product_similarities.csv.
Uses the first image from each product's image list.

Usage: python plot_similar_products.py <product_id>
Example: python plot_similar_products.py 17005830
"""
import os
import sys
import csv
import ast
import matplotlib.pyplot as plt
import matplotlib.image as mpimg

PRODUCTS_CSV = os.path.join('datasets', 'processed_products.csv')
SIMILARITIES_CSV = os.path.join('datasets', 'product_similarities.csv')


def load_product_data(csv_path):
    """Load all products into a dict: product_id -> row dict."""
    products = {}
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            pid = row['product_id'].strip()
            products[pid] = row
    return products


def get_first_image(product_row):
    """Get the first image path from a product's images list."""
    try:
        images = ast.literal_eval(product_row.get('images', '[]'))
        if images:
            return images[0]
    except:
        pass
    return None


def get_similar_products(csv_path, product_id):
    """Get similar products for a given product_id, sorted by rank."""
    similar = []
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row['product_id'].strip() == product_id:
                similar.append({
                    'similar_product_id': row['similar_product_id'].strip(),
                    'rank': int(row['rank']),
                    'score': float(row['score']),
                })
    similar.sort(key=lambda x: x['rank'])
    return similar


def plot_product_with_similar(product_id, products, similar, max_display=7):
    """Plot the input product + top similar products."""
    product = products.get(product_id)
    if not product:
        print(f"Product {product_id} not found in processed_products.csv")
        return

    top = similar[:max_display]
    total = 1 + len(top)
    cols = 4
    rows = (total + cols - 1) // cols

    fig, axes = plt.subplots(rows, cols, figsize=(4 * cols, 4.5 * rows))
    axes = axes.flatten()

    # Hide all axes first
    for ax in axes:
        ax.axis('off')

    # Plot input product
    img_path = get_first_image(product)
    ax = axes[0]
    if img_path and os.path.exists(img_path):
        img = mpimg.imread(img_path)
        ax.imshow(img)
    else:
        ax.text(0.5, 0.5, "No image", ha='center', va='center')
    name = product.get('name', '')[:40]
    cat = product.get('category', '')
    subcat = product.get('subcategory', '')
    ax.set_title(f"INPUT: {name}\n{cat} > {subcat}\npid: {product_id}", fontsize=9, fontweight='bold')

    # Plot similar products
    for i, entry in enumerate(top):
        ax = axes[i + 1]
        sim_pid = entry['similar_product_id']
        sim_product = products.get(sim_pid)

        if not sim_product:
            ax.text(0.5, 0.5, f"pid {sim_pid}\nnot found", ha='center', va='center')
            ax.set_title(f"#{entry['rank']} - score: {entry['score']:.4f}", fontsize=9)
            continue

        img_path = get_first_image(sim_product)
        if img_path and os.path.exists(img_path):
            img = mpimg.imread(img_path)
            ax.imshow(img)
        else:
            ax.text(0.5, 0.5, "No image", ha='center', va='center')

        name = sim_product.get('name', '')[:40]
        ax.set_title(f"#{entry['rank']} - {name}\nscore: {entry['score']:.4f} | pid: {sim_pid}", fontsize=8)

    plt.tight_layout()
    plt.show()


def main():
    """
    if len(sys.argv) < 2:
        print("Usage: python plot_similar_products.py <product_id>")
        print("Example: python plot_similar_products.py 17005830")
        return
"""
#hardcoded product_id
    product_id = "17005830"

    print("Loading products...")
    products = load_product_data(PRODUCTS_CSV)

    if product_id not in products:
        print(f"Product {product_id} not found. Available example IDs:")
        for i, pid in enumerate(products):
            print(f"  {pid}")
            if i >= 9:
                print(f"  ... ({len(products)} total)")
                break
        return

    print(f"Loading similarities for {product_id}...")
    similar = get_similar_products(SIMILARITIES_CSV, product_id)

    if not similar:
        print(f"No similarities found for product {product_id}.")
        return

    p = products[product_id]
    print(f"Product: {p.get('name', '')} ({p.get('category', '')} > {p.get('subcategory', '')})")
    print(f"Found {len(similar)} similar products. Plotting top 7...")

    plot_product_with_similar(product_id, products, similar)


if __name__ == '__main__':
    main()
