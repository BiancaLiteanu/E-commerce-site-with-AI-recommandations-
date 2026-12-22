import os
import csv
import torch
import sys

# Make sure we can import from current directory
sys.path.append(os.getcwd())

from trendyol import get_embeddings

# Configuration
MANGO_DIR = os.path.join('datasets', 'mango')
OUTPUT_CSV = os.path.join('datasets', 'embeddings.csv')

def main():
    if not os.path.exists(MANGO_DIR):
        print(f"Error: Mango images directory not found at {MANGO_DIR}")
        return

    # Parcurgem recursiv datasets/mango/ - fiecare produs are propriul subfolder
    # Ex: datasets/mango/17005830/17005830_70.jpg
    image_files = []
    valid_extensions = ('.jpg', '.jpeg', '.png', '.webp')

    for root, dirs, files in os.walk(MANGO_DIR):
        for f in files:
            if f.lower().endswith(valid_extensions):
                image_files.append(os.path.join(root, f))
    
    total_images = len(image_files)
    print(f"Found {total_images} images to process in {MANGO_DIR}.")

    processed_count = 0
    error_count = 0

    os.makedirs(os.path.dirname(OUTPUT_CSV), exist_ok=True)

    with open(OUTPUT_CSV, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['image_path', 'output_embeddings'])

        for idx, img_path in enumerate(image_files, 1):
            # For the CSV, use relative path with forward slashes
            csv_path = img_path.replace('\\', '/')

            try:
                # Trecem imaginea prin model → tensor (1, 512)
                embedding_tensor = get_embeddings(img_path)

                # squeeze() elimina dimensiunea de batch → (512,), tolist() il face lista Python
                embedding_list = embedding_tensor.squeeze().tolist()

                # Salvam ca string in CSV - va fi citit inapoi cu ast.literal_eval()
                embedding_str = str(embedding_list)
                
                writer.writerow([csv_path, embedding_str])
                processed_count += 1
                
            except Exception as e:
                print(f"\nError processing {img_path}: {e}")
                error_count += 1

            if idx % 50 == 0:
                print(f"Processed {idx}/{total_images} images...", end='\r', flush=True)

    print(f"\nProcessing complete.")
    print(f"Embeddings saved to: {OUTPUT_CSV}")
    print(f"Total processed: {processed_count}")
    print(f"Total errors: {error_count}")

if __name__ == "__main__":
    main()
