"""
services/chart_to_table_service.py

Chart → Table extraction with anti-hallucination guardrails.

Key behaviors:
- Image preprocessing (upscale + contrast + sharpen) to improve OCR/vision.
- Two-pass extraction:
    PASS A: transcribe ONLY visible chart text (title/axes/ticks/legend) — no guessing.
    PASS B: extract data constrained by PASS A; if values require inference, mark estimated=true.
- Strict abstention:
    - Title MUST be null unless explicitly visible.
    - If something can't be read confidently, use null and explain in notes.
- Lightweight validation + one retry if output is incomplete.

Drop-in replacement for your existing ChartToTableService.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
import json

import pandas as pd
from PIL import Image, ImageEnhance, ImageFilter


class ChartToTableService:
    def __init__(self, openai_service):
        self.openai = openai_service

    def extract_data_from_chart(self, image: Image.Image, chart_index: int = 1) -> Optional[pd.DataFrame]:
        print(f"  📊 Extracting data from chart {chart_index}...")

        try:
            prepped = self._prep_chart_image(image)

            # PASS A: transcribe visible chart text (no inference)
            pass_a_prompt = self._prompt_pass_a_text_only()
            pass_a_raw = self._call_vision_api(prepped, pass_a_prompt)
            text_payload = self._safe_json_load(pass_a_raw)

            if not isinstance(text_payload, dict):
                return self._single_pass_fallback(prepped, chart_index)

            # PASS B: extract data constrained by PASS A transcription
            pass_b_prompt = self._prompt_pass_b_extract(text_payload)
            pass_b_raw = self._call_vision_api(prepped, pass_b_prompt)
            data_payload = self._safe_json_load(pass_b_raw)

            # Validate and retry once if weak/invalid
            if not self._looks_valid(data_payload):
                retry_prompt = self._prompt_retry(text_payload)
                retry_raw = self._call_vision_api(prepped, retry_prompt)
                data_payload = self._safe_json_load(retry_raw)

            df = self._payload_to_dataframe(data_payload, chart_index)
            if df is None or df.empty:
                print("    ⚠️  Could not extract structured data")
                return None

            print(f"    ✅ Extracted {len(df)} rows × {len(df.columns)} columns")
            return df

        except Exception as e:
            print(f"    ❌ Error extracting data: {e}")
            return None

    # -----------------------------
    # Image preprocessing
    # -----------------------------
    def _prep_chart_image(self, img: Image.Image) -> Image.Image:
        img = img.convert("RGB")

        # Upscale helps axis ticks & legend text a lot
        scale = 3
        img = img.resize((img.width * scale, img.height * scale), Image.Resampling.LANCZOS)

        # Improve contrast/sharpness
        img = ImageEnhance.Contrast(img).enhance(1.6)
        img = ImageEnhance.Sharpness(img).enhance(2.0)

        # Mild unsharp mask
        img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=180, threshold=2))
        return img

    # -----------------------------
    # Prompts
    # -----------------------------
    def _prompt_pass_a_text_only(self) -> str:
        return """You are reading a chart/graph image.

TASK (PASS A): TRANSCRIBE ONLY the text you can clearly see.
Do NOT infer or estimate any data values.

Return ONLY valid JSON in this exact schema:
{
  "title": "string or null",
  "chart_type_guess": "bar|line|pie|scatter|histogram|stacked_bar|area|box|other|unclear",
  "x_axis_label": "string or null",
  "y_axis_label": "string or null",
  "x_ticks": ["..."] or [],
  "y_ticks": ["..."] or [],
  "legend": ["..."] or [],
  "notes": "brief notes about anything unclear"
}

STRICT RULES:
- IMPORTANT: Set "title": null unless a title is explicitly written in the image. Do NOT invent a title.
- If any text is unreadable, use null (for fields) or [] (for lists) and explain in "notes".
- Output JSON only. No markdown. No extra text.
"""

    def _prompt_pass_b_extract(self, pass_a: Dict[str, Any]) -> str:
        anchor = json.dumps(pass_a, ensure_ascii=False)

        return f"""You are reading a chart/graph image.

TASK (PASS B): Extract the chart's data WITHOUT making anything up.

You already transcribed visible text (axes/ticks/legend/title). Use it as constraints:
TRANSCRIBED_TEXT = {anchor}

