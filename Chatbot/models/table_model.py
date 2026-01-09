from pathlib import Path

class TableModel:
    def __init__(self, table_service):
        self.table_service = table_service
        self.df = None
        self.table_name = "data"

    def reset(self):
        self.df = None

    def load(self, path: Path):
        self.df, _ = self.table_service.load_table(path, self.table_name)

    def is_loaded(self) -> bool:
        return self.df is not None

    def schema(self) -> str:

        if self.df is None:
            return "No table loaded."
        return "\n".join([f"- {c}" for c in self.df.columns])

    def head(self, n=5) -> str:
        if self.df is None:
            return "No table loaded."
        return str(self.df.head(n))
    
    def export_to_csv(self, output_path: Path) -> bool:
        """Export current DataFrame to CSV"""
        if self.df is None:
            return False
        try:
            self.df.to_csv(output_path, index=False)
            return True
        except Exception:
            return False
    
    def export_to_excel(self, output_path: Path) -> bool:
        """Export current DataFrame to Excel"""
        if self.df is None:
            return False
        try:
            self.df.to_excel(output_path, index=False)
            return True
        except Exception:
            return False