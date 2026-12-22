import torch
import torch.nn as nn
import torch.nn.functional as F
import timm
import json
from safetensors.torch import load_file
from PIL import Image
import torchvision.transforms as transforms
import requests
import pillow_heif
import os

# Inregistram suportul HEIF/AVIF ca Pillow sa poata citi imaginile Mango (care sunt .avif)
pillow_heif.register_heif_opener()

# 1. Definitia arhitecturii modelului
# TYArcFaceModel = modelul Trendyol pre-antrenat pe fashion, folosit pentru a genera embeddings
class TYArcFaceModel(nn.Module):
    def __init__(self, config):
        super().__init__()
        self.config = config
        # Backbone-ul extrage trasaturi vizuale din imagine (EfficientNet sau similar)
        self.backbone = timm.create_model(
            config['backbone_name'],
            pretrained=False,
            num_classes=0
        )
        self.bn1 = nn.BatchNorm2d(config['backbone_features'])
        # Strat liniar care comprima trasaturile in vectorul final de 512 dimensiuni
        self.fc11 = nn.Linear(
            config['backbone_features'] * config['hidden_size'],
            config['embedding_dim']
        )
        self.bn11 = nn.BatchNorm1d(config['embedding_dim'])
    def forward(self, x):
        features = self.backbone.forward_features(x)
        features = self.bn1(features)
        features = features.flatten(start_dim=1)
        features = self.fc11(features)
        features = self.bn11(features)
        # Normalizam la L2=1 ca dot product sa fie echivalent cu cosine similarity
        features = F.normalize(features, p=2, dim=1)
        return features

# 2. Incarcam modelul din fisierele locale (config.json + model.safetensors)
# Modelul se incarca O SINGURA DATA la importul modulului, nu la fiecare apel
device = "cuda" if torch.cuda.is_available() else "cpu"
current_dir = os.path.dirname(os.path.abspath(__file__))
config_path = os.path.join(current_dir, 'config.json')
config = json.load(open(config_path))
model = TYArcFaceModel(config)
model_path = os.path.join(current_dir, 'model.safetensors')
state_dict = load_file(model_path)
# Filtram doar greutatile compatibile cu arhitectura noastra (ignoram layere extra din fisier)
model_keys = set(model.state_dict().keys())
filtered_state_dict = {k: v for k, v in state_dict.items() if k in model_keys}
model.load_state_dict(filtered_state_dict, strict=False)
model.to(device)
model.eval()  # mod inferenta - dezactiveaza dropout si batch norm in mod training

# 3. Transformarile aplicate imaginii inainte de a intra in model
# Modelul asteapta imagini de dimensiune fixa, normalizate cu mean/std din config
transform = transforms.Compose([
    transforms.Resize((config['input_size'], config['input_size'])),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=config['normalization']['mean'],
        std=config['normalization']['std']
    )
])

# 4. Functia principala - primeste o imagine si returneaza un tensor (1, 512)
def get_embeddings(image_path_or_url):
    """Get embeddings for a single image"""
    if image_path_or_url.startswith('http'):
        image = Image.open(requests.get(image_path_or_url, stream=True).raw).convert('RGB')
    else:
        image = Image.open(image_path_or_url).convert('RGB')
    # unsqueeze(0) adauga dimensiunea de batch: (3, H, W) → (1, 3, H, W)
    input_tensor = transform(image).unsqueeze(0).to(device)
    # torch.no_grad() dezactiveaza calculul gradientilor - mai rapid si mai putin memorie
    with torch.no_grad():
        embeddings = model(input_tensor)
    return embeddings
# 5. Example usage
if __name__ == "__main__":
    image_url = "https://example.com/product_image.jpg"  # Replace with your image
    try:
        embeddings = get_embeddings(image_url)
        print(f"Embedding shape: {embeddings.shape}")  # torch.Size([1, 512])
    except Exception as e:
        print(f"Example usage failed: {e}")

# 6. Compute similarity between two products
def compute_similarity(embedding1, embedding2):
    """Compute cosine similarity between two embeddings"""
    return F.cosine_similarity(embedding1, embedding2, dim=1)

# Example: Compare two products
# if __name__ == "__main__":
#     # embedding2 = get_embeddings("path/to/another/image.jpg")
#     # similarity_score = compute_similarity(embeddings, embedding2)
#     # print(f"Product similarity: {similarity_score.item():.4f}")