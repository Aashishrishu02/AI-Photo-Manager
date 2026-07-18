import cv2
import numpy as np
from PIL import Image

class QualityService:
    @staticmethod
    def analyze_quality(image_path: str) -> tuple:
        """Analyze photo quality: check sharpness/blur and return blur_score and quality_score.
        Returns:
            (blur_score, quality_score)
            - blur_score: Raw Laplacian variance (lower is more blurry).
            - quality_score: A normalized rating between 0.0 (low) and 1.0 (excellent)
                             based on sharpness, contrast, and brightness.
        """
        try:
            # Load image using OpenCV in grayscale
            img = cv2.imread(image_path)
            if img is None:
                # Try opening with PIL and converting to OpenCV format in case of exotic JPEG formats
                with Image.open(image_path) as pil_img:
                    if pil_img.mode != 'RGB':
                        pil_img = pil_img.convert('RGB')
                    img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # 1. Sharpness/Blur detection via Laplacian variance
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
            blur_score = float(laplacian_var)
            
            # 2. Contrast estimation (Standard deviation of gray levels)
            contrast = gray.std()
            
            # 3. Brightness estimation (Mean gray level)
            brightness = gray.mean()
            
            # 4. Normalize quality score between 0.0 and 1.0
            # A good image has laplacian > 200, contrast > 40, and brightness between 50 and 200
            sharpness_factor = min(1.0, blur_score / 300.0) # Cap sharpness scoring at 300
            contrast_factor = min(1.0, contrast / 80.0)
            
            # Brightness penalty if it's too dark (under 40) or overexposed (above 220)
            brightness_factor = 1.0
            if brightness < 40:
                brightness_factor = max(0.2, brightness / 40.0)
            elif brightness > 220:
                brightness_factor = max(0.2, (255 - brightness) / 35.0)
                
            # Weighted quality score
            quality_score = float((sharpness_factor * 0.5) + (contrast_factor * 0.3) + (brightness_factor * 0.2))
            
            return blur_score, quality_score
        except Exception as e:
            print(f"Error analyzing image quality for {image_path}: {e}")
            return 100.0, 0.5  # Fallback defaults
