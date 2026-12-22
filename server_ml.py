import os
import csv
import ast
import json
import torch
import torch.nn.functional as F
from flask import Flask, request, jsonify
from flask_cors import CORS
from trendyol import get_embeddings

app = Flask(__name__)
CORS(app)

PRODUCTS_CSV = os.path.join('datasets', 'processed_products.csv')
EMBEDDINGS_CSV = os.path.join('datasets', 'embeddings.csv')

# Alternativa la search.py: un server Flask persistent care tine embedding-urile in RAM
# Avantaj: nu reincarca modelul si CSV-ul la fiecare cerere (mult mai rapid)
# Dezavantaj: necesita un proces Flask rulat separat in background
print("---- INITIALIZING ML PERSISTENT SERVER ----")
print("Loading product metadata into memory...")

# 1. Incarcam metadatele produselor in RAM la startup - nu le mai citim la fiecare cerere
IMAGE_TO_PRODUCT = {}
PRODUCT_INFO = {}

if os.path.exists(PRODUCTS_CSV):
    with open(PRODUCTS_CSV, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            pid = row['product_id'].strip()
            cat = row.get('category', '').strip()
            subcat = row.get('subcategory', '').strip()
            PRODUCT_INFO[pid] = (cat, subcat)
            
            try:
                images = ast.literal_eval(row.get('images', '[]'))
                for img_path in images:
                    norm_path = img_path.replace('\\', '/')
                    IMAGE_TO_PRODUCT[norm_path] = pid
            except:
                pass

print("Loading complete embeddings into memory. This takes a few seconds...")
ALL_IMAGE_PATHS = []
ALL_PRODUCT_IDS = []
embeddings_list = []

if os.path.exists(EMBEDDINGS_CSV):
    with open(EMBEDDINGS_CSV, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            path = row['image_path'].replace('\\', '/')
            pid = IMAGE_TO_PRODUCT.get(path)
            
            # Basic validation
            if not pid or pid not in PRODUCT_INFO:
                continue
                
            try:
                emb_list = ast.literal_eval(row['output_embeddings'])
                embeddings_list.append(emb_list)
                ALL_IMAGE_PATHS.append(path)
                ALL_PRODUCT_IDS.append(pid)
            except:
                continue

if len(embeddings_list) > 0:
    ALL_EMBEDDINGS_TENSOR = torch.tensor(embeddings_list)
    # Normalizam O SINGURA DATA la pornire - nu la fiecare cerere
    ALL_EMBEDDINGS_TENSOR = F.normalize(ALL_EMBEDDINGS_TENSOR, p=2, dim=1)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    ALL_EMBEDDINGS_TENSOR = ALL_EMBEDDINGS_TENSOR.to(device)  # pe GPU daca exista
else:
    ALL_EMBEDDINGS_TENSOR = None
    
print(f"Server Ready! Kept {len(ALL_IMAGE_PATHS)} item embeddings persistently in RAM.")
print("--------------------------------")


@app.route('/search', methods=['POST'])
def search():
    """
    Accepts JSON: {"image_path": "d:/xampp/htdocs/user/uploads/....jpg", "category": "", "subcategory": ""}
    Returns JSON: ["204848336", "311283217", ...]
    """
    if ALL_EMBEDDINGS_TENSOR is None:
        return jsonify({'error': 'Backend tensor not loaded. Check embeddings.csv.'}), 500
        
    data = request.json
    if not data or 'image_path' not in data:
        return jsonify({'error': 'No image_path provided in JSON payload.'}), 400
        
    filepath = data['image_path']
    if not os.path.exists(filepath):
        return jsonify({'error': f'Image file not found on disk: {filepath}'}), 400
        
    try:
        # Generam embedding-ul pentru imaginea uploadata (singurul calcul per cerere)
        input_emb = get_embeddings(filepath)
        input_emb = F.normalize(input_emb, p=2, dim=1)

        # Comparam cu toti vectorii din catalog dintr-o singura operatie matriceala
        similarities = torch.mm(input_emb, ALL_EMBEDDINGS_TENSOR.t()).squeeze()

        scores, indices = torch.sort(similarities, descending=True)

        # Deduplicam: un produs are mai multe imagini, vrem produse unice
        seen_products = set()
        detected_pids = []
        
        for idx in indices:
            idx = idx.item()
            pid = ALL_PRODUCT_IDS[idx]
            
            if pid not in seen_products:
                seen_products.add(pid)
                detected_pids.append(pid)
                
            if len(detected_pids) >= 7:
                break
                
        return jsonify(detected_pids)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    # Start the Flask microservice
    app.run(host='127.0.0.1', port=5000)
