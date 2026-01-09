from pathlib import Path
from typing import List, Dict
from PIL import Image
from services.ocr_services import OCRService
from services.extractors import ocr_scanned_pdf

from services.extractors import (
    extract_docx_text,
    extract_pdf_text_and_images,
    extract_pdf_text_fallback,
)
from services.graphrag_service import GraphRAGService


class DocumentQAModel:
    def __init__(self, openai_service):
        self.openai = openai_service
        self.text = ""
        self.images: List[Image.Image] = []
        self.name = ""
        self.chat_history: List[Dict[str, str]] = []
        self.graph = None
        self.working_dir = None

    def load(self, path_str: str):
        path = Path(path_str)
        if not path.exists():
            raise FileNotFoundError("File not found")

        self.text = ""
        self.images = []
        self.chat_history.clear()
        self._cleanup_graph()

        suffix = path.suffix.lower()
        self.name = path.name

        if suffix in [".txt", ".md", ".py", ".js", ".html", ".css", ".json"]:
            self.text = path.read_text(encoding="utf-8")

        #elif suffix == ".pdf":
         #   try:
          #      self.text, self.images = extract_pdf_text_and_images(path)
           # except Exception:
            #    self.text = extract_pdf_text_fallback(path)
        
        elif suffix == ".pdf":
            try:
                self.text, self.images= extract_pdf_text_and_images(path)
            except Exception:
                self.text = extract_pdf_text_fallback(path)
                self.images=[]
            
            if not self.text.strip():
                self.text =ocr_scanned_pdf(path, dpi=200)
                

        elif suffix == ".docx":
            self.text = extract_docx_text(path)

        #elif suffix in [".jpg", ".jpeg", ".png"]:
         #   self.images = [Image.open(path)]
          #  self.text = f"Image file: {path.name}"

        elif suffix in [".jpg", ".jpeg", ".png"]:
            image=Image.open(path)  
            self.images = [image]

            ocr = OCRService()
            self.text = ocr.extract_text(image)
            if not self.text.strip():
                self.text = "(The OCR found no readable text in the image.)"

        else:
            raise ValueError("Unsupported file type")

        if self.text.strip():
            self.working_dir = f"./graphrag_{path.stem}"
            self.graph = GraphRAGService(self.working_dir)
            self.graph.build(self.text)

    def ask(self, question: str) -> str:
        if self.graph and not self.images:
            answer = self.graph.query(question)
        else:
            answer = self.openai.answer(
                self.name, self.text, self.images, self.chat_history, question
            )

        self.chat_history.append({"question": question, "answer": answer})
        return answer

    def info(self):
        return {
            "name": self.name,
            "text_chars": len(self.text),
            "images": len(self.images),
            "graph": bool(self.graph),
        }

    def clear(self):
        self.chat_history.clear()

    def regenerate_graph(self):
        if not self.text.strip():
            raise ValueError("No text to build graph")
        self._cleanup_graph()
        self.graph = GraphRAGService(self.working_dir)
        self.graph.build(self.text)

    def shutdown(self):
        self._cleanup_graph()

    def _cleanup_graph(self):
        if self.graph:
            self.graph.cleanup()
        self.graph = None
