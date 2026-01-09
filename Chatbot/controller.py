class ChatController:
    def __init__(self, model, view):
        self.model = model
        self.view = view

    def run(self):
        self.view.show_welcome()

        while True:
            try:
                user_input = self.view.prompt()
                if not user_input:
                    continue

                if user_input.startswith("/"):
                    if self._handle_command(user_input):
                        break
                    continue

                self.view.message("Thinking...")
                answer = self.model.ask(user_input)
                self.view.answer(answer)

            except KeyboardInterrupt:
                break
            except Exception as e:
                self.view.error(str(e))

        self.model.shutdown()

    def _handle_command(self, cmd: str) -> bool:
        parts = cmd.split(" ", 1)
        command = parts[0].lower()
        arg = parts[1].strip() if len(parts) > 1 else ""

        if command in ["/quit", "/exit"]:
            return True

        if command == "/help":
            self.view.show_help()
            return False

        if command == "/load":
            if not arg:
                self.view.error("Usage: /load <file_path>")
                return False
            
            # Load the file (only once!)
            welcome_msg = self.model.load(arg)
            
            # Show appropriate message
            if welcome_msg:
                self.view.message(welcome_msg)
            else:
                self.view.message("Document loaded successfully! Ask me anything about it.")
            
            return False

        if command == "/info":
            self.view.info(self.model.info())
            return False

        if command == "/clear":
            self.view.message("Cleared.")
            return False

        if command == "/schema":
            self.view.message(self.model.table_schema())
            return False

        if command == "/head":
            n = 5
            if arg.isdigit():
                n = int(arg)
            self.view.message(self.model.table_head(n))
            return False

        if command == "/sql":
            if not arg:
                self.view.error("Usage: /sql SELECT ...")
                return False
            self.view.message(self.model.run_sql(arg))  
            return False
        
        if command == "/table":
            if not arg or not arg.isdigit():
                self.view.error("Usage: /table <number>")
                return False
            
            table_num = int(arg)
            tables = self.model.document.get_tables()
            
            if not tables or table_num < 1 or table_num > len(tables):
                self.view.error(f"Invalid table number. Available: 1-{len(tables) if tables else 0}")
                return False
            
            # Load the selected table
            self.model.table.df = tables[table_num - 1]
            self.model.sql.attach_table(self.model.table.df)
            
            self.view.message(f"âœ… Table {table_num} loaded for querying!")
            self.view.message(self.model._get_table_welcome_message())
            return False

        self.view.error("Unknown command. Type /help")
        return False