"""
Advanced Chart-to-Table Extraction Service
Uses GPT-4 Vision to accurately extract data from any chart/graph image
Converts visual data into structured pandas DataFrames

ANTI-HALLUCINATION MEASURES:
- Multiple validation steps
- Strict JSON schema enforcement
- Confidence scoring
- Data point verification
- Conservative extraction (better to extract less than hallucinate)
"""

from typing import Optional, List, Tuple, Dict, Any
from PIL import Image
import pandas as pd
import json
import io
import base64


class AdvancedChartExtractor:
    """
    Extracts structured data from chart images using GPT-4 Vision
    Handles: bar charts, line graphs, pie charts, scatter plots, histograms, etc.
    """
    
    def __init__(self, openai_service):
        self.openai = openai_service
    
    def extract_chart_data(self, image: Image.Image, chart_index: int = 1) -> Optional[pd.DataFrame]:
        """
        Extract data from a chart image and return as DataFrame
        
        Args:
            image: PIL Image of the chart
            chart_index: Index number for labeling
            
        Returns:
            DataFrame with extracted chart data, or None if extraction fails
        """
        print(f"  📊 Extracting data from chart {chart_index}...")
        
        try:
            # Preprocess image for better recognition
            processed_image = self._preprocess_image(image)
            
            # Extract chart data using GPT-4 Vision
            chart_data = self._extract_with_vision(processed_image)
            
            if not chart_data:
                print(f"    ⚠️  Could not extract structured data from chart {chart_index}")
                return None
            
            # Validate extracted data
            if not self._validate_chart_data(chart_data):
                print(f"    ⚠️  Extracted data failed validation for chart {chart_index}")
                return None
            
            # Convert to DataFrame
            df = self._convert_to_dataframe(chart_data, chart_index)
            
            if df is not None and not df.empty:
                print(f"    ✅ Extracted {len(df)} data points from chart {chart_index}")
                return df
            
            return None
            
        except Exception as e:
            print(f"    ❌ Error extracting chart {chart_index}: {str(e)}")
            return None
    
    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """Enhance image quality for better chart recognition"""
        # Convert to RGB if needed
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # Resize if too small or too large
        width, height = image.size
        max_size = 2048
        
        if width > max_size or height > max_size:
            ratio = min(max_size / width, max_size / height)
            new_size = (int(width * ratio), int(height * ratio))
            image = image.resize(new_size, Image.Resampling.LANCZOS)
        elif width < 800 and height < 800:
            # Upscale small images
            scale = 2
            new_size = (width * scale, height * scale)
            image = image.resize(new_size, Image.Resampling.LANCZOS)
        
        return image
    
    def _extract_with_vision(self, image: Image.Image) -> Optional[dict]:
        """Use GPT-4 Vision to extract chart data with anti-hallucination measures"""
        
        # Convert image to base64
        buffered = io.BytesIO()
        image.save(buffered, format="PNG")
        img_base64 = base64.b64encode(buffered.getvalue()).decode()
        
        # ANTI-HALLUCINATION PROMPT with strict instructions
        prompt = """You are an expert at extracting data from charts and graphs. Your task is to extract ONLY the data that is CLEARLY VISIBLE in the image.

⚠️ CRITICAL ANTI-HALLUCINATION RULES:
1. Extract ONLY data points you can CLEARLY see and read
2. If you cannot see a value clearly, use null instead of guessing
3. If axis labels are not visible, set them to null
4. If a title is not visible, set it to null
5. Do NOT invent categories, series names, or values
6. Do NOT extrapolate or interpolate missing data
7. Do NOT assume standard patterns - only extract what you see
8. If you're uncertain about ANY value, mark it with "estimated": true
9. If the image is not a chart or too unclear, return the error format

CONFIDENCE RULES:
- Only extract if you're 80%+ confident you can read the values correctly
- Mark any estimated values with "estimated": true
- If too unclear, return error instead of guessing

Return ONLY valid JSON in this format (choose the appropriate structure):

For BAR CHARTS:
{
  "chart_type": "bar",
  "title": "exact title text or null if not visible",
  "x_label": "exact x-axis label or null",
  "y_label": "exact y-axis label or null",
  "data": [
    {"category": "exact category name", "value": number or null, "estimated": false}
  ],
  "notes": "any important observations or uncertainties"
}

For LINE GRAPHS:
{
  "chart_type": "line",
  "title": "exact title or null",
  "x_label": "exact label or null",
  "y_label": "exact label or null",
  "series": [
    {
      "name": "exact series name or null",
      "data": [
        {"x": "exact x value", "y": number or null, "estimated": false}
      ]
    }
  ],
  "notes": "observations"
}

For PIE CHARTS:
{
  "chart_type": "pie",
  "title": "exact title or null",
  "data": [
    {"category": "exact label", "value": number or null, "percentage": number or null, "estimated": false}
  ],
  "notes": "observations"
}

For GROUPED/STACKED BAR CHARTS:
{
  "chart_type": "grouped_bar",
  "title": "exact title or null",
  "categories": ["exact category names"],
  "series": [
    {"name": "exact series name", "values": [numbers or null], "estimated": false}
  ],
  "notes": "observations"
}

If NOT a chart or too unclear to extract data:
{
  "chart_type": "not_a_chart",
  "error": "specific reason: not a chart / too blurry / no visible data / etc",
  "notes": "what you see instead"
}

REMEMBER: It's better to return less data with high confidence than more data with hallucinations. When in doubt, use null or mark as estimated.

Return ONLY the JSON, no other text."""
        
        try:
            # Call GPT-4 Vision with temperature=0 for consistency
            response = self.openai.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": prompt
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{img_base64}",
                                    "detail": "high"
                                }
                            }
                        ]
                    }
                ],
                max_tokens=2000,
                temperature=0  # IMPORTANT: 0 temperature for consistency, less hallucination
            )
            
            # Parse response
            content = response.choices[0].message.content.strip()
            
            # Remove markdown code blocks if present
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
                content = content.strip()
            
            # Parse JSON
            chart_data = json.loads(content)
            
            # Check if it's a valid chart
            if chart_data.get("chart_type") == "not_a_chart":
                error = chart_data.get("error", "Unknown reason")
                print(f"    ℹ️  Not extractable: {error}")
                return None
            
            return chart_data
            
        except json.JSONDecodeError as e:
            print(f"    ⚠️  Failed to parse JSON response: {str(e)}")
            return None
        except Exception as e:
            print(f"    ⚠️  Vision extraction failed: {str(e)}")
            return None
    
    def _validate_chart_data(self, chart_data: dict) -> bool:
        """
        Validate extracted data to catch hallucinations
        Returns True if data passes validation, False otherwise
        """
        if not isinstance(chart_data, dict):
            return False
        
        chart_type = chart_data.get("chart_type")
        if not chart_type or chart_type == "not_a_chart":
            return False
        
        # Validate based on chart type
        if chart_type == "bar":
            data = chart_data.get("data", [])
            if not data or not isinstance(data, list):
                return False
            
            # Check each data point has required fields
            for item in data:
                if not isinstance(item, dict):
                    return False
                if "category" not in item or "value" not in item:
                    return False
                # Null values are okay (better than hallucinated values)
            
            return True
        
        elif chart_type == "line":
            series = chart_data.get("series", [])
            if not series or not isinstance(series, list):
                return False
            
            for s in series:
                if not isinstance(s, dict):
                    return False
                data = s.get("data", [])
                if not data or not isinstance(data, list):
                    return False
                for point in data:
                    if not isinstance(point, dict):
                        return False
                    if "x" not in point or "y" not in point:
                        return False
            
            return True
        
        elif chart_type == "pie":
            data = chart_data.get("data", [])
            if not data or not isinstance(data, list):
                return False
            
            for item in data:
                if not isinstance(item, dict):
                    return False
                if "category" not in item:
                    return False
            
            return True
        
        elif chart_type == "grouped_bar":
            categories = chart_data.get("categories", [])
            series = chart_data.get("series", [])
            
            if not categories or not series:
                return False
            if not isinstance(categories, list) or not isinstance(series, list):
                return False
            
            for s in series:
                if not isinstance(s, dict):
                    return False
                values = s.get("values", [])
                if not isinstance(values, list):
                    return False
            
            return True
        
        # Unknown chart type but has some structure
        return True
    
    def _convert_to_dataframe(self, chart_data: dict, chart_index: int) -> Optional[pd.DataFrame]:
        """Convert extracted chart data to pandas DataFrame"""
        
        chart_type = chart_data.get("chart_type", "unknown")
        title = chart_data.get("title")
        notes = chart_data.get("notes")
        
        try:
            if chart_type == "bar":
                # Simple bar chart
                data = chart_data.get("data", [])
                if not data:
                    return None
                
                df = pd.DataFrame(data)
                df.insert(0, "chart_id", f"Chart_{chart_index}")
                df.insert(1, "chart_type", "Bar Chart")
                if title:
                    df.insert(2, "chart_title", title)
                if notes:
                    df["notes"] = notes
                
                return df
            
            elif chart_type == "line":
                # Line graph
                series_list = chart_data.get("series", [])
                if not series_list:
                    return None
                
                rows = []
                for series in series_list:
                    series_name = series.get("name", "Series")
                    for point in series.get("data", []):
                        rows.append({
                            "chart_id": f"Chart_{chart_index}",
                            "chart_type": "Line Graph",
                            "chart_title": title,
                            "series": series_name,
                            "x": point.get("x"),
                            "y": point.get("y"),
                            "estimated": point.get("estimated", False)
                        })
                
                df = pd.DataFrame(rows)
                if notes:
                    df["notes"] = notes
                return df
            
            elif chart_type == "pie":
                # Pie chart
                data = chart_data.get("data", [])
                if not data:
                    return None
                
                df = pd.DataFrame(data)
                df.insert(0, "chart_id", f"Chart_{chart_index}")
                df.insert(1, "chart_type", "Pie Chart")
                if title:
                    df.insert(2, "chart_title", title)
                if notes:
                    df["notes"] = notes
                
                return df
            
            elif chart_type == "grouped_bar":
                # Grouped/stacked bar chart
                categories = chart_data.get("categories", [])
                series_list = chart_data.get("series", [])
                
                if not categories or not series_list:
                    return None
                
                rows = []
                for i, category in enumerate(categories):
                    for series in series_list:
                        series_name = series.get("name", "Series")
                        values = series.get("values", [])
                        value = values[i] if i < len(values) else None
                        
                        rows.append({
                            "chart_id": f"Chart_{chart_index}",
                            "chart_type": "Grouped Bar Chart",
                            "chart_title": title,
                            "category": category,
                            "series": series_name,
                            "value": value,
                            "estimated": series.get("estimated", False)
                        })
                
                df = pd.DataFrame(rows)
                if notes:
                    df["notes"] = notes
                return df
            
            else:
                print(f"    ⚠️  Unknown chart type: {chart_type}")
                return None
                
        except Exception as e:
            print(f"    ⚠️  DataFrame conversion failed: {str(e)}")
            return None


