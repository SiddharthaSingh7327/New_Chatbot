from typing import List, Dict, Any
from PIL import Image
import base64
import io
from openai import OpenAI


class OpenAIService:
    def __init__(self, api_key: str, model: str = "gpt-4.1"):
        self.client = OpenAI(api_key=api_key)
        self.model = model

    def _image_to_base64(self, image: Image.Image) -> str:
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        return base64.b64encode(buffer.getvalue()).decode()

    def answer(
        self,
        document_name: str,
        document_text: str,
        images: List[Image.Image],
        chat_history: List[Dict[str, str]],
        question: str,
    ) -> str:

        messages: List[Dict[str, Any]] = [
            {
                "role": "system",
                "content": (
                    "You are a document question-answering assistant. "
                    "Answer strictly using the provided document text and images."
                ),
            }
        ]

        if document_text.strip():
            messages.append({
                "role": "user",
                "content": f"Document name: {document_name}\n\n{document_text}"
            })

        for img in images:
            messages.append({
                "role": "user",
                "content": [{
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{self._image_to_base64(img)}"
                    }
                }]
            })

        for h in chat_history[-3:]:
            messages.append({"role": "user", "content": h["question"]})
            messages.append({"role": "assistant", "content": h["answer"]})

        messages.append({"role": "user", "content": question})

        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages
        )

        return response.choices[0].message.content.strip()
    
    def answer_document(self, doc_name, doc_text, images, chat_history, question) -> str:
        return self.answer(doc_name, doc_text, images, chat_history, question)

