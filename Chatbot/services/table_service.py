from pathlib import Path
from typing import Tuple, List
import sqlite3
import pandas as pd

class TableService:
    def load_table(self, path: Path, table_name: str = "data") -> Tuple[pd.DataFrame, sqlite3.Connection]:
        suffix = path.suffix.lower()
        
        try:
            if suffix == ".csv":
                df = pd.read_csv(path)
            elif suffix in [".xlsx", ".xls"]:
                df = pd.read_excel(path)
            else:
                raise ValueError(f"Unsupported table format: {suffix}\n\nSupported formats: .csv, .xlsx, .xls")
        except ImportError as e:
            error_msg = str(e).lower()
            if "openpyxl" in error_msg:
                raise ImportError(
                    f"Missing required package for .xlsx files.\n\n"
                    f"Please install:\n"
                    f"  pip install openpyxl\n\n"
                    f"Then try loading the file again."
                )
            elif "xlrd" in error_msg:
                raise ImportError(
                    f"Missing required package for .xls files.\n\n"
                    f"Please install:\n"
                    f"  pip install xlrd\n\n"
                    f"Then try loading the file again."
                )
            else:
                raise ImportError(
                    f"Missing required package for Excel files.\n\n"
                    f"For .xlsx files: pip install openpyxl\n"
                    f"For .xls files: pip install xlrd\n\n"
                    f"Original error: {e}"
                )
            raise
        
        # Clean column names
        df.columns = (
            df.columns.astype(str)
            .str.strip()                 
            .str.replace("\n", " ", regex=False)
            .str.replace("\r", " ", regex=False)        
        )
        
        # Create in-memory database
        conn = sqlite3.connect(":memory:")
        df.to_sql(table_name, conn, index=False, if_exists="replace")
        
        return df, conn
    
    def schema_text(self, df: pd.DataFrame, table_name: str = "data") -> str:
        cols = ", ".join(df.columns.astype(str).tolist())
        return f"Table name: {table_name}\nColumns: {cols}"
    
    def run_safe_select(self, conn, sql: str):
        if conn is None:
            raise ValueError("No table is loaded (SQL connection is missing).")

        sql_stripped = (sql or "").strip().rstrip(";")

        if not sql_stripped.lower().startswith("select"):
            raise ValueError("Only SELECT queries are allowed.")

        blocked = ["drop", "delete", "update", "insert", "alter", "create", "attach", "pragma", "replace"]
        lowered = sql_stripped.lower()
        if any(b in lowered for b in blocked):
            raise ValueError("Unsafe SQL detected. Only plain SELECT queries are allowed.")

        cur = conn.cursor()
        cur.execute(sql_stripped)
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description] if cur.description else []
        return cols, rows

    def format_result(self, cols, rows, max_width: int = 40, max_rows: int = 30) -> str:
        if not cols:
            return "(No columns returned)"
        if not rows:
            return "(No rows returned)"

        def clean_cell(x):
            s = "" if x is None else str(x)
            s = s.replace("\n", " ").replace("\r", " ")
            s = " ".join(s.split()) 
            if len(s) > max_width:
                s = s[: max_width - 3] + "..."
            return s

        widths = [min(max(len(str(c)), 10), max_width) for c in cols]

        header_cells = []
        for i, c in enumerate(cols):
            header_cells.append(str(c)[:widths[i]].ljust(widths[i]))
        header = " | ".join(header_cells)
        line = "-" * len(header)

        out = [header, line]

        for r in rows[:max_rows]:
            row_cells = []
            for i, cell in enumerate(r):
                row_cells.append(clean_cell(cell).ljust(widths[i]))
            out.append(" | ".join(row_cells))

        if len(rows) > max_rows:
            out.append(f"... ({len(rows)} rows total)")

        return "\n".join(out)

    def load_table_from_df(self, df, table_name: str = "data"):
        conn = sqlite3.connect(":memory:")
        df.to_sql(table_name, conn, index=False, if_exists="replace")
        return df, conn
