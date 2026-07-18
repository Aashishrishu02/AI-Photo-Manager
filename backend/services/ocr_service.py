import os
import easyocr

class OCRService:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(OCRService, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
            
        # Get custom storage dir from env or default
        model_storage = os.getenv("EASYOCR_DOWNLOAD_PATH", "/root/.cache/easyocr")
        os.makedirs(model_storage, exist_ok=True)
        
        print("Initializing EasyOCR Reader...")
        # Initialize English reader
        self.reader = easyocr.Reader(
            ['en'], 
            gpu=False, # Run on CPU by default for portability
            model_storage_directory=model_storage,
            download_enabled=False # Already downloaded during docker build
        )
        print("EasyOCR Reader initialized successfully.")
        self._initialized = True

    def extract_text(self, image_path: str) -> str:
        """Extract text from an image using EasyOCR.
        Returns:
            str: Combined extracted text or empty string.
        """
        if not os.path.exists(image_path):
            return ""
            
        try:
            # readtext returns: [([[x,y],[x,y],[x,y],[x,y]], text, confidence), ...]
            results = self.reader.readtext(image_path)
            
            # Filter and join text fragments
            text_fragments = []
            for bbox, text, conf in results:
                # Include fragments with a reasonable confidence threshold (e.g. >= 0.25)
                if conf >= 0.25:
                    text_fragments.append(text)
                    
            combined_text = " ".join(text_fragments)
            return combined_text.strip()
        except Exception as e:
            print(f"Error running OCR on {image_path}: {e}")
            return ""

# Export singleton instance
ocr_service = OCRService()
