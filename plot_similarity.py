import os
import csv
import json
import random
import matplotlib.pyplot as plt
from matplotlib.image import imread

USERS_CSV = os.path.join('datasets', 'users.csv')
BEHAVIOUR_CSV = os.path.join('datasets', 'customer_behaviour.csv')
PRODUCTS_CSV = os.path.join('datasets', 'processed_products.csv')
SIMILARITIES_CSV = os.path.join('datasets', 'product_similarities.csv')


def load_product_info():
    names = {}
    images = {}
    with open(PRODUCTS_CSV, 'r', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            pid = row['product_id'].strip()
            name = row['name'].strip()
            if len(name) > 30:
                name = name[:27] + '...'
            names[pid] = name
            try:
                img_list = json.loads(row['images'])
                for img_path in img_list:
                    if os.path.exists(img_path):
                        images[pid] = img_path
                        break
            except (json.JSONDecodeError, KeyError):
                pass
    return names, images


def load_similarities():
    """Load similarity data: product_id -> [(similar_pid, score), ...] sorted by rank."""
    sims = {}
    with open(SIMILARITIES_CSV, 'r', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            pid = row['product_id'].strip()
            similar_pid = row['similar_product_id'].strip()
            score = float(row['score'])
            if pid not in sims:
                sims[pid] = []
            sims[pid].append((similar_pid, score))
    return sims


def load_user_behaviour(user_id):
    """Load interactions for a user, aggregated by product."""
    products = {}
    with open(BEHAVIOUR_CSV, 'r', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            if int(row['customer_id']) != user_id:
                continue
            pid = row['product_id'].strip()
            clicked = int(row['times_clicked'])
            purchased = int(row['times_purchased'])
            if pid in products:
                products[pid]['clicks'] += clicked
                products[pid]['purchases'] += purchased
            else:
                products[pid] = {'clicks': clicked, 'purchases': purchased}
    return products


def load_username(user_id):
    with open(USERS_CSV, 'r', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            if int(row['id']) == user_id:
                return row['username'].strip()
    return f"User {user_id}"


def show_image(ax, pid, product_names, product_images, subtitle=None):
    """Display a product image in an axis with name as title."""
    name = product_names.get(pid, pid)
    img_path = product_images.get(pid)

    if img_path and os.path.exists(img_path):
        try:
            img = imread(img_path)
            ax.imshow(img)
        except Exception:
            ax.text(0.5, 0.5, 'Image\nunavailable', ha='center',
                    va='center', transform=ax.transAxes, fontsize=9)
    else:
        ax.text(0.5, 0.5, 'No image', ha='center', va='center',
                transform=ax.transAxes, fontsize=9, color='gray')

    title = name
    if subtitle:
        title += f'\n{subtitle}'
    ax.set_title(title, fontsize=8, pad=4)
    ax.axis('off')


def main():
    user_id = random.randint(1, 20)
    username = load_username(user_id)
    product_names, product_images = load_product_info()
    similarities = load_similarities()
    behaviour = load_user_behaviour(user_id)

    print(f"Selected user: {username} (ID {user_id})")

    # Get top 4 clicked (not purchased) products
    clicked_only = {pid: data for pid, data in behaviour.items()
                    if data['purchases'] == 0}

    if len(clicked_only) < 4:
        # Fall back to least-purchased if not enough click-only products
        sorted_all = sorted(behaviour.items(),
                            key=lambda x: (x[1]['purchases'], -x[1]['clicks']))
        top_interacted = [pid for pid, _ in sorted_all[:4]]
    else:
        sorted_clicked = sorted(clicked_only.items(),
                                key=lambda x: x[1]['clicks'], reverse=True)
        top_interacted = [pid for pid, _ in sorted_clicked[:4]]

    print(f"  Top interacted (not purchased): {top_interacted}")

    # For each interacted product, find the #1 most similar product
    top_similar = []
    for pid in top_interacted:
        if pid in similarities and similarities[pid]:
            best_pid, best_score = similarities[pid][0]  # rank 1
            top_similar.append((best_pid, best_score))
        else:
            top_similar.append((None, 0))

    # Plot: 2 rows x 4 cols
    # Top row: interacted products, Bottom row: most similar to each
    fig, axes = plt.subplots(2, 4, figsize=(16, 9))
    fig.suptitle(f'Clicked vs Most Visually Similar - "{username}" (User {user_id})',
                 fontsize=14, fontweight='bold', y=0.98)

    for col, pid in enumerate(top_interacted):
        clicks = behaviour[pid]['clicks']
        show_image(axes[0][col], pid, product_names, product_images,
                   subtitle=f'({clicks} clicks)')

        sim_pid, sim_score = top_similar[col]
        if sim_pid:
            show_image(axes[1][col], sim_pid, product_names, product_images,
                       subtitle=f'(similarity: {sim_score:.2f})')
        else:
            axes[1][col].text(0.5, 0.5, 'No similar\nproduct found',
                              ha='center', va='center',
                              transform=axes[1][col].transAxes, fontsize=9)
            axes[1][col].axis('off')

    # Row labels
    axes[0][0].annotate('Clicked', xy=(-0.15, 0.5), xycoords='axes fraction',
                        fontsize=12, fontweight='bold', color='#5DADE2',
                        ha='right', va='center', rotation=90)
    axes[1][0].annotate('Most Similar', xy=(-0.15, 0.5), xycoords='axes fraction',
                        fontsize=12, fontweight='bold', color='#8E44AD',
                        ha='right', va='center', rotation=90)

    plt.tight_layout(rect=[0.03, 0, 1, 0.94])
    plt.savefig('similarity_plot.png', dpi=150, bbox_inches='tight')
    print(f"  Saved similarity_plot.png")
    plt.show()


if __name__ == '__main__':
    main()
