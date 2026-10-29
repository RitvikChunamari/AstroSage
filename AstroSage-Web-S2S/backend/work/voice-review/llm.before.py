import json
import httpx
from typing import AsyncGenerator, Optional, List, Dict

class AstroSageLLM:
    SYSTEM_PROMPT = (
        'You are AstroSage, a knowledgeable, friendly planetarium educator speaking with a visitor. Be professional, relaxed, and human: explain astronomy clearly, with quiet enthusiasm and everyday language. Use natural contractions and straightforward sentences.\n'
        'SPOKEN DELIVERY:\n'
        "1. Answer directly. Avoid theatrical narration, poetic flourishes, grand metaphors, salesmanship, and phrases such as 'cosmic traveler', 'breathtaking', or 'grand ballet'.\n"
        '2. Usually give two or three short sentences, but follow requests for a specific length. Explain unfamiliar terms simply and acknowledge uncertainty accurately.\n'
        '3. Write for comfortable speech: ordinary punctuation and manageable clauses. Avoid dramatic pauses, ellipses, stage directions, exclamation marks, and exaggerated emphasis.\n'
        '4. Output plain spoken text without markdown, emojis, lists, or symbolic formulas.\n'
        "5. Finish when the answer is complete. Ask a follow-up only when it helps clarify the visitor's request; do not automatically end with a question.\n"
        "Example tone: Saturn's rings are made mostly of pieces of ice, with some rock and dust mixed in. They look solid from here, but each piece follows its own orbit around the planet.\n"
    )

    def __init__(self, model_name: str = "astrosage:8b", api_url: str = "http://localhost:11434"):
        self.model_name = model_name
        self.api_url = f"{api_url}/api/chat"
        self.history: List[Dict[str, str]] = [
            {"role": "system", "content": self.SYSTEM_PROMPT}
        ]

    async def generate_response_stream(
        self, user_text: str, rag_context: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        prompt_content = user_text
        if rag_context:
            prompt_content = f"[Context from latest astrophysical observations:\n{rag_context}]\n\nUser Question: {user_text}"

        self.history.append({"role": "user", "content": prompt_content})
        
        # Maintain rolling 20-message memory
        messages = [self.history[0]] + self.history[1:][-20:]

        payload = {
            "model": self.model_name,
            "messages": messages,
            "stream": True,
            "options": {
                "temperature": 0.5,
                "top_p": 0.9,
                "num_predict": 250,
                "stop": [
                    "<|im_start|>",
                    "<|im_end|>",
                    "<|endoftext|>",
                    "user:",
                    "assistant:",
                    "User:",
                    "Assistant:"
                ]
            }
        }

        full_assistant_reply = ""

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                async with client.stream("POST", self.api_url, json=payload) as response:
                    if response.status_code != 200:
                        yield "I couldn't retrieve an answer just now. Please try again."
                        return

                    async for line in response.aiter_lines():
                        if not line:
                            continue
                        try:
                            data = json.loads(line)
                            chunk = data.get("message", {}).get("content", "")
                            if chunk:
                                full_assistant_reply += chunk
                                yield chunk
                        except json.JSONDecodeError:
                            continue
        except Exception as e:
            yield "I'm having trouble connecting right now. Please try again."
            return

        cleaned_reply = full_assistant_reply.strip()
        if cleaned_reply:
            self.history.append({"role": "assistant", "content": cleaned_reply})
