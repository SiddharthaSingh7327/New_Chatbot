import os
from dotenv import load_dotenv
from services.openai_service import OpenAIService
from services.table_service import TableService
from services.nl2sql_service import NL2SQLService
from models.document_model import DocumentModel
from models.table_model import TableModel
from models.sql_model import SQLModel
from models.app_model import AppModel
from view import CLIView
from controller import ChatController

def main():
    load_dotenv() 

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        api_key = input("Enter OpenAI API key: ").strip()
    
    openai_service = OpenAIService(api_key)
    table_service = TableService()
    nl2sql_service = NL2SQLService(openai_service)
    document_model = DocumentModel(openai_service)
    table_model = TableModel(table_service)
    sql_model = SQLModel(table_service, nl2sql_service)
    model = AppModel(document_model, table_model, sql_model)
    view = CLIView()
    controller = ChatController(model, view)
    controller.run()


if __name__ == "__main__":
    main()
