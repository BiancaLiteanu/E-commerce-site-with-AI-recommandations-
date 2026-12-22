import requests
import json

def test_api(image_path):
    url = "http://localhost/user/backend/upload_and_search.php"
    with open(image_path, "rb") as f:
        files = {"image": f}
        data = {"category": "", "subcategory": ""}
        resp = requests.post(url, files=files, data=data)
    try:
        return resp.json()
    except Exception as e:
        return {"error": str(e), "text": resp.text}

print("Running image 1...")
res1 = test_api(r"d:\xampp\htdocs\datasets\zara\204848336\4101010800_6_1_1.jpg")
print([p.get('product_id') for p in res1.get('products', [])])

print("\nRunning image 2...")
res2 = test_api(r"d:\xampp\htdocs\datasets\zara\185825174\6331030002_6_1_1.jpg")
print([p.get('product_id') for p in res2.get('products', [])])
