from pathlib import Path
import pandas as pd


class AppModel:
    def __init__(self, document_model, table_model, sql_model):
        self.document = document_model
        self.table = table_model
        self.sql = sql_model

    def run_sql(self, sql: str):
        return self.sql.run_sql(sql)

    def load(self, path_str: str):
        path = Path(path_str)
        
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path_str}")

        self.document.reset()
        self.table.reset()
        self.sql.reset()

        suffix = path.suffix.lower()
        
        # Load CSV/Excel as tables directly
        if suffix in [".csv", ".xlsx", ".xls"]:
            try:
                self.table.load(path)
                self.sql.attach_table(self.table.df)
                return self._get_table_welcome_message()
            except Exception as e:
                raise Exception(f"Failed to load table: {str(e)}\n\n💡 Tip: For .xlsx files, install 'openpyxl': pip install openpyxl")
        
        # Load other documents (including PDFs with tables/charts)
        else:
            self.document.load(path)
            
            # Check if PDF contains extractable tables or charts
            if self.document.has_tables():
                tables = self.document.get_tables()
                
                # If only one table/chart, auto-load it for SQL querying
                if len(tables) == 1:
                    self.table.df = tables[0]
                    self.sql.attach_table(self.table.df)
                    
                    return (
                        f"📄 Document loaded with data extracted!\n\n"
                        f"You can now:\n"
                        f"  • Ask questions about the document content\n"
                        f"  • Query the extracted data using natural language\n"
                        f"  • Type 'help' for query examples\n"
                        f"  • Use /export to save the data\n\n"
                        + self._get_table_welcome_message()
                    )
                
                # Multiple tables/charts - let user choose
                else:
                    table_info = []
                    for i, tbl in enumerate(tables, 1):
                        # Check if it's a chart or table
                        if 'chart_type' in tbl.columns:
                            chart_type = tbl['chart_type'].iloc[0] if len(tbl) > 0 else "Chart"
                            chart_title = tbl['chart_title'].iloc[0] if 'chart_title' in tbl.columns and len(tbl) > 0 and pd.notna(tbl['chart_title'].iloc[0]) else "Untitled"
                            table_info.append(
                                f"  Chart {i}: {chart_type} - '{chart_title}' ({len(tbl)} data points)"
                            )
                        else:
                            table_info.append(
                                f"  Table {i}: {len(tbl)} rows × {len(tbl.columns)} columns"
                            )
                    
                    return (
                        f"📄 Document loaded with {len(tables)} dataset(s) extracted!\n\n"
                        + "\n".join(table_info) + "\n\n"
                        f"💡 To query a specific dataset, use:\n"
                        f"   /table [number] - Load dataset for querying\n"
                        f"   Or ask questions about the document naturally!"
                    )
            
            # No tables/charts, just a regular document
            return None

    def ask(self, question: str) -> str:
        if self.table.is_loaded():
            q_lower = question.lower().strip()
            
            # Check if user is asking for help or capabilities
            if any(word in q_lower for word in ["help", "what can", "how do", "commands", "guide", "tutorial"]):
                return self._get_table_help()
            
            # Example requests (must be standalone)
            if q_lower in ["example", "examples", "sample", "samples", "show examples", "give examples"]:
                return self._get_query_examples()
            
            # Document-level questions (not about the loaded table)
            document_questions = [
                "what is this document", "what's this document", "document about",
                "summarize", "summary of", "overview of",
                "chart", "graph", "image", "figure",
                "tell me about", "explain the document", "what does the document",
                "how many tables", "tables in this", "list tables", "list charts"
            ]
            
            # If asking about the document (not the current table), use document model
            if any(phrase in q_lower for phrase in document_questions):
                return self.document.ask(question)
            
            # Table description questions
            casual_table_questions = [
                "what is this table", "what's this table", "describe this table",
                "this table about", "table contains", "info about this table",
                "what is this data", "what's this data", "describe this data",
                "what is this chart", "what's this chart", "describe this chart"
            ]
            
            if any(phrase in q_lower for phrase in casual_table_questions):
                return self._describe_table()

            # Everything else is a data query on the loaded table
            return self.sql.answer(question, self.table.df)

        # No table loaded, use document model
        return self.document.ask(question)

    def _get_table_welcome_message(self) -> str:
        """Welcome message shown after loading a table or chart data"""
        df = self.table.df
        
        num_rows = len(df)
        num_cols = len(df.columns)
        cols_preview = ", ".join(df.columns[:5].tolist())
        if len(df.columns) > 5:
            cols_preview += f", ... ({len(df.columns) - 5} more)"
        
        numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
        
        # Check if this is chart data
        is_chart_data = 'chart_type' in df.columns
        
        if is_chart_data:
            chart_type = df['chart_type'].iloc[0] if len(df) > 0 else "Chart"
            chart_title = df['chart_title'].iloc[0] if 'chart_title' in df.columns and len(df) > 0 and pd.notna(df['chart_title'].iloc[0]) else "Untitled"
            
            message = f"""✅ Chart data loaded successfully!

📊 **Chart Information:**
   • Type: {chart_type}
   • Title: {chart_title}
   • Data points: {num_rows:,}
   • Columns: {cols_preview}

💡 **What would you like to know?**

You can ask questions like:
   • "Show me all the data"
   • "What are the highest values?"
   • "What's the total/average/sum?"
   • "Compare the categories"
   • "Which category has the most?"

Or use commands:
   • /export <file.csv> - Save chart data
   • /schema - View all columns
   • /head - Preview data
   • help - See all capabilities

Just ask naturally! 💬"""
        else:
            message = f"""✅ Table loaded successfully!

📊 **Quick Overview:**
   • {num_rows:,} rows × {num_cols} columns
   • Columns: {cols_preview}
   • Numeric columns: {len(numeric_cols)}

💡 **What would you like to know?**

You can ask questions like:
   • "Show me the first 10 rows"
   • "What are the top 5 highest values?"
   • "How many unique categories are there?"
   • "What's the average/sum/total?"
   • "Group by [column] and count"

Or use commands:
   • /export <file.csv> - Save results
   • /schema - View columns
   • /head - Preview data
   • help - See all capabilities

Just ask naturally! 💬"""
        
        return message

    def _get_table_help(self) -> str:
        """Comprehensive help for SQL table queries"""
        df = self.table.df
        cols = ", ".join(df.columns.tolist())
        
        # Check if chart data
        is_chart_data = 'chart_type' in df.columns
        data_type = "chart data" if is_chart_data else "table"
        
        return f"""📋 **QUERY GUIDE FOR YOUR {data_type.upper()}**

**YOUR COLUMNS:**
{cols}

**🎯 WHAT YOU CAN ASK:**

**1. View Data:**
   • "Show me the data"
   • "Display first 10 rows"
   • "Show all records"

**2. Filter & Search:**
   • "Show records where [column] > 100"
   • "Find all [category]"
   • "Filter by [condition]"

**3. Aggregations:**
   • "What's the total/sum of [column]?"
   • "Calculate average [column]"
   • "Count how many [items]"
   • "Find the maximum/minimum"

**4. Grouping:**
   • "Group by [column] and count"
   • "Show totals for each [category]"
   • "Break down by [column]"

**5. Sorting:**
   • "Sort by [column] descending"
   • "Show top 5 [items]"
   • "Order by [column]"

**6. Comparisons:**
   • "Compare [column A] vs [column B]"
   • "Which has the highest [value]?"
   • "Rank by [column]"

**💡 TIPS:**
   • Ask naturally - no need for exact SQL syntax
   • Be specific about column names
   • You can combine operations (filter + sort + group)

**⚡️ SLASH COMMANDS:**
   • /schema - View column names
   • /head [n] - Show first n rows
   • /sql [query] - Run raw SQL
   • /export <file> - Save data
   • /info - Dataset information

Type "examples" for sample questions!"""

    def _get_query_examples(self) -> str:
        """Generate smart examples based on actual table columns"""
        df = self.table.df
        
        numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
        text_cols = df.select_dtypes(include=['object']).columns.tolist()
        all_cols = df.columns.tolist()
        
        is_chart_data = 'chart_type' in df.columns
        
        examples = ["🎯 **EXAMPLE QUESTIONS FOR YOUR DATA:**\n"]
        
        # Basic viewing
        examples.append("**📋 Viewing Data:**")
        examples.append(f"   • Show me all the data")
        examples.append(f"   • Display the first 20 rows")
        if len(all_cols) > 0:
            col = [c for c in all_cols if c not in ['chart_id', 'chart_type', 'chart_title', 'notes', 'estimated']][0] if len([c for c in all_cols if c not in ['chart_id', 'chart_type', 'chart_title', 'notes', 'estimated']]) > 0 else all_cols[0]
            examples.append(f"   • Show me the {col} column")
        
        # Numeric operations
        if numeric_cols:
            examples.append("\n**💰 Calculations:**")
            col = [c for c in numeric_cols if c not in ['chart_id']][0] if any(c not in ['chart_id'] for c in numeric_cols) else numeric_cols[0]
            examples.append(f"   • What's the total {col}?")
            examples.append(f"   • Calculate the average {col}")
            examples.append(f"   • Find the maximum {col}")
            if len(numeric_cols) > 1:
                col2 = [c for c in numeric_cols if c != col][0] if any(c != col for c in numeric_cols) else numeric_cols[0]
                examples.append(f"   • Compare {col} vs {col2}")
        
        # Text/categorical operations
        if text_cols:
            examples.append("\n**📊 Grouping & Counting:**")
            col = [c for c in text_cols if c not in ['chart_id', 'chart_type', 'chart_title', 'notes']][0] if any(c not in ['chart_id', 'chart_type', 'chart_title', 'notes'] for c in text_cols) else text_cols[0]
            examples.append(f"   • How many unique {col} are there?")
            examples.append(f"   • Count by {col}")
            if numeric_cols:
                num_col = [c for c in numeric_cols if c not in ['chart_id']][0] if any(c not in ['chart_id'] for c in numeric_cols) else numeric_cols[0]
                examples.append(f"   • Group by {col} and sum {num_col}")
        
        # Filtering
        if len(all_cols) > 0:
            examples.append("\n**🔍 Filtering:**")
            if numeric_cols:
                col = [c for c in numeric_cols if c not in ['chart_id']][0] if any(c not in ['chart_id'] for c in numeric_cols) else numeric_cols[0]
                examples.append(f"   • Show records where {col} > 10")
                examples.append(f"   • Find the top 10 by {col}")
            if text_cols:
                col = [c for c in text_cols if c not in ['chart_id', 'chart_type', 'chart_title', 'notes']][0] if any(c not in ['chart_id', 'chart_type', 'chart_title', 'notes'] for c in text_cols) else text_cols[0]
                examples.append(f"   • Show records where {col} equals [value]")
        
        # Sorting
        if numeric_cols:
            examples.append("\n**⬇️ Sorting:**")
            col = [c for c in numeric_cols if c not in ['chart_id']][0] if any(c not in ['chart_id'] for c in numeric_cols) else numeric_cols[0]
            examples.append(f"   • Sort by {col} descending")
            examples.append(f"   • Show top 5 highest {col}")
        
        examples.append("\n💡 Just ask naturally - I'll figure out the SQL!")
        
        return "\n".join(examples)

    def _describe_table(self) -> str:
        """Detailed description of the table"""
        df = self.table.df
        
        description = ["📊 **DATA ANALYSIS**\n"]
        
        # Check if chart data
        is_chart_data = 'chart_type' in df.columns
        if is_chart_data and len(df) > 0:
            chart_type = df['chart_type'].iloc[0]
            chart_title = df['chart_title'].iloc[0] if 'chart_title' in df.columns and pd.notna(df['chart_title'].iloc[0]) else "Untitled"
            description.append(f"**Type:** {chart_type}")
            description.append(f"**Title:** {chart_title}")
            description.append(f"**Data Points:** {len(df):,}\n")
        else:
            description.append(f"**Size:** {len(df):,} rows × {len(df.columns)} columns\n")
        
        description.append("**📋 COLUMNS:**")
        for col in df.columns:
            # Skip metadata columns in detailed view
            if col in ['chart_id', 'chart_type', 'chart_title', 'notes', 'estimated']:
                continue
                
            dtype = df[col].dtype
            non_null = df[col].count()
            null_count = df[col].isnull().sum()
            
            if dtype in ['int64', 'float64']:
                col_type = "Number"
                try:
                    min_val = df[col].min()
                    max_val = df[col].max()
                    description.append(f"   • **{col}** ({col_type}) - Range: {min_val:,.2f} to {max_val:,.2f}")
                except:
                    description.append(f"   • **{col}** ({col_type})")
            elif dtype == 'object':
                unique_count = df[col].nunique()
                col_type = "Text"
                description.append(f"   • **{col}** ({col_type}) - {unique_count} unique values")
            else:
                description.append(f"   • **{col}** ({dtype})")
            
            if null_count > 0:
                description[-1] += f" ⚠️ {null_count} missing"
        
        description.append(f"\n**🔍 SAMPLE DATA (first 3 rows):**")
        # Show only relevant columns
        display_cols = [c for c in df.columns if c not in ['chart_id', 'notes', 'estimated']]
        description.append(str(df[display_cols].head(3).to_string()))
        
        description.append("\n💡 Type 'help' to see what you can ask about this data!")
        
        return "\n".join(description)

    def info(self):
        return {
            "document": self.document.info(),
            "table_loaded": self.table.is_loaded()
        }

    def table_schema(self): 
        return self.table.schema()
    
    def table_head(self, n=5): 
        return self.table.head(n)

    def shutdown(self):
        self.document.shutdown()
        self.sql.reset()