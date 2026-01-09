import re

class NL2SQLService:

    def __init__(self, openai_service):
        self.openai = openai_service

    def generate_sql(self, question: str, schema: str, table_name: str = "data") -> str:
        system = (
            "You are an expert SQL query generator. Convert natural language questions into SQLite SELECT queries.\n\n"
            "RULES:\n"
            "- Output ONLY the SQL query, no explanations or markdown\n"
            "- Must be a single SELECT query\n"
            "- Never use DROP/DELETE/UPDATE/INSERT/ALTER/CREATE\n"
            f"- Table name is: {table_name}\n"
            "- Be smart about handling casual language:\n"
            "  * 'show me' = SELECT\n"
            "  * 'top 5' = LIMIT 5\n"
            "  * 'highest' = ORDER BY DESC\n"
            "  * 'how many' = COUNT\n"
            "  * 'total' = SUM\n"
            "  * 'average' = AVG\n"
            "  * 'unique' = DISTINCT or GROUP BY\n"
            "- Handle variations in column name references (case-insensitive matching)\n"
            "- If the question is vague, make reasonable assumptions\n"
            "- Use LIMIT 100 by default unless specified otherwise\n"
        )

        prompt = (
            f"{schema}\n\n"
            f"User question: {question}\n\n"
            "Generate the SQL query:"
        )

        sql = self.openai.answer_document(
            doc_name="(table)",
            doc_text=f"{system}\n\n{prompt}",
            images=[],
            chat_history=[],
            question="Return only the SQL query, nothing else."
        )

        # Clean up the SQL
        sql = sql.strip().strip("```").strip()
        sql = re.sub(r"^sql\s*", "", sql, flags=re.IGNORECASE).strip()
        sql = sql.rstrip(";")

        # Validate
        if not sql.lower().startswith("select"):
            raise ValueError(
                "âŒ Could not generate a valid SQL query.\n\n"
                "ðŸ’¡ Try:\n"
                "  â€¢ Being more specific about column names\n"
                "  â€¢ Using '/schema' to see available columns\n"
                "  â€¢ Asking 'help' for example questions\n"
                "  â€¢ Using '/sql [your query]' to write SQL directly"
            )

        blocked = ["drop", "delete", "update", "insert", "alter", "create", "attach", "pragma", "replace"]
        if any(b in sql.lower() for b in blocked):
            raise ValueError("Generated SQL contains unsafe operations. Try rephrasing your question.")

        return sql + ";"