ABSOLUTE RULES:
- Use ONLY categories/series that are visible in the chart.
- Use ONLY numeric values that are either explicitly labeled OR can be carefully estimated using axis ticks.
- If a value is estimated from bar height/line position, set "estimated": true.
- If you cannot read/estimate confidently, output null and explain why in "notes".
- Do NOT invent a chart title. Use the transcribed title or null.
- Output ONLY valid JSON (no markdown).

Return ONE of these formats:

PIE:
{{
  "chart_type": "pie",
  "title": "string or null",
  "data": [
    {{"category": "string", "value": number|null, "unit": "%"|null, "estimated": false}}
  ],
  "notes": "string"
}}

BAR/COLUMN:
{{
  "chart_type": "bar",
  "title": "string or null",
  "x_axis": "string or null",
  "y_axis": "string or null",
  "data": [
    {{"category": "string", "value": number|null, "unit": "string or null", "estimated": true|false}}
  ],
  "notes": "string"
}}

LINE:
{{
  "chart_type": "line",
  "title": "string or null",
  "x_axis": "string or null",
  "y_axis": "string or null",
  "series": [
    {{
      "name": "string",
      "data": [
        {{"x": "string", "y": number|null, "unit": "string or null", "estimated": true|false}}
      ]
    }}
  ],
  "notes": "string"
}}

STACKED BAR (values per category):
{{
  "chart_type": "stacked_bar",
  "title": "string or null",
  "categories": ["Cat1", "Cat2"],
  "series": [
    {{"name": "string", "values": [number|null, number|null], "unit": "string or null", "estimated": true|false}}
  ],
  "notes": "string"
}}

HISTOGRAM:
{{
  "chart_type": "histogram",
  "title": "string or null",
  "x_axis": "string or null",
  "y_axis": "string or null",
  "data": [
    {{"bin": "string", "frequency": number|null, "estimated": true|false}}
  ],
  "notes": "string"
}}

If you cannot extract meaningful data, return:
{{"chart_type":"unclear","error":"reason"}}
"""

    def _prompt_retry(self, pass_a: Dict[str, Any]) -> str:
        anchor = json.dumps(pass_a, ensure_ascii=False)
        return f"""Your last output was incomplete or likely unsupported.

Try again carefully. Do NOT guess.

TRANSCRIBED_TEXT = {anchor}

Rules:
- Output ONLY JSON. No markdown.
- Do NOT invent titles, categories, series, or numbers.
- If a value must be inferred, set estimated=true.
- If you cannot read/estimate confidently, use null and explain in notes.

Return the same JSON formats as before.
"""

    def _prompt_single_pass(self) -> str:
        return """Extract chart data as JSON.

ABSOLUTE RULES:
- Do NOT invent titles, categories, series, or numbers.
- If a value must be inferred using axis ticks, set estimated=true.
- If you cannot read/estimate confidently, use null and explain why in notes.
- Output ONLY valid JSON (no markdown).

