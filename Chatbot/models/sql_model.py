
class SQLModel:
    def __init__(self, table_service, nl2sql_service):
        self.table_service = table_service
        self.nl2sql_service = nl2sql_service
        self.conn = None

    def reset(self):
        if self.conn:
            self.conn.close()
        self.conn = None

    def attach_table(self, df, table_name="data"):
        _, self.conn = self.table_service.load_table_from_df(df, table_name)

    def run_sql(self, sql: str) -> str:
        cols, rows = self.table_service.run_safe_select(self.conn, sql)
        return self.table_service.format_result(cols, rows)


    def answer(self, question: str, df, table_name="data") -> str:
        schema = self.table_service.schema_text(df, table_name)
        sql = self.nl2sql_service.generate_sql(question, schema, table_name)
        cols, rows = self.table_service.run_safe_select(self.conn, sql)
        return f"SQL:\n{sql}\n\n{self.table_service.format_result(cols, rows)}"
