import os
import torch
from PIL import Image
from sentence_transformers import SentenceTransformer

class CLIPService:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(CLIPService, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        
        # Configure model cache paths
        model_storage = os.getenv("SENTENCE_TRANSFORMERS_HOME", "/root/.cache/sentence_transformers")
        os.makedirs(model_storage, exist_ok=True)
        
        print("Loading CLIP ViT-B-32 model...")
        self.model = SentenceTransformer('clip-ViT-B-32', device='cpu')
        print("CLIP model loaded successfully.")
        
        # Define categories and their zero-shot prompts
        self.category_prompts = {
            "Documents": "a scanned document, printed text page, white paper article, PDF scan",
            "Prescriptions": "a medical prescription, doctors prescription sheet, drug dosage list",
            "Receipts": "a grocery store receipt, invoice bill, commercial cash receipt, retail transaction voucher",
            "Travel": "a travel photo, sightseeing landmark, vacation snap, tourist destination, architectural site",
            "People": "a group portrait of friends, group photo, people gathered together in a room",
            "Pets": "a pet animal photo, cute dog, kitten, cat, domestic pet animal",
            "Food": "a photo of food, meal plate, cooking dish, delicious snack, restaurant dining, gourmet food",
            "Nature": "a nature close-up, green leaves, forest trees, plants, flower details, garden",
            "Vehicles": "a vehicle, car, motorcycle, truck, automobile, airplane, bicycle on road",
            "Screenshots": "a phone screenshot, screen capture, mobile ui screenshot, digital screen image, UI window",
            "Selfies": "a selfie photo, front-facing camera portrait, close-up face selfie",
            "Landscapes": "a wide landscape photo, mountains, sunset horizon, scenic ocean view, scenic view",
            "Family": "a family photo, parents and kids portrait, family gathering",
            "Events": "an event photo, concert stage, birthday party, wedding celebration, public gathering, ceremony",
            "Other": "an abstract graphic, computer wallpaper, default icon, uncategorized photo, random background"
        }
        
        self.category_names = list(self.category_prompts.keys())
        self.category_descriptions = list(self.category_prompts.values())
        
        print("Pre-computing category text embeddings...")
        with torch.no_grad():
            self.category_embeddings = self.model.encode(
                self.category_descriptions, 
                convert_to_tensor=True, 
                normalize_embeddings=True
            )
        print("Category text embeddings cached.")
        
        self._initialized = True

    def get_image_embedding(self, image_path_or_pil) -> list:
        """Generate a 512-dimensional vector embedding for an image."""
        try:
            if isinstance(image_path_or_pil, str):
                img = Image.open(image_path_or_pil)
            else:
                img = image_path_or_pil
                
            embedding = self.model.encode(
                img, 
                convert_to_numpy=True, 
                normalize_embeddings=True
            )
            return embedding.tolist()
        except Exception as e:
            print(f"Error generating image embedding: {e}")
            raise e

    def get_text_embedding(self, text_query: str) -> list:
        """Generate a 512-dimensional vector embedding for a text search query."""
        try:
            embedding = self.model.encode(
                text_query, 
                convert_to_numpy=True, 
                normalize_embeddings=True
            )
            return embedding.tolist()
        except Exception as e:
            print(f"Error generating text embedding: {e}")
            raise e

    def classify_image(self, image_path_or_pil) -> tuple:
        """Classify the image into one of the pre-defined categories.
        Returns:
            (category_name, confidence_score)
        """
        try:
            if isinstance(image_path_or_pil, str):
                img = Image.open(image_path_or_pil)
            else:
                img = image_path_or_pil
                
            img_emb = self.model.encode(
                img, 
                convert_to_tensor=True, 
                normalize_embeddings=True
            )
            
            # Compute similarities
            similarities = torch.matmul(self.category_embeddings, img_emb)
            
            # Softmax to get probabilities
            probabilities = torch.softmax(similarities * 100, dim=0)
            
            # Get the index of the highest probability
            max_idx = torch.argmax(probabilities).item()
            category = self.category_names[max_idx]
            confidence = probabilities[max_idx].item()
            
            return category, confidence
        except Exception as e:
            print(f"Error classifying image: {e}")
            return "Other", 0.0

# Singleton instance export
clip_service = CLIPService()
