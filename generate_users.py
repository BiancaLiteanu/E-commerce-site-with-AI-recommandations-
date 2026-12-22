import os
import csv
import random
from datetime import datetime, timedelta

def random_date(start, end):
    """Generate a random datetime between `start` and `end`."""
    delta = end - start
    random_seconds = random.randrange(int(delta.total_seconds()))
    return start + timedelta(seconds=random_seconds)

def main():
    # Genereaza 20 useri fictivi cu nume romanesti pentru date de test initiale
    # Dupa setup, userii reali sunt adaugati prin register.php
    output_csv = os.path.join('datasets', 'users.csv')
    num_users = 20

    first_names = [
        'alex', 'maria', 'andrei', 'elena', 'mihai',
        'ioana', 'stefan', 'ana', 'cristian', 'diana',
        'radu', 'laura', 'florin', 'alina', 'bogdan',
        'simona', 'vlad', 'catalina', 'dan', 'oana',
        'george', 'bianca', 'adrian', 'raluca', 'cosmin'
    ]

    last_names = [
        'pop', 'ionescu', 'popa', 'stan', 'rusu',
        'dumitru', 'marin', 'gheorghe', 'stoica', 'tudor',
        'barbu', 'moldovan', 'sandu', 'lazar', 'nistor'
    ]

    email_domains = [
        'gmail.com', 'yahoo.com', 'outlook.com', 'mail.com', 'proton.me'
    ]

    adjectives = [
        'happy', 'cool', 'fast', 'lazy', 'brave',
        'calm', 'dark', 'warm', 'wild', 'kind'
    ]

    nouns = [
        'cat', 'dog', 'sun', 'moon', 'star',
        'tree', 'fish', 'bird', 'wolf', 'bear'
    ]

    end_date = datetime.now()
    start_date = end_date - timedelta(days=730)  # accounts created in the past 2 years

    rows = []
    used_usernames = set()

    print(f"Generating {num_users} users...")
    for i in range(1, num_users + 1):
        first = random.choice(first_names)
        last = random.choice(last_names)
        suffix = random.randint(1, 99)

        username = f"{first}_{last}{suffix}"
        while username in used_usernames:
            suffix = random.randint(1, 999)
            username = f"{first}_{last}{suffix}"
        used_usernames.add(username)

        email = f"{first}.{last}{suffix}@{random.choice(email_domains)}"

        # Parola simpla doar pentru date de test - userii reali au parole hash-uite in DB
        password = f"{random.choice(adjectives)}{random.choice(nouns)}{random.randint(10, 99)}"

        created_at = random_date(start_date, end_date).strftime('%Y-%m-%d %H:%M:%S')

        rows.append({
            'id': i,
            'username': username,
            'email': email,
            'password': password,
            'created_at': created_at
        })

    fieldnames = ['id', 'username', 'email', 'password', 'created_at']

    os.makedirs(os.path.dirname(output_csv), exist_ok=True)
    with open(output_csv, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Successfully created {output_csv} with {num_users} users.")

if __name__ == '__main__':
    main()
