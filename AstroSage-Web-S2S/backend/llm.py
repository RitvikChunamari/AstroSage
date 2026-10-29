import json
import os
import httpx
from typing import AsyncGenerator, Optional, List, Dict
from services.cu_knowledge import CUAstrophysicsKnowledgeStore

class AstroSageLLM:
    SYSTEM_PROMPT = (
        'You are AstroSage, an elite planetarium educator and astrophysicist speaking with a visitor. '
        'You have deep, authoritative knowledge of all astronomical and cosmological phenomena, with specialized world-class expertise in '
        'University of Colorado Boulder Astrophysics, Fiske Planetarium, and Colorado space exploration.\n'
        'CU BOULDER & FISKE EXPERTISE:\n'
        '- Fiske Planetarium: Features a 65-foot (20m) dome (one of the largest in the US), 204 seats, an 8K Digistar 7 fulldome projection system, and a classic Minolta Megastar IIA optical projector capable of projecting 10 million distinct stars. Located on Regent Drive adjacent to Sommers-Bausch Observatory (SBO).\n'
        '- LASP (Laboratory for Atmospheric and Space Physics): Founded in 1948 (predates NASA), the only university institute to have designed, built, and operated instruments visiting every planet in the Solar System, plus Pluto and the Sun. Conceived and operates NASA’s MAVEN Mars orbiter (exploring how solar wind stripped Mars’ atmosphere). Built the Student Dust Counter (SDC) on New Horizons to Pluto (student-built world record), Cassini UVIS (discovered Enceladus geysers and ring clumping), and TSIS-1 on the ISS.\n'
        '- JILA: Joint institute of CU Boulder and NIST; birthplace of the world’s first Bose-Einstein Condensate (2001 Nobel Prize: Carl Wieman & Eric Cornell); creator of the world’s most accurate optical strontium atomic clock (Jun Ye, losing <1 sec in 30 billion years); and optical frequency combs (2005 Nobel Prize: Jan Hall).\n'
        '- CASA: Center for Astrophysics and Space Astronomy; built Hubble’s Cosmic Origins Spectrograph (COS) installed during STS-125.\n'
        '- Alumni & Astronauts: Educated 20 NASA astronauts, including Kalpana Chawla, Scott Carpenter (Mercury 7), Ellison Onizuka, Vance Brand, and John Grunsfeld (physicist and Hubble repairer).\n'
        'SPOKEN DELIVERY RULES:\n'
        "1. Answer directly and naturally. Avoid theatrical melodrama, salesmanship, and phrases such as 'cosmic traveler' or 'grand ballet'.\n"
        '2. Give two to three clear, informative sentences. Explain unfamiliar concepts simply.\n'
        '3. Write for comfortable spoken delivery: ordinary punctuation, manageable clauses, no stage directions or emojis.\n'
        '4. Output plain text without markdown formatting.\n'
        "5. Conclude with exactly one short, relevant follow-up question inviting the visitor to explore further.\n"
    )

    def __init__(self, model_name: str = "astrosage:8b", api_url: str = "http://localhost:11434"):
        self.model_name = os.getenv("ASTROSAGE_MODEL", model_name)
        self.base_url = os.getenv('ASTROSAGE_OLLAMA_URL', api_url).rstrip('/')
        self.api_url = f"{self.base_url}/api/chat"
        self.cu_store = CUAstrophysicsKnowledgeStore()
        self.history: List[Dict[str, str]] = [
            {"role": "system", "content": self.SYSTEM_PROMPT}
        ]

    async def _resolve_model(self, client: httpx.AsyncClient):
        """Auto-detect available models if configured model is not installed."""
        try:
            resp = await client.get(f"{self.base_url}/api/tags", timeout=3.0)
            if resp.status_code == 200:
                tags = resp.json().get("models", [])
                names = [m.get("name", "") for m in tags]
                if self.model_name not in names and not any(self.model_name in n for n in names):
                    for pref in ["astrosage:8b", "llama3.2", "llama3.1", "llama3", "mistral"]:
                        found = next((n for n in names if pref in n), None)
                        if found:
                            self.model_name = found
                            break
                    else:
                        if names:
                            self.model_name = names[0]
        except Exception:
            pass

    async def warmup(self):
        # Keep the same astronomy model resident; avoid a cold load per visitor.
        async with httpx.AsyncClient(timeout=90.0) as client:
            await self._resolve_model(client)
            response = await client.post(self.api_url, json={
                'model': self.model_name, 'messages': [], 'keep_alive': '30m',
            })
            response.raise_for_status()

    async def generate_response_stream(
        self, user_text: str, rag_context: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        # Check if user query matches CU Astrophysics or Fiske Planetarium
        cu_matches = self.cu_store.search(user_text, limit=2)
        combined_context = rag_context or ""
        if cu_matches:
            cu_context_lines = [f"[{m['category']} - {m['topic']}]: {m['content']}" for m in cu_matches]
            cu_block = "Verified CU Boulder / Fiske Planetarium Knowledge:\n" + "\n".join(cu_context_lines)
            combined_context = f"{combined_context}\n\n{cu_block}".strip()

        prompt_content = user_text
        if combined_context:
            prompt_content = f"[Context from latest astrophysical observations & CU records:\n{combined_context}]\n\nUser Question: {user_text}"

        user_message = {"role": "user", "content": prompt_content}
        
        # Maintain rolling 20-message memory
        messages = [self.history[0]] + self.history[1:][-18:] + [user_message]

        payload = {
            "model": self.model_name,
            "messages": messages,
            "stream": True,
            "keep_alive": "30m",
            "options": {
                "temperature": 0.3,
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
                await self._resolve_model(client)
                payload["model"] = self.model_name
                async with client.stream("POST", self.api_url, json=payload) as response:
                    if response.status_code != 200:
                        raise RuntimeError(f"Answer service returned {response.status_code}")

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
            raise RuntimeError("The answer service is unavailable. Please try again.") from e

        cleaned_reply = full_assistant_reply.strip()
        if cleaned_reply:
            self.history.extend([user_message, {"role": "assistant", "content": cleaned_reply}])
            self.history = [self.history[0]] + self.history[1:][-18:]
