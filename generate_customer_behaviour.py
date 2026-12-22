import os
import csv
import random
from datetime import datetime, timedelta

def random_date(start, end):
    """Generate a random datetime between `start` and `end`."""
    delta = end - start
    if delta.total_seconds() <= 0:
        return start
    random_seconds = random.randrange(int(delta.total_seconds()))
    return start + timedelta(seconds=random_seconds)

def main():
    products_csv = os.path.join('datasets', 'processed_products.csv')
    users_csv = os.path.join('datasets', 'users.csv')
    output_csv = os.path.join('datasets', 'customer_behaviour.csv')

    # Read product IDs grouped by (category, subcategory)
    products_by_subcat = {}
    subcats_by_category = {}
    if os.path.exists(products_csv):
        with open(products_csv, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                pid = row['product_id'].strip()
                category = row['category'].strip()
                subcategory = row['subcategory'].strip()
                key = (category, subcategory)
                if key not in products_by_subcat:
                    products_by_subcat[key] = []
                products_by_subcat[key].append(pid)
                if category not in subcats_by_category:
                    subcats_by_category[category] = set()
                subcats_by_category[category].add(subcategory)

    if not products_by_subcat:
        print("No products found in processed_products.csv.")
        return

    categories = sorted(subcats_by_category.keys())
    for cat in categories:
        subcats = sorted(subcats_by_category[cat])
        print(f"  {cat}: {', '.join(f'{s} ({len(products_by_subcat[(cat, s)])})' for s in subcats)}")

    # Read user IDs and their created_at dates from users.csv
    users = {}
    if os.path.exists(users_csv):
        with open(users_csv, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                uid = int(row['id'])
                created_at = datetime.strptime(row['created_at'].strip(), '%Y-%m-%d %H:%M:%S')
                users[uid] = created_at

    if not users:
        print("No users found in users.csv. Cannot generate behaviour data.")
        return

    user_ids = list(users.keys())

    # Fiecare user primeste o categorie principala si 3 subcategorii preferate
    # seed(42) = asignari deterministe - rulat de doua ori da acelasi rezultat
    random.seed(42)
    user_product_pools = {}
    min_pool_size = 50  # ensure enough products for meaningful recommendations
    print("\nUser assignments:")
    for uid in sorted(user_ids):
        category = categories[uid % len(categories)]
        # Sort subcategories by size descending so we pick from the largest first
        subcats = sorted(subcats_by_category[category],
                         key=lambda s: len(products_by_subcat[(category, s)]),
                         reverse=True)
        # Pick 3 subcategories, adding more if pool is still too small
        chosen = []
        pool = []
        for sc in random.sample(subcats, len(subcats)):
            chosen.append(sc)
            pool.extend(products_by_subcat[(category, sc)])
            if len(chosen) >= 3 and len(pool) >= min_pool_size:
                break
        user_product_pools[uid] = pool
        print(f"  User {uid} -> {category}: {', '.join(sorted(chosen))} ({len(pool)} products)")
    random.seed()  # reset seed for random generation below

    num_rows = 5000
    rows = []

    end_date = datetime.now()

    print(f"Generating {num_rows} rows of customer behaviour data...")
    for i in range(1, num_rows + 1):
        # Pick a random user from users.csv (IDs 1-20)
        customer_id = random.choice(user_ids)

        # The earliest possible date for activity is when the account was created
        account_created = users[customer_id]

        # Pick a random product from the user's assigned subcategories
        product_id = random.choice(user_product_pools[customer_id])

        # Times clicked: 1 to 10 (only items that have been clicked appear)
        times_clicked = random.randint(1, 10)

        # 80% din interactiuni sunt doar click-uri, 20% duc la cumparare - comportament realist
        if random.random() < 0.2:
            times_purchased = random.randint(1, max(1, times_clicked // 3))
        else:
            times_purchased = 0

        # Last clicked and last purchased dates (never before account creation)
        last_clicked = random_date(account_created, end_date)
        last_clicked_str = last_clicked.strftime('%Y-%m-%d %H:%M:%S')

        if times_purchased > 0:
            # Last purchased is before or equal to last clicked, but after account creation
            last_purchased = random_date(account_created, last_clicked)
            last_purchased_str = last_purchased.strftime('%Y-%m-%d %H:%M:%S')
        else:
            last_purchased_str = ''
            
        rows.append({
            'id': i,
            'customer_id': customer_id,
            'product_id': product_id,
            'times_clicked': times_clicked,
            'times_purchased': times_purchased,
            'last_clicked': last_clicked_str,
            'last_purchased': last_purchased_str
        })
        
    # Write the output to a CSV file
    fieldnames = [
        'id', 'customer_id', 'product_id', 'times_clicked', 
        'times_purchased', 'last_clicked', 'last_purchased'
    ]
    
    os.makedirs(os.path.dirname(output_csv), exist_ok=True)
    with open(output_csv, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
        
    print(f"Successfully created {output_csv} with {num_rows} records.")

if __name__ == '__main__':
    main()
