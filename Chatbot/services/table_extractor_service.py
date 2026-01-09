from pathlib import Path
from typing import List, Optional
import pandas as pd
from PIL import Image

try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    PDFPLUMBER_AVAILABLE = False


class TableExtractorService:
    """
    Extracts tables from PDFs using pdfplumber (lightweight and reliable)
    """
    
    def extract_tables_from_pdf(self, pdf_path: Path) -> List[pd.DataFrame]:
        """
        Extract all tables from a PDF
        Returns list of DataFrames, one per table found
        """
        if not PDFPLUMBER_AVAILABLE:
            print("âš ï¸  pdfplumber not installed. Install with: pip install pdfplumber")
            return []
        
        tables = []
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    page_tables = page.extract_tables()
                    
                    for table_idx, table_data in enumerate(page_tables):
                        if table_data and len(table_data) > 1:
                            # Use first row as headers
                            headers = table_data[0]
                            data_rows = table_data[1:]
                            
                            # Create DataFrame
                            df = pd.DataFrame(data_rows, columns=headers)
                            
                            # Clean the DataFrame
                            df = self._clean_dataframe(df)
                            
                            if not df.empty and len(df) > 0:
                                print(f"  âœ“ Extracted table from page {page_num} ({len(df)} rows Ã— {len(df.columns)} cols)")
                                tables.append(df)
            
            if tables:
                print(f"âœ… Successfully extracted {len(tables)} table(s)")
            else:
                print("â„¹ï¸  No tables found in PDF")
                
        except Exception as e:
            print(f"âš ï¸  Table extraction failed: {e}")
            return []
        
        return tables
    
    def _clean_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean and validate extracted DataFrame"""
        if df.empty:
            return df
        
        # Remove completely empty rows and columns
        df = df.dropna(how='all', axis=0)
        df = df.dropna(how='all', axis=1)
        
        # Remove rows where all values are empty strings or None
        mask = df.astype(str).apply(lambda x: x.str.strip() if x.dtype == "object" else x)
        mask = (mask != '') & (mask != 'None')
        df = df[mask.any(axis=1)]
        
        # Clean column names
        df.columns = [str(col).strip() if col else f"Column_{i}" for i, col in enumerate(df.columns)]
        
        # Replace empty strings with None
        df = df.replace('', None)
        
        # Reset index
        df = df.reset_index(drop=True)
        
        # Try to convert numeric columns
        for col in df.columns:
            try:
                # Try converting to numeric
                df[col] = pd.to_numeric(df[col], errors='ignore')
            except:
                pass
        
        return df
    
    def has_tables(self, pdf_path: Path) -> bool:
        """Quick check if PDF contains extractable tables"""
        tables = self.extract_tables_from_pdf(pdf_path)
        return len(tables) > 0


class ChartAnalyzerService:
    """
    Analyzes charts and graphs in images/PDFs using AI
    """
    
    def __init__(self, ocr_service):
        self.ocr_service = ocr_service
    
    def analyze_chart(self, image: Image.Image) -> str:
        """
        Analyze a chart/graph and extract insights
        Uses GPT-4 Vision or Google Vision API if available
        """
        if hasattr(self.ocr_service, 'analyze_chart'):
            return self.ocr_service.analyze_chart(image)
        else:
            # Fallback to basic OCR
            text = self.ocr_service.extract_text(image)
            return f"ðŸ“Š Chart/Graph detected.\n\nExtracted text:\n{text}" if text.strip() else "ðŸ“Š Chart/Graph detected but no text extracted."
    
    def detect_chart_type(self, image: Image.Image) -> Optional[str]:
        """
        Detect if image contains a chart
        Returns: 'chart' or None
        """
        try:
            width, height = image.size
            
            # Skip very small images (likely icons or logos)
            if width < 200 or height < 200:
                return None
            
            # Check if image has reasonable aspect ratio for charts
            aspect_ratio = width / height
            if aspect_ratio < 0.5 or aspect_ratio > 3.0:
                # Too narrow or too wide, probably not a chart
                return None
            
            # Charts typically have good size
            if width > 300 and height > 300:
                # Analyze image characteristics
                try:
                    # Convert to RGB if needed
                    if image.mode != 'RGB':
                        image = image.convert('RGB')
                    
                    # Get some pixels to check color diversity
                    # Charts often have distinct colors
                    import numpy as np
                    img_array = np.array(image.resize((100, 100)))
                    unique_colors = len(np.unique(img_array.reshape(-1, img_array.shape[2]), axis=0))
                    
                    # Charts typically have moderate color diversity
                    # (not too few like text, not too many like photos)
                    if 10 < unique_colors < 2000:
                        # Try OCR to look for chart indicators
                        try:
                            text = self.ocr_service.extract_text(image).lower()
                            
                            chart_indicators = [
                                'chart', 'graph', 'plot', 'figure', 'fig',
                                '%', 'percentage', 'trend', 'data',
                                'growth', 'revenue', 'profit', 'loss',
                                'rate', 'value', 'total', 'average',
                                'year', 'month', 'quarter', 'fy',
                                '2020', '2021', '2022', '2023', '2024'
                            ]
                            
                            if any(indicator in text for indicator in chart_indicators):
                                return "chart"
                        except:
                            pass
                        
                        # Even without text, might be a chart based on size and colors
                        if width > 500 and height > 400:
                            return "chart"
                
                except Exception as e:
                    # If numpy fails, fall back to size-based detection
                    if width > 500 and height > 400:
                        return "chart"
        except:
            pass
        
        return None