Return one of: pie, bar, line, stacked_bar, histogram.
If unclear: {"chart_type":"unclear","error":"..."}.
"""

    # -----------------------------
    # OpenAI vision call
    # -----------------------------
    def _call_vision_api(self, image: Image.Image, prompt: str) -> str:
        if hasattr(self.openai, "_image_to_base64"):
            b64 = self.openai._image_to_base64(image)
        else:
            import base64, io
            buf = io.BytesIO()
            image.save(buf, format="PNG")
            b64 = base64.b64encode(buf.getvalue()).decode()

        resp = self.openai.client.chat.completions.create(
            model=self.openai.model,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}", "detail": "high"}},
                    ],
                }
            ],
            temperature=0.0,
            max_tokens=2000,
        )
        return resp.choices[0].message.content.strip()

    # -----------------------------
    # JSON parsing + validation
    # -----------------------------
    def _safe_json_load(self, raw: str) -> Any:
        raw = (raw or "").strip()

        if "```" in raw:
            if "```json" in raw:
                raw = raw.split("```json", 1)[1].split("```", 1)[0].strip()
            else:
                raw = raw.split("```", 1)[1].split("```", 1)[0].strip()

        first = raw.find("{")
        last = raw.rfind("}")
        if first != -1 and last != -1 and last > first:
            raw = raw[first:last + 1]

        try:
            return json.loads(raw)
        except Exception:
            return None

    def _looks_valid(self, payload: Any) -> bool:
        if not isinstance(payload, dict):
            return False
        ct = payload.get("chart_type")
        if not ct or ct == "unclear":
            return False

        if ct in ("pie", "bar", "histogram"):
            return isinstance(payload.get("data"), list) and len(payload.get("data")) >= 1

        if ct == "line":
            series = payload.get("series")
            if not (isinstance(series, list) and series):
                return False
            return any(isinstance(s.get("data"), list) and s.get("data") for s in series if isinstance(s, dict))

        if ct == "stacked_bar":
            return (
                isinstance(payload.get("categories"), list)
                and payload.get("categories")
                and isinstance(payload.get("series"), list)
                and payload.get("series")
            )

        return True

    def _single_pass_fallback(self, image: Image.Image, chart_index: int) -> Optional[pd.DataFrame]:
        raw = self._call_vision_api(image, self._prompt_single_pass())
        payload = self._safe_json_load(raw)
        return self._payload_to_dataframe(payload, chart_index)

    # -----------------------------
    # Payload → DataFrame
    # -----------------------------
    def _payload_to_dataframe(self, payload: Any, chart_index: int) -> Optional[pd.DataFrame]:
        if not isinstance(payload, dict):
            return None

        ct = payload.get("chart_type", "unknown")
        if ct == "unclear":
            print(f"    ⚠️  Chart unclear: {payload.get('error', 'unknown')}")
            return None

        if ct == "pie":
            rows = payload.get("data", []) or []
            if not rows:
                return None
            df = pd.DataFrame(rows)
            return self._decorate_df(df, chart_index, "Pie Chart", payload.get("title"), payload.get("notes"))

        if ct == "bar":
            rows = payload.get("data", []) or []
            if not rows:
                return None
            df = pd.DataFrame(rows)

            x_axis = payload.get("x_axis") or "Category"
            y_axis = payload.get("y_axis") or "Value"
            if "category" in df.columns:
                df.rename(columns={"category": x_axis}, inplace=True)
            if "value" in df.columns:
                df.rename(columns={"value": y_axis}, inplace=True)

            return self._decorate_df(df, chart_index, "Bar Chart", payload.get("title"), payload.get("notes"))

        if ct == "histogram":
            rows = payload.get("data", []) or []
            if not rows:
                return None
            df = pd.DataFrame(rows)
            if "bin" in df.columns:
                df.rename(columns={"bin": "Bin"}, inplace=True)
            if "frequency" in df.columns:
                df.rename(columns={"frequency": "Frequency"}, inplace=True)

            return self._decorate_df(df, chart_index, "Histogram", payload.get("title"), payload.get("notes"))

        if ct == "line":
            rows: List[Dict[str, Any]] = []
            x_col = payload.get("x_axis") or "X"
            y_col = payload.get("y_axis") or "Y"
            for s in payload.get("series", []) or []:
                if not isinstance(s, dict):
                    continue
                sname = s.get("name") or "Series"
                for pt in s.get("data", []) or []:
                    if not isinstance(pt, dict):
                        continue
                    rows.append(
                        {
                            "series": sname,
                            x_col: pt.get("x"),
                            y_col: pt.get("y"),
                            "unit": pt.get("unit"),
                            "estimated": pt.get("estimated", False),
                        }
                    )
            if not rows:
                return None
            df = pd.DataFrame(rows)
            return self._decorate_df(df, chart_index, "Line Graph", payload.get("title"), payload.get("notes"))

        if ct == "stacked_bar":
            categories = payload.get("categories", []) or []
            series = payload.get("series", []) or []
            if not categories or not series:
                return None

            rows: List[Dict[str, Any]] = []
            for i, cat in enumerate(categories):
                for s in series:
                    if not isinstance(s, dict):
                        continue
                    vals = s.get("values", []) or []
                    rows.append(
                        {
                            "category": cat,
                            "series": s.get("name") or "Series",
                            "value": vals[i] if i < len(vals) else None,
                            "unit": s.get("unit"),
                            "estimated": s.get("estimated", False),
                        }
                    )
            df = pd.DataFrame(rows)
            return self._decorate_df(df, chart_index, "Stacked Bar Chart", payload.get("title"), payload.get("notes"))

        return None

    def _decorate_df(self, df: pd.DataFrame, chart_index: int, chart_type: str, title: Any, notes: Any) -> pd.DataFrame:
        # Strict: title must be None if not a proper string
        title_val = title if isinstance(title, str) and title.strip() else None

        df.insert(0, "chart_id", f"Chart_{chart_index}")
        df.insert(1, "chart_type", chart_type)
        df.insert(2, "chart_title", title_val)

        if notes is not None:
            df["notes"] = str(notes)

        return df
