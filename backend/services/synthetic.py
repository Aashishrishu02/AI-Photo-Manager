import os
import random
from PIL import Image, ImageDraw

def generate_synthetic_image(category: str, output_path: str):
    """Generate a synthetic image belonging to a specific category for testing and demonstration."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    width, height = 800, 800
    if category == "Receipts":
        width, height = 400, 1000  # Long receipt format
        
    img = Image.new("RGB", (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    
    if category == "Documents":
        # Draw document layout (white page, black text lines)
        draw.rectangle([40, 40, width-40, height-40], outline=(200, 200, 200), width=2)
        draw.text((60, 60), "PASSPORT APPLICATION FORM", fill=(0, 0, 0))
        draw.text((60, 100), "Full Name: Rahul Sharma", fill=(0, 0, 0))
        draw.text((60, 140), "Document Type: Passport Photo Identification", fill=(0, 0, 0))
        for y in range(180, height - 100, 35):
            draw.line([60, y, width - 60, y], fill=(80, 80, 80), width=2)
            
    elif category == "Receipts":
        # Draw receipt layout
        draw.text((40, 40), "AMAZON RETAIL SERVICES", fill=(0, 0, 0))
        draw.text((40, 70), "Invoice #: AZ-829402", fill=(50, 50, 50))
        draw.line([20, 100, width-20, 100], fill=(0, 0, 0), width=1)
        
        items = [("Wireless Headphones", 49.99), ("USB-C Cable", 12.49), ("Laptop Stand", 29.99)]
        y = 130
        for name, price in items:
            draw.text((40, y), name, fill=(50, 50, 50))
            draw.text((width - 100, y), f"${price}", fill=(50, 50, 50))
            y += 40
            
        draw.line([20, y, width-20, y], fill=(0, 0, 0), width=1)
        draw.text((40, y + 20), "TOTAL PAID", fill=(0, 0, 0))
        draw.text((width - 100, y + 20), "$92.47", fill=(0, 0, 0))
        
    elif category == "Prescriptions":
        # Draw medical prescription
        draw.text((60, 60), "Dr. John Smith, MD", fill=(0, 0, 128))
        draw.text((60, 90), "Medical Prescription RX Only", fill=(100, 100, 100))
        draw.line([60, 120, width-60, 120], fill=(0, 0, 128), width=2)
        
        draw.text((60, 150), "Rx - Amoxicillin 500mg", fill=(200, 0, 0))
        draw.text((60, 190), "Take 1 tablet every 8 hours for 7 days.", fill=(0, 0, 0))
        
    elif category == "Travel":
        # Draw travel scenery (sky gradient, sun, mountains)
        for y in range(height):
            r = int(10 + (220 - 10) * (y / height))
            g = int(50 + (120 - 50) * (y / height))
            b = int(150 + (20 - 150) * (y / height))
            draw.line([0, y, width, y], fill=(r, g, b))
        draw.ellipse([width//2 - 60, height//2 - 100, width//2 + 60, height//2 + 20], fill=(255, 223, 0))
        draw.polygon([(0, height), (width//3, height//2), (2*width//3, height), (width, height)], fill=(34, 49, 63))
        
    elif category == "Pets":
        # Draw pet-like shape
        for y in range(height):
            draw.line([0, y, width, y], fill=(200, 220, 200))
        draw.ellipse([width//2 - 100, height//2 - 50, width//2 + 100, height//2 + 150], fill=(139, 69, 19))
        draw.ellipse([width//2 - 80, height//2 - 130, width//2 + 80, height//2 - 30], fill=(160, 82, 45))
        draw.text((width//2 - 60, height//2 - 160), "My Dog Buddy", fill=(0, 0, 0))
        
    elif category == "Selfies":
        # Draw a single face
        for y in range(height):
            draw.line([0, y, width, y], fill=(255, 224, 189))
        draw.ellipse([width//2 - 120, height//2 - 150, width//2 + 120, height//2 + 90], fill=(255, 204, 153), outline=(139, 69, 19), width=3)
        draw.ellipse([width//2 - 50, height//2 - 50, width//2 - 30, height//2 - 30], fill=(0, 0, 0))
        draw.ellipse([width//2 + 30, height//2 - 50, width//2 + 50, height//2 - 30], fill=(0, 0, 0))
        draw.arc([width//2 - 40, height//2, width//2 + 40, height//2 + 40], start=0, end=180, fill=(200, 0, 0), width=5)
        
    else:
        # Draw abstract wallpaper
        for x in range(width):
            r = int(128 + 127 * (x / width))
            draw.line([x, 0, x, height], fill=(r, 100, 200))
            
    img.save(output_path, "JPEG")
    return output_path
