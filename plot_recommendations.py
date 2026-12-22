import os
import csv
import json
import random
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.image import imread

USERS_CSV = os.path.join('datasets', 'users.csv')
BEHAVIOUR_CSV = os.path.join('datasets', 'customer_behaviour.csv')
RECOMMENDATIONS_CSV = os.path.join('datasets', 'recommendations.csv')
PRODUCTS_CSV = os.path.join('datasets', 'processed_products.csv')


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
            # Parse the images JSON array, pick the first available image
            try:
                img_list = json.loads(row['images'])
                for img_path in img_list:
                    if os.path.exists(img_path):
                        images[pid] = img_path
                        break
            except (json.JSONDecodeError, KeyError):
                pass
    return names, images


def load_user_behaviour(user_id):
    """Load all interactions for a given user, aggregated by product."""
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


def load_user_recommendations(user_id):
    recs = []
    with open(RECOMMENDATIONS_CSV, 'r', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            if int(row['user_id']) != user_id:
                continue
            recs.append({
                'product_id': row['product_id'].strip(),
                'score': float(row['score']),
                'rank': int(row['rank'])
            })
    recs.sort(key=lambda x: x['rank'])
    return recs


def load_username(user_id):
    with open(USERS_CSV, 'r', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            if int(row['id']) == user_id:
                return row['username'].strip()
    return f"User {user_id}"


def plot_comparison_grid(interacted_pids, recommended_pids, product_names,
                         product_images, title, filename):
    """Plot a 2-row x 4-col grid: top row interacted, bottom row recommended."""
    fig, axes = plt.subplots(2, 4, figsize=(16, 8))
    fig.suptitle(title, fontsize=14, fontweight='bold', y=1.0)

    row_labels = ['Interacted With', 'Recommended']
    row_colors = ['#5DADE2', '#8E44AD']
    row_pids = [interacted_pids[:4], recommended_pids[:4]]

    for row_idx in range(2):
        pids = row_pids[row_idx]
        for col_idx in range(4):
            ax = axes[row_idx][col_idx]
            if col_idx < len(pids):
                pid = pids[col_idx]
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

                ax.set_title(name, fontsize=8, pad=4)
            else:
                ax.set_visible(False)
            ax.axis('off')

        # Row label on the left side
        axes[row_idx][0].annotate(
            row_labels[row_idx], xy=(-0.15, 0.5),
            xycoords='axes fraction', fontsize=11, fontweight='bold',
            color=row_colors[row_idx], ha='right', va='center', rotation=90
        )

    plt.tight_layout(rect=[0.03, 0, 1, 0.95])
    plt.savefig(filename, dpi=150, bbox_inches='tight')
    print(f"  Saved {filename}")
    plt.show()


def main():
    user_id = random.randint(1, 20)
    username = load_username(user_id)
    product_names, product_images = load_product_info()
    behaviour = load_user_behaviour(user_id)
    recommendations = load_user_recommendations(user_id)

    interacted_pids = set(behaviour.keys())

    print(f"Selected user: {username} (ID {user_id})")
    print(f"  Products interacted with: {len(interacted_pids)}")
    print(f"  Recommendations: {len(recommendations)}")

    # ----- Figure with 2 subplots -----
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(18, 8))
    fig.suptitle(f'Recommendation Analysis for "{username}" (User {user_id})',
                 fontsize=14, fontweight='bold')

    # === Left plot: Top 15 interacted products (clicks vs purchases) ===
    sorted_behaviour = sorted(behaviour.items(),
                              key=lambda x: x[1]['clicks'] + x[1]['purchases'],
                              reverse=True)[:15]

    if sorted_behaviour:
        labels = [product_names.get(pid, pid) for pid, _ in sorted_behaviour]
        clicks = [data['clicks'] for _, data in sorted_behaviour]
        purchases = [data['purchases'] for _, data in sorted_behaviour]

        y_pos = range(len(labels))
        ax1.barh(y_pos, clicks, color='#5DADE2', label='Clicks')
        ax1.barh(y_pos, purchases, left=clicks, color='#2ECC71', label='Purchases')
        ax1.set_yticks(y_pos)
        ax1.set_yticklabels(labels, fontsize=8)
        ax1.invert_yaxis()
        ax1.set_xlabel('Count')
        ax1.set_title('Top Interacted Products (Clicks + Purchases)')
        ax1.legend(loc='lower right')
    else:
        ax1.text(0.5, 0.5, 'No interactions found', ha='center', va='center',
                 transform=ax1.transAxes, fontsize=12)
        ax1.set_title('Interacted Products')

    # === Right plot: Top 20 recommendations, color-coded by source ===
    if recommendations:
        labels = []
        scores = []
        colors = []

        for rec in recommendations:
            pid = rec['product_id']
            name = product_names.get(pid, pid)
            labels.append(f"#{rec['rank']} {name}")
            scores.append(rec['score'])
            # Color by whether the user directly interacted with this product
            if pid in interacted_pids:
                colors.append('#F39C12')   # orange = based on direct interaction
            else:
                colors.append('#8E44AD')   # purple = discovered via visual similarity

        y_pos = range(len(labels))
        bars = ax2.barh(y_pos, scores, color=colors)
        ax2.set_yticks(y_pos)
        ax2.set_yticklabels(labels, fontsize=8)
        ax2.invert_yaxis()
        ax2.set_xlabel('Recommendation Score')
        ax2.set_title('Top 20 Recommended Products')

        # Legend
        direct_patch = mpatches.Patch(color='#F39C12', label='Direct interaction')
        similar_patch = mpatches.Patch(color='#8E44AD', label='Via visual similarity')
        ax2.legend(handles=[direct_patch, similar_patch], loc='lower right')
    else:
        ax2.text(0.5, 0.5, 'No recommendations found', ha='center', va='center',
                 transform=ax2.transAxes, fontsize=12)
        ax2.set_title('Recommendations')

    plt.tight_layout()
    plt.savefig('recommendation_plot.png', dpi=150, bbox_inches='tight')
    print(f"Plot saved to recommendation_plot.png")
    plt.show()

    # ----- Image comparison: 4 interacted vs 4 recommended -----
    interacted_sorted = sorted(behaviour.items(),
                               key=lambda x: x[1]['clicks'] + x[1]['purchases'],
                               reverse=True)
    top_interacted = [pid for pid, _ in interacted_sorted[:4]]
    top_recommended = [rec['product_id'] for rec in recommendations[:4]]

    plot_comparison_grid(
        top_interacted, top_recommended, product_names, product_images,
        f'Interacted vs Recommended - "{username}" (User {user_id})',
        'comparison_grid.png'
    )


if __name__ == '__main__':
    main()
