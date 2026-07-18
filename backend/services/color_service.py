import cv2
import numpy as np
from sklearn.cluster import KMeans
from PIL import Image

class ColorService:
    @staticmethod
    def extract_dominant_colors(image_path: str, num_colors: int = 3) -> list:
        """Extract dominant colors from an image using KMeans clustering.
        Returns:
            list of hex strings, e.g. ["#2f4f4f", "#a0c0d0", "#101010"]
        """
        try:
            # Open with PIL first to handle all formats
            with Image.open(image_path) as pil_img:
                # Resize to small dimension for ultra-fast clustering
                small_img = pil_img.resize((50, 50))
                # Convert to RGB numpy array
                if small_img.mode != 'RGB':
                    small_img = small_img.convert('RGB')
                pixels = np.array(small_img).reshape(-1, 3)

            # Fit KMeans to group pixels into color clusters
            kmeans = KMeans(n_clusters=num_colors, n_init=10, random_state=42)
            kmeans.fit(pixels)
            
            # Get cluster centers (RGB centroids)
            colors = kmeans.cluster_centers_
            
            # Sort colors by cluster count to rank dominance
            labels = kmeans.labels_
            counts = np.bincount(labels)
            sorted_indices = np.argsort(counts)[::-1]
            
            hex_colors = []
            for idx in sorted_indices:
                if idx < len(colors):
                    rgb = colors[idx]
                    # Convert to hex code format
                    hex_code = "#{:02x}{:02x}{:02x}".format(
                        int(clip(rgb[0])), int(clip(rgb[1])), int(clip(rgb[2]))
                    )
                    hex_colors.append(hex_code)
                    
            return hex_colors
        except Exception as e:
            print(f"Error extracting dominant colors: {e}")
            return ["#ffffff", "#000000", "#808080"]  # Fallback

def clip(val):
    return max(0, min(255, val))
