from pathlib import Path
from typing import List, Tuple
import io

import fitz
import PyPDF2
from PIL import Image
from docx import Document

from services.ocr_services import OCRService

Image.MAX_IMAGE_PIXELS = None


def extract_docx_text(path: Path) -> str:
    doc = Document(path)
    parts = [p.text for p in doc.paragraphs if p.text.strip()]
    return "\n".join(parts)


def extract_pdf_text_and_images(path: Path) -> Tuple[str, List[Image.Image]]:
    text = []
    images = []

    pdf = fitz.open(path)
    for i, page in enumerate(pdf, 1):
        page_text = page.get_text()
        if page_text.strip():
            text.append(f"--- Page {i} ---\n{page_text}")

        for img in page.get_images():
            xref = img[0]
            pix = fitz.Pixmap(pdf, xref)
            if pix.n - pix.alpha < 4:
                img_bytes = pix.tobytes("png")
                pil_img = Image.open(io.BytesIO(img_bytes))
                
                width, height = pil_img.size
                max_dimension = 4000
                if width > max_dimension or height > max_dimension:
                    if width > height:
                        new_width = max_dimension
                        new_height = int(height * (max_dimension / width))
                    else:
                        new_height = max_dimension
                        new_width = int(width * (max_dimension / height))
                    pil_img = pil_img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                
                images.append(pil_img)
            pix = None

    return "\n".join(text), images


def extract_pdf_text_fallback(path: Path) -> str:
    text = []
    with open(path, "rb") as f:
        reader = PyPDF2.PdfReader(f)
        for i, page in enumerate(reader.pages, 1):
            content = page.extract_text()
            if content:
                text.append(f"--- Page {i} ---\n{content}")
    return "\n".join(text)


def render_pdf_to_images(pdf_path: Path, dpi: int = 200, max_dimension: int = 4000) -> List[Image.Image]:
    images: List[Image.Image] = []
    doc = fitz.open(str(pdf_path))
    zoom = dpi / 72
    matrix = fitz.Matrix(zoom, zoom)
    
    for page in doc:
        pix = page.get_pixmap(matrix=matrix, alpha=False)
        img = Image.open(io.BytesIO(pix.tobytes("png")))
        
        width, height = img.size
        if width > max_dimension or height > max_dimension:
            if width > height:
                new_width = max_dimension
                new_height = int(height * (max_dimension / width))
            else:
                new_height = max_dimension
                new_width = int(width * (max_dimension / height))
            
            img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        images.append(img)
    
    doc.close()
    return images


def ocr_scanned_pdf(pdf_path: Path, dpi: int = 200) -> str:
    ocr = OCRService()
    pages = render_pdf_to_images(pdf_path, dpi=dpi)
    all_text_parts = []
    for idx, img in enumerate(pages, start=1):
        print(f"Processing page {idx}...")
        page_text = ocr.extract_text(img)
        if page_text.strip():
            all_text_parts.append(f"--- OCR Page {idx} ---\n{page_text}")
    return "\n\n".join(all_text_parts).strip()
