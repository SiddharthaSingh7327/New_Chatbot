import os
import shutil
from fast_graphrag import GraphRAG


class GraphRAGService:
    def __init__(self, working_dir: str):
        self.working_dir = working_dir
        self.graph = None

    def build(self, text: str) -> None:
        self.graph = GraphRAG(
            working_dir=self.working_dir,
            domain="Extract key entities and relationships.",
            example_queries="Summarize the document.\nList key entities.\nExplain relationships.",
            entity_types=["Person", "Organization", "Location", "Date", "Topic", "Concept"],
        )
        self.graph.insert(text)

    def query(self, question: str) -> str:
        if not self.graph:
            raise RuntimeError("GraphRAG not initialized.")
        return self.graph.query(question).response

    def cleanup(self) -> None:
        if os.path.exists(self.working_dir):
            shutil.rmtree(self.working_dir)
