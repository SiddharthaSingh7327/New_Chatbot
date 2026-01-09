from pathlib import Path
from typing import List, Tuple, Optional
from PIL import Image
import pandas as pd

from services.extractors import (
    extract_docx_text,
    extract_pdf_text_and_images,
    extract_pdf_text_fallback,
    ocr_scanned_pdf,
)
from services.ocr_services import OCRService
from services.table_extractor_service import TableExtractorService
from services.advanced_chart_extractor import detect_and_extract_charts


class DocumentLoader:
    def __init__(self, ocr_service=None, openai_service=None):
        self.ocr_service = ocr_service or OCRService()
        self.table_extractor = TableExtractorService()
        self.openai_service = openai_service  # For chart extraction
    
    def load(self, path: Path) -> Tuple[str, List[Image.Image], str, Optional[List[pd.DataFrame]]]:
        """
        Returns:
        - text: Extracted text content
        - images: List of images found
        - name: Document name
        - tables: List of DataFrames extracted from tables AND charts
        """

        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        suffix = path.suffix.lower()
        text = ""
        images: List[Image.Image] = []
        tables: Optional[List[pd.DataFrame]] = None
        name = path.name

        if suffix in [".txt", ".md", ".py", ".js", ".html", ".css", ".json"]:
            text = path.read_text(encoding="utf-8")

        elif suffix == ".pdf":
            # Step 1: Extract structured tables from PDF
            print("🔍 Checking for structured tables in PDF...")
            extracted_tables = self.table_extractor.extract_tables_from_pdf(path)
            
            if extracted_tables:
                tables = extracted_tables
                print(f"✅ Found {len(tables)} structured table(s) in PDF")
            
            # Step 2: Extract text and images
            try:
                pdf_text, images = extract_pdf_text_and_images(path)
                if pdf_text.strip():
                    text = pdf_text
            except Exception as e:
                print(f"⚠️  Primary PDF extraction failed: {e}")
                pdf_text = extract_pdf_text_fallback(path)
                if pdf_text.strip():
                    text = pdf_text
                images = []

            # Step 3: OCR fallback for scanned PDFs (only if no text found)
            if not text.strip() and not tables:
                print("📄 Attempting OCR on scanned PDF...")
                text = ocr_scanned_pdf(path, dpi=200)
            
            # Step 4: Extract data from charts in images (NEW)
            if images and self.openai_service:
                chart_tables = detect_and_extract_charts(images, self.openai_service)
                
                if chart_tables:
                    # Combine with existing tables
                    if tables is None:
                        tables = []
                    tables.extend(chart_tables)
                    
                    # Add chart info to text for context
                    text += f"\n\n{'='*60}\n"
                    text += f"EXTRACTED CHART DATA\n"
                    text += f"{'='*60}\n"
                    text += f"Successfully extracted data from {len(chart_tables)} chart(s).\n"
                    text += "This data is now available for querying.\n\n"
                    
                    # Add summary of what was extracted
                    for i, df in enumerate(chart_tables, 1):
                        chart_title = df['chart_title'].iloc[0] if 'chart_title' in df.columns and pd.notna(df['chart_title'].iloc[0]) else f"Chart {i}"
                        chart_type = df['chart_type'].iloc[0] if 'chart_type' in df.columns else "Unknown"
                        text += f"Chart {i}: {chart_title} ({chart_type})\n"
                        text += f"  - {len(df)} data points extracted\n"
                        if 'category' in df.columns:
                            categories = df['category'].dropna().unique()
                            text += f"  - Categories: {', '.join(str(c) for c in categories[:5])}"
                            if len(categories) > 5:
                                text += f" (and {len(categories)-5} more)"
                            text += "\n"
                    
                    text += f"\n{'='*60}\n\n"

        elif suffix == ".docx":
            text = extract_docx_text(path)

        elif suffix in [".jpg", ".jpeg", ".png"]:
            image = Image.open(path)
            images = [image]

            # Try to extract chart data from image
            if self.openai_service:
                print("📊 Analyzing image for chart data...")
                chart_tables = detect_and_extract_charts([image], self.openai_service)
                
                if chart_tables:
                    tables = chart_tables
                    text = f"Chart/Graph Image: {name}\n\n"
                    text += f"✅ Successfully extracted data from chart!\n\n"
                    
                    # Add details about extracted data
                    for i, df in enumerate(chart_tables, 1):
                        chart_title = df['chart_title'].iloc[0] if 'chart_title' in df.columns and pd.notna(df['chart_title'].iloc[0]) else "Untitled Chart"
                        chart_type = df['chart_type'].iloc[0] if 'chart_type' in df.columns else "Chart"
                        text += f"{chart_type}: {chart_title}\n"
                        text += f"  - {len(df)} data points extracted\n"
                        text += f"  - Columns: {', '.join(df.columns.tolist())}\n\n"
                    
                    text += "You can now query this data using natural language or SQL commands!\n"
                else:
                    # Fallback to OCR if no chart detected
                    print("ℹ️  No chart detected, using OCR...")
                    text = self.ocr_service.extract_text(image)
                    if not text.strip():
                        text = "(OCR found no readable text in this image.)"
            else:
                # No OpenAI service, just use OCR
                text = self.ocr_service.extract_text(image)
                if not text.strip():
                    text = "(OCR found no readable text in this image.)"

        else:
            raise ValueError(f"Unsupported file type: {suffix}")

        return text, images, name, tables