class ChartDetector:
    """
    Detects whether an image contains a chart worth analyzing
    Uses both heuristics and AI to minimize false positives
    """
    
    def __init__(self, openai_service):
        self.openai = openai_service
    
    def detect_chart(self, image: Image.Image) -> Tuple[bool, Optional[str]]:
        """
        Detect if image contains a chart
        
        Returns:
            (is_chart: bool, chart_type: Optional[str])
        """
        
        # Quick heuristic checks (fast, free)
        if not self._passes_heuristics(image):
            return False, None
        
        # Use Vision API for accurate detection (uses API call)
        return self._detect_with_vision(image)
    
    def _passes_heuristics(self, image: Image.Image) -> bool:
        """Fast heuristic checks to filter out obvious non-charts"""
        try:
            width, height = image.size
            
            # Skip very small images (likely icons/logos)
            if width < 150 or height < 150:
                return False
            
            # Skip extremely large images (likely photos)
            if width > 4000 or height > 4000:
                return False
            
            # Skip extreme aspect ratios (charts are usually reasonable proportions)
            aspect_ratio = width / height
            if aspect_ratio < 0.4 or aspect_ratio > 3.0:
                return False
            
            return True
            
        except Exception:
            return False
    
    def _detect_with_vision(self, image: Image.Image) -> Tuple[bool, Optional[str]]:
        """Use Vision API to detect charts - conservative approach"""
        
        try:
            # Convert image to base64
            buffered = io.BytesIO()
            # Resize for faster processing and lower cost
            img_resized = image.copy()
            img_resized.thumbnail((800, 800), Image.Resampling.LANCZOS)
            img_resized.save(buffered, format="PNG")
            img_base64 = base64.b64encode(buffered.getvalue()).decode()
            
            # Conservative detection prompt
            prompt = """Is this image a data chart or graph that can be quantitatively analyzed?

STRICT CRITERIA - Answer YES only if ALL of these are present:
1. Clear axes with numerical scales OR pie chart with segments
2. Data visualization (bars, lines, points, pie slices)
3. Readable labels or values
4. The data can be extracted into numbers

Answer NO if:
- Just a diagram or illustration without quantitative data
- A photo or screenshot
- Text-only document
- Icon, logo, or decorative element
- Too blurry/unclear to read values
- Infographic without extractable numerical data

Return ONLY JSON:
{
  "is_chart": true or false,
  "chart_type": "bar" or "line" or "pie" or "scatter" or "histogram" or "grouped_bar" or null,
  "confidence": "high" or "medium" or "low",
  "reason": "brief explanation of your decision"
}

Be conservative: when in doubt, say false."""
            
            response = self.openai.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{img_base64}",
                                    "detail": "low"  # Low detail for detection = faster + cheaper
                                }
                            }
                        ]
                    }
                ],
                max_tokens=150,
                temperature=0  # Consistent detection
            )
            
            content = response.choices[0].message.content.strip()
            
            # Parse JSON
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
                content = content.strip()
            
            result = json.loads(content)
            
            is_chart = result.get("is_chart", False)
            chart_type = result.get("chart_type")
            confidence = result.get("confidence", "low")
            
            # Additional validation: only accept high or medium confidence
            if is_chart and confidence == "low":
                print(f"    ℹ️  Chart detected but confidence too low, skipping")
                return False, None
            
            return is_chart, chart_type
            
        except Exception as e:
            print(f"    ⚠️  Chart detection failed: {str(e)}")
            # On error, assume not a chart (conservative)
            return False, None


