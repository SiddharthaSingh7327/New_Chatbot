class CLIView:
    
    def show_welcome(self):
        print("=" * 60)
        print(" 📄 DOCUMENT & TABLE Q&A CHATBOT")
        print("=" * 60)
        print("\n💡 Quick Start:")
        print("   • Load a document: /load path/to/file.pdf")
        print("   • Load a table: /load path/to/data.csv")
        print("   • Get help: /help or just type 'help'")
        print("   • Exit: /quit")
        print()

    def show_help(self):
        print("\n" + "=" * 60)
        print(" 📚 COMMAND REFERENCE")
        print("=" * 60)
        print("\n📁 FILE COMMANDS:")
        print("   /load <path>     - Load document or CSV/Excel table")
        print("   /info            - Show current file information")
        print("   /clear           - Clear chat history")
        print("   /quit or /exit   - Exit the program")
        
        print("\n📊 TABLE COMMANDS (when CSV/Excel is loaded):")
        print("   /schema          - View column names")
        print("   /head [n]        - Show first n rows (default: 5)")
        print("   /sql <query>     - Run raw SQL query")
        
        print("\n💬 NATURAL QUERIES:")
        print("   Just ask questions naturally!")
        print("   • 'What is this about?'")
        print("   • 'Show me the top 10 records'")
        print("   • 'What's the average price?'")
        print("   • 'help' - See what you can ask")
        print("   • 'examples' - View sample questions")
        
        print("\n📝 SUPPORTED FILES:")
        print("   Documents: PDF, DOCX, TXT, MD, images (JPG, PNG)")
        print("   Tables: CSV, XLSX")
        print("=" * 60 + "\n")

    def prompt(self) -> str:
        return input("\n💬 Ask me anything: ").strip()

    def message(self, msg: str):
        print(msg)

    def answer(self, text: str):
        print("\n📝 Answer:\n" + text)

    def error(self, msg: str):
        print("❌ Error:", msg)

    def info(self, data: dict):
        print("\n📊 Current Session Info:")
        for k, v in data.items():
            print(f"  {k}: {v}")
