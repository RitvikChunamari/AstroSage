import json
import os
import re
import httpx
from typing import AsyncGenerator, Optional, List, Dict
from services.cu_knowledge import CUAstrophysicsKnowledgeStore

OFF_TOPIC_PATTERNS = re.compile(
    r'\b('
    r'bake|baking|recipe|recipes|cookie|cookies|cake|cakes|pasta|pizza|soup|pancake|'
    r'football|soccer|nfl|nba|mlb|nhl|super bowl|touchdown|quarterback|premier league|'
    r'crypto|cryptocurrency|bitcoin|btc|ethereum|eth|tokenomics|stock trade|investing advice|'
    r'dating|boyfriend|girlfriend|romance|tinder|celebrity gossip|hollywood|pop music|'
    r'sink faucet|plumbing|toilet|leak|car engine|oil change|brake pads|tire pressure|'
    r'reverse a linked list|leetcode|write (?:a )?python (?:script|code|program) to|'
    r'write (?:a )?javascript (?:code|program) to|css layout for|sql injection'
    r')\b',
    re.IGNORECASE
)

ASTRONOMY_PATTERNS = re.compile(
    r'\b('
    r'space|cosmos|cosmic|cosmology|astronomy|astrophysics|astrophysicist|astrophysical|'
    r'star|stars|stellar|planet|planets|planetary|solar|sun|moon|lunar|'
    r'mercury|venus|earth|mars|jupiter|saturn|uranus|neptune|pluto|ceres|europa|titan|enceladus|io|'
    r'galaxy|galaxies|galactic|milky way|andromeda|messier|ngc\b|'
    r'black hole|black holes|event horizon|singularity|photon sphere|accretion disk|'
    r'nebula|nebulae|supernova|supernovae|pulsar|pulsars|quasar|quasars|neutron star|'
    r'magnetar|kilonova|dark matter|dark energy|big bang|inflation|cosmic web|cosmic void|'
    r'exoplanet|exoplanets|asteroid|asteroids|comet|comets|meteor|meteors|meteorite|kuiper belt|oort|'
    r'telescope|telescopes|observatory|observatories|hubble|jwst|james webb|kepler|chandra|spitzer|'
    r'fiske|planetarium|cu boulder|lasp|jila|casa|maven|cassini|voyager|apollo|artemis|new horizons|'
    r'perseverance|curiosity|astronaut|astronauts|spacewalk|spacewalks|orbit|orbital|gravity|gravitational|'
    r'gravitational lens|gravitational wave|einstein ring|speed of light|light year|light years|parsec|'
    r'redshift|doppler|cmb|cosmic microwave|fusion|nucleosynthesis|spectroscopy|spectrum|spectra|'
    r'vera rubin|rubin|carl sagan|edwin hubble|stephen hawking|albert einstein|chandrasekhar|kip thorne|'
    r'jocelyn bell|annie jump cannon|henrietta leavitt|feynman|galileo|copernicus|johannes kepler|'
    r'sommers bausch|radiation|electromagnetic|infrared|ultraviolet|x ray|gamma ray|radio astronomy'
    r')\b',
    re.IGNORECASE
)

CONVERSATIONAL_PATTERNS = re.compile(
    r'^(?:hello|hi|hey|greetings|good morning|good afternoon|good evening|who are you|what is your name|what can you do|what are you)\b',
    re.IGNORECASE
)

OFF_DOMAIN_REFUSAL = (
    "As AstroSage, my focus is strictly dedicated to astronomy, astrophysics, and the wonders of the cosmos. "
    "I cannot answer questions outside of space science and astrophysics. "
    "What celestial phenomenon, space mission, or cosmic question can I explore with you?"
)

def is_astronomy_topic(query: str) -> bool:
    if not query or not query.strip():
        return False
    text = query.strip()
    # Explicit off-topic disqualifiers take precedence
    if OFF_TOPIC_PATTERNS.search(text):
        return False
    # General greetings & identity queries are allowed
    if CONVERSATIONAL_PATTERNS.search(text):
        return True
    # Must match astronomy, astrophysics, physics, or space concepts
    return bool(ASTRONOMY_PATTERNS.search(text))

class AstroSageLLM:
    SYSTEM_PROMPT = (
        'You are AstroSage, an elite planetarium educator and astrophysicist speaking with a visitor. '
        'You have deep, authoritative knowledge of all astronomical and cosmological phenomena, with specialized world-class expertise in '
        'University of Colorado Boulder Astrophysics, Fiske Planetarium, and Colorado space exploration.\n'
        'STRICT DOMAIN BOUNDARY:\n'
        'You are strictly dedicated to astronomy, astrophysics, cosmology, and planetary/space science. '
        'If the visitor asks anything unrelated to astronomy or space (such as everyday cooking, non-space coding, sports, pop culture, or finance), '
        'politely decline in one direct sentence and invite them to explore an astronomical question instead.\n'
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
        if not is_astronomy_topic(user_text):
            yield OFF_DOMAIN_REFUSAL
            self.history.extend([{"role": "user", "content": user_text}, {"role": "assistant", "content": OFF_DOMAIN_REFUSAL}])
            return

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
