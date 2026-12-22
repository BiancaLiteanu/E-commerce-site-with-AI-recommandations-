"""
Precompute top-K similar products per product within the same subcategory.
Outputs datasets/product_similarities.csv
"""
import os
import csv
import ast
import torch
import torch.nn.functional as F

EMBEDDINGS_CSV = os.path.join('datasets', 'embeddings.csv')
PRODUCTS_CSV = os.path.join('datasets', 'processed_products.csv')
OUTPUT_CSV = os.path.join('datasets', 'product_similarities.csv')
TOP_K = 20


def main():
    # 1. Load product metadata
    print("Loading product metadata...")
    product_info = {}       # pid -> (category, subcategory)
    product_images = {}     # pid -> list of image paths

    with open(PRODUCTS_CSV, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            pid = row['product_id'].strip()
            category = row.get('category', '').strip()
            subcategory = row.get('subcategory', '').strip()
            product_info[pid] = (category, subcategory)

            try:
                images = ast.literal_eval(row.get('images', '[]'))
                product_images[pid] = [img.replace('\\', '/') for img in images]
            except:
                product_images[pid] = []

    print(f"  {len(product_info)} products loaded.")

    # 2. Load all embeddings into a dict: image_path -> embedding list
    print("Loading embeddings...")
    image_embeddings = {}
    with open(EMBEDDINGS_CSV, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            path = row['image_path'].replace('\\', '/')
            try:
                emb = ast.literal_eval(row['output_embeddings'])
                image_embeddings[path] = emb
            except:
                continue

    print(f"  {len(image_embeddings)} image embeddings loaded.")

    # 3. Calculam un singur embedding per produs, ca medie a tuturor imaginilor sale
    # Un produs are mai multe poze (fata, spate, detaliu) - facem media ca sa reprezentam produsul in ansamblu
    print("Computing product-level embeddings...")
    product_embeddings = {}  # pid -> tensor (512,)
    skipped = 0

    for pid, img_paths in product_images.items():
        embs = []
        for path in img_paths:
            if path in image_embeddings:
                embs.append(image_embeddings[path])
        if not embs:
            skipped += 1
            continue
        avg = torch.tensor(embs).mean(dim=0)
        # Normalizam la lungime unitara (L2) ca sa putem folosi dot product ca cosine similarity
        product_embeddings[pid] = F.normalize(avg.unsqueeze(0), p=2, dim=1).squeeze(0)

    print(f"  {len(product_embeddings)} product embeddings computed ({skipped} skipped, no images).")

    # 4. Grupam produsele pe (categorie, subcategorie)
    # Comparam doar produse din aceeasi grupa - nu are sens sa comparam o rochie cu o geaca
    groups = {}  # (cat, subcat) -> list of pids
    for pid, (cat, subcat) in product_info.items():
        if pid not in product_embeddings:
            continue
        key = (cat, subcat)
        groups.setdefault(key, []).append(pid)

    print(f"  {len(groups)} category/subcategory groups.")

    # 5. For each group, compute pairwise similarities and find top-K
    print("Computing similarities per group...")
    results = []  # list of (pid, cat, subcat, similar_pid, rank, score)

    for (cat, subcat), pids in groups.items():
        n = len(pids)
        if n < 2:
            continue

        # Punem toate embedding-urile grupului intr-o matrice (N x 512)
        emb_matrix = torch.stack([product_embeddings[pid] for pid in pids])

        # Inmultire matriceala → fiecare celula (i,j) e cosine similarity intre produsul i si j
        # Functioneaza ca dot product pentru ca vectorii sunt normalizati la L2=1
        sim_matrix = torch.mm(emb_matrix, emb_matrix.t())

        # Luam top K+1 ca sa putem exclude produsul insusi (similaritate 1.0 cu sine)
        k = min(TOP_K + 1, n)  # +1 because self will be included
        scores, indices = torch.topk(sim_matrix, k=k, dim=1)

        for i in range(n):
            pid = pids[i]
            rank = 1
            for j in range(k):
                idx = indices[i, j].item()
                if idx == i:
                    continue  # skip self
                similar_pid = pids[idx]
                score = scores[i, j].item()
                results.append((pid, cat, subcat, similar_pid, rank, round(score, 6)))
                rank += 1
                if rank > TOP_K:
                    break

        print(f"  {cat} > {subcat}: {n} products")

    # 6. Write output
    print(f"Writing {len(results)} rows to {OUTPUT_CSV}...")
    with open(OUTPUT_CSV, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['product_id', 'category', 'subcategory', 'similar_product_id', 'rank', 'score'])
        for row in results:
            writer.writerow(row)

    print("Done!")


if __name__ == '__main__':
    main()