def detect_and_extract_charts(images: List[Image.Image], openai_service, 
                               max_charts: int = 20) -> List[pd.DataFrame]:
    """
    High-level function to detect and extract data from all charts in a list of images
    
    Args:
        images: List of PIL Images
        openai_service: OpenAI service instance
        max_charts: Maximum number of charts to extract (cost control)
        
    Returns:
        List of DataFrames containing extracted chart data
    """
    
    if not images:
        return []
    
    detector = ChartDetector(openai_service)
    extractor = AdvancedChartExtractor(openai_service)
    
    extracted_tables = []
    chart_count = 0
    
    print(f"\n📊 Analyzing {len(images)} image(s) for charts...")
    
    for idx, image in enumerate(images, 1):
        # Stop if we've reached max_charts limit
        if chart_count >= max_charts:
            print(f"\n⚠️  Reached maximum chart limit ({max_charts}), stopping analysis")
            break
        
        try:
            # Detect if it's a chart
            is_chart, chart_type = detector.detect_chart(image)
            
            if is_chart:
                chart_count += 1
                print(f"  📈 Chart detected in image {idx} (type: {chart_type or 'unknown'})")
                
                # Extract data
                df = extractor.extract_chart_data(image, chart_count)
                
                if df is not None and not df.empty:
                    extracted_tables.append(df)
                    
                    # Show preview of extracted data
                    print(f"    📋 Preview: {df.shape[0]} rows × {df.shape[1]} columns")
                    if 'category' in df.columns and 'value' in df.columns:
                        # Show a sample
                        sample = df[['category', 'value']].head(3)
                        for _, row in sample.iterrows():
                            cat = row['category']
                            val = row['value']
                            if pd.notna(val):
                                print(f"       • {cat}: {val}")
        
        except Exception as e:
            print(f"  ⚠️  Error processing image {idx}: {str(e)}")
            continue
    
    if chart_count > 0:
        print(f"\n✅ Successfully extracted data from {len(extracted_tables)}/{chart_count} chart(s)")
    else:
        print(f"\nℹ️  No charts detected in images")
    
    return extracted_tables