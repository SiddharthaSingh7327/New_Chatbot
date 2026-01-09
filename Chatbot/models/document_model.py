from pathlib import Path
from typing import List, Dict, Optional
from PIL import Image
import pandas as pd

from services.document_loader import DocumentLoader
from services.graphrag_service import GraphRAGService


class DocumentModel:
    def __init__(self, openai_service, ocr_service=None):
        self.openai = openai_service
        # IMPORTANT: Pass openai_service to loader for chart extraction
        self.loader = DocumentLoader(ocr_service, openai_service)

        self.text = ""
        self.images: List[Image.Image] = []
        self.name = ""
        self.chat_history: List[Dict[str, str]] = []
        self.extracted_tables: Optional[List[pd.DataFrame]] = None

        self.graph = None
        self.working_dir = None

    def reset(self):
        self.text = ""
        self.images = []
        self.chat_history.clear()
        self.extracted_tables = None
        self._cleanup_graph()

    def load(self, path: Path, use_graphrag=True):
        self.reset()
        self.text, self.images, self.name, self.extracted_tables = self.loader.load(path)

        # Build knowledge graph only for text documents (not chart-heavy documents)
        # Skip if document is primarily charts/tables
        should_build_graph = (
            use_graphrag 
            and self.text.strip() 
            and len(self.text) < 100000
            and not (self.extracted_tables and len(self.extracted_tables) > 0)  # Skip if charts/tables extracted
        )
        
        if should_build_graph:
            print("🧠 Building knowledge graph...")
            self.working_dir = f"./graphrag_{path.stem}"
            self.graph = GraphRAGService(self.working_dir)
            self.graph.build(self.text)
        else:
            if len(self.text) >= 100000:
                print("ℹ️  Skipping knowledge graph for large document (using direct Q&A instead)")
            elif self.extracted_tables and len(self.extracted_tables) > 0:
                print("ℹ️  Document contains structured data (charts/tables) - using table query mode")

    def ask(self, question: str) -> str:
        """
        Answer questions about the document
        Uses GraphRAG for text documents, or direct Q&A for image-heavy documents
        """
        if self.graph and not self.images:
            # Use GraphRAG for pure text documents
            answer = self.graph.query(question)
        else:
            # Use direct Q&A with OpenAI (better for documents with images/charts)
            answer = self.openai.answer(
                self.name, self.text, self.images, self.chat_history, question
            )

        self.chat_history.append({"question": question, "answer": answer})
        return answer
    
    def has_tables(self) -> bool:
        """Check if document has extracted tables (including chart data)"""
        return self.extracted_tables is not None and len(self.extracted_tables) > 0
    
    def get_tables(self) -> Optional[List[pd.DataFrame]]:
        """Get extracted tables (including chart data)"""
        return self.extracted_tables

    def info(self):
        info_dict = {
            "name": self.name,
            "text_chars": len(self.text),
            "images": len(self.images),
            "graph": bool(self.graph),
        }
        
        if self.extracted_tables:
            info_dict["tables_or_charts"] = len(self.extracted_tables)
        
        return info_dict

    def shutdown(self):
        self._cleanup_graph()

    def _cleanup_graph(self):
        if self.graph:
            self.graph.cleanup()
        self.graph = None