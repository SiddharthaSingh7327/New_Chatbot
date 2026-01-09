from PIL import Image
import io
from google.cloud import vision
import pytesseract

class OCRService:
    def __init__(self, use_cloud=True):
        self.use_cloud = use_cloud
        if use_cloud:
            self.client = vision.ImageAnnotatorClient()
    
    def extract_text(self, image: Image.Image) -> str:
        if self.use_cloud:
            return self._extract_with_google(image)
        else:
            return pytesseract.image_to_string(image).strip()
    
    def _extract_with_google(self, image: Image.Image) -> str:
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        content = buffer.getvalue()
        
        vision_image = vision.Image(content=content)
        response = self.client.document_text_detection(image=vision_image)
        
        if response.error.message:
            raise Exception(f"Google Vision API error: {response.error.message}")
        if response.full_text_annotation:
            return response.full_text_annotation.text.strip()
        
        return ""
