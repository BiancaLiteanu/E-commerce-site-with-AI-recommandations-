import os
import csv
import math
from datetime import datetime
from collections import defaultdict

# ========================= Configuration =========================

W_CLICK = 1.0            # weight per click
W_PURCHASE = 3.0          # weight per purchase (3x more valuable than a click)
DECAY_LAMBDA = 0.01       # exponential decay rate per day (half-life ~69 days)
SIMILARITY_WEIGHT = 0.3   # din scorul unui produs, 30% se propaga si la produsele similare
TOP_N = 20                # cate recomandari generam per user

USERS_CSV = os.path.join('datasets', 'users.csv')
BEHAVIOUR_CSV = os.path.join('datasets', 'customer_behaviour.csv')
PRODUCTS_CSV = os.path.join('datasets', 'processed_products.csv')
SIMILARITIES_CSV = os.path.join('datasets', 'product_similarities.csv')
OUTPUT_CSV = os.path.join('datasets', 'recommendations.csv')

# =================================================================


def load_users():
    user_ids = []
    with open(USERS_CSV, 'r', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            user_ids.append(int(row['id']))
    return user_ids


def load_products():
    product_ids = set()
    with open(PRODUCTS_CSV, 'r', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            product_ids.add(row['product_id'].strip())
    return product_ids


def load_similarities():
    sims = defaultdict(list)
    with open(SIMILARITIES_CSV, 'r', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            pid = row['product_id'].strip()
            similar_pid = row['similar_product_id'].strip()
            score = float(row['score'])
            sims[pid].append((similar_pid, score))
    return sims


def compute_base_scores(reference_date):
    # Cheia e un tuplu (user_id, product_id) - asa putem stoca scorul fiecarui user per produs
    # defaultdict(float) inseamna ca orice cheie noua porneste automat de la 0.0
    user_product_scores = defaultdict(float)
    purchased_products = defaultdict(set)

    with open(BEHAVIOUR_CSV, 'r', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            uid = int(row['customer_id'])
            pid = row['product_id'].strip()
            times_clicked = int(row['times_clicked'])
            times_purchased = int(row['times_purchased'])

            # Decay pentru click: interactiunile vechi conteaza mai putin
            # Formula: e^(-lambda * zile) → scade exponential cu trecerea timpului
            if row['last_clicked'].strip():
                last_clicked = datetime.strptime(row['last_clicked'].strip(), '%Y-%m-%d %H:%M:%S')
                days_since_click = (reference_date - last_clicked).total_seconds() / 86400
                decay_click = math.exp(-DECAY_LAMBDA * max(days_since_click, 0))
            else:
                decay_click = 0

            # Decay pentru cumparare - acelasi principiu, dar cu weight mai mare (W_PURCHASE=3)
            if times_purchased > 0 and row['last_purchased'].strip():
                last_purchased = datetime.strptime(row['last_purchased'].strip(), '%Y-%m-%d %H:%M:%S')
                days_since_purchase = (reference_date - last_purchased).total_seconds() / 86400
                decay_purchase = math.exp(-DECAY_LAMBDA * max(days_since_purchase, 0))
                purchased_products[uid].add(pid)
            else:
                decay_purchase = 0

            # Scorul final combina click-uri si cumparaturi, ponderate si ajustate temporal
            score = (W_CLICK * times_clicked * decay_click) + (W_PURCHASE * times_purchased * decay_purchase)
            user_product_scores[(uid, pid)] += score

    return user_product_scores, purchased_products


def propagate_similarity(user_ids, user_product_scores, similarities, valid_products):
    for uid in user_ids:
        # Gather this user's direct scores
        direct_scores = {}
        for (u, pid), score in user_product_scores.items():
            if u == uid:
                direct_scores[pid] = score

        # Propagate to similar products
        # boost = 0.3 * scorul_produsului_original * similaritatatea_vizuala
        # acumulam in boosts separat ca un produs poate primi boost de la mai multi vecini
        boosts = defaultdict(float)
        for pid, direct_score in direct_scores.items():
            if pid in similarities:
                for similar_pid, sim_score in similarities[pid]:
                    if similar_pid in valid_products:
                        boosts[similar_pid] += SIMILARITY_WEIGHT * direct_score * sim_score

        # Adaugam boost-urile in dictionarul principal - aici scorurile cresc efectiv
        # Daca user-ul n-a interactionat direct cu similar_pid, cheia e creata automat la 0.0
        for pid, boost in boosts.items():
            user_product_scores[(uid, pid)] += boost


def main():
    reference_date = datetime.now()

    # Step 1: Load data
    print("[1/5] Loading users...")
    user_ids = load_users()
    print(f"       Loaded {len(user_ids)} users.")

    print("[2/5] Loading products and similarities...")
    valid_products = load_products()
    similarities = load_similarities()
    print(f"       Loaded {len(valid_products)} products, {sum(len(v) for v in similarities.values())} similarity pairs.")

    # Step 2: Compute decay-weighted base scores
    print("[3/5] Computing decay-weighted interaction scores...")
    user_product_scores, purchased_products = compute_base_scores(reference_date)
    print(f"       Computed scores for {len(user_product_scores)} (user, product) pairs.")

    # Step 3: Propagate via visual similarity
    print("[4/5] Propagating scores through visual similarity...")
    propagate_similarity(user_ids, user_product_scores, similarities, valid_products)

    # Step 4: Rank, filter, and write output
    print("[5/5] Ranking and writing recommendations...")
    rows = []
    row_id = 1

    for uid in sorted(user_ids):
        # Colectam toate produsele cu scor pentru acest user
        # Excludem ce a cumparat deja - nu are sens sa recomandam ce stie ca exista
        candidates = []
        for (u, pid), score in user_product_scores.items():
            if u == uid and pid not in purchased_products.get(uid, set()):
                candidates.append((pid, score))

        # Sortam descrescator si luam primele TOP_N
        candidates.sort(key=lambda x: x[1], reverse=True)
        top = candidates[:TOP_N]

        for rank, (pid, score) in enumerate(top, start=1):
            rows.append({
                'id': row_id,
                'user_id': uid,
                'product_id': pid,
                'score': round(score, 4),
                'rank': rank
            })
            row_id += 1

    # Write CSV
    fieldnames = ['id', 'user_id', 'product_id', 'score', 'rank']
    os.makedirs(os.path.dirname(OUTPUT_CSV), exist_ok=True)
    with open(OUTPUT_CSV, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nDone! Created {OUTPUT_CSV} with {len(rows)} recommendations.")
    print(f"  Users: {len(user_ids)}, up to {TOP_N} recommendations each.")
    if rows:
        scores = [r['score'] for r in rows]
        print(f"  Score range: {min(scores):.4f} - {max(scores):.4f}")


if __name__ == '__main__':
    main()
