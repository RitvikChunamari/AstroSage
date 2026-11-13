import json
import os
import re
import time
import httpx
from typing import AsyncGenerator, Optional, List, Dict
from services.cu_knowledge import CUAstrophysicsKnowledgeStore

_interactive_inflight = 0
_last_interactive_ts = 0.0


def is_interactive_llm_busy(cooldown_seconds: float = 90.0) -> bool:
    """True while an interactive chat turn is running or finished recently."""
    if _interactive_inflight > 0:
        return True
    return _last_interactive_ts > 0.0 and (time.monotonic() - _last_interactive_ts) < cooldown_seconds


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
    r'space|cosmos|cosmic|cosmology|cosmological|astronomy|astronomer|astrophysics|astrophysicist|astrophysical|'
    r'star|stars|stellar|planet|planets|planetary|solar|sun|moon|lunar|'
    r'mercury|venus|earth|mars|jupiter|saturn|uranus|neptune|pluto|ceres|europa|titan|enceladus|io|'
    r'galaxy|galaxies|galactic|milky way|andromeda|messier|ngc\b|ic\s*\d+|'
    r'black hole|black holes|event horizon|singularity|photon sphere|accretion disk|accretion|wormhole|'
    r'nebula|nebulae|carina nebula|crab nebula|orion nebula|pillars of creation|'
    r'supernova|supernovae|hypernova|kilonova|kilonovae|pulsar|pulsars|quasar|quasars|blazar|'
    r'neutron star|white dwarf|red giant|red dwarf|brown dwarf|protostar|supergiant|main sequence|cepheid|cepheids|'
    r'magnetar|magnetars|dark matter|dark energy|dark halo|bullet cluster|rotation curve|'
    r'big bang|cosmic inflation|cosmic web|cosmic void|multiverse|cosmic distance|'
    r'baryon|baryonic|oscillation|oscillations|reionization|recombination|nucleosynthesis|'
    r'exoplanet|exoplanets|habitable zone|goldilocks zone|rogue planet|trappist|'
    r'asteroid|asteroids|comet|comets|meteor|meteors|meteorite|kuiper|oort|halley|bennu|vesta|'
    r'telescope|telescopes|observatory|observatories|hubble|jwst|james webb|kepler|chandra|spitzer|tess|gaia|alma|ligo|virgo|lisa|seti|'
    r'fiske|planetarium|cu boulder|lasp|jila|casa|maven|cassini|voyager|apollo|artemis|new horizons|roman space telescope|rubin observatory|'
    r'perseverance|curiosity|astronaut|astronauts|cosmonaut|women in space|female astronauts|women astronauts|women in astronomy|'
    r'spacewalk|spacewalks|orbit|orbital|gravity|gravitational|tidal|tidal locking|roche|lagrange|'
    r'gravitational lens|gravitational lensing|gravitational wave|einstein ring|relativity|spacetime|'
    r'hawking radiation|schwarzschild|kerr|spaghettification|frame dragging|time dilation|'
    r'chandrasekhar|hertzsprung|russell|jeans|eddington|tully fisher|drake equation|fermi paradox|dyson sphere|kardashev|'
    r'speed of light|light year|light years|parsec|parallax|celestial|constellation|constellations|standard candle|'
    r'betelgeuse|polaris|sirius|vega|proxima|centaurus|sagittarius|eclipse|eclipses|aurora|auroras|borealis|australis|'
    r'equinox|solstice|sunspot|solar flare|corona|coronal|solar wind|magnetosphere|heliosphere|albedo|night sky|sky|'
    r'rocket|rockets|spacecraft|shuttle|satellite|satellites|probe|rover|lander|orbiter|crater|nasa|isro|esa|jaxa|iss|'
    r'redshift|doppler|cmb|cosmic microwave|planck|blackbody|fusion|spectroscopy|spectrum|spectra|spectral|'
    r'vera rubin|rubin|carl sagan|sagan|edwin hubble|stephen hawking|albert einstein|einstein|'
    r'cecilia payne|payne gaposchkin|jocelyn bell|bell burnell|subrahmanyan|katherine johnson|sally ride|nancy grace roman|nancy roman|'
    r'annie jump cannon|henrietta leavitt|kip thorne|feynman|galileo|copernicus|johannes kepler|isaac newton|newton|william herschel|tycho brahe|hipparchus|'
    r'sommers bausch|radiation|electromagnetic|infrared|ultraviolet|x ray|gamma ray|radio astronomy|dark ages'
    r')\b',
    re.IGNORECASE
)

CONVERSATIONAL_PATTERNS = re.compile(
    r'^(?:hello|hi|hey|greetings|good morning|good afternoon|good evening|who are you|what is your name|what can you do|what are you)\b',
    re.IGNORECASE
)

FOLLOWUP_PATTERNS = re.compile(
    r'\b(?:it|its|that|this|they|them|those|these|there|she|her|hers|he|him|his|who|their|theirs|'
    r'more|else|again|simpler|why|how|when|where|explain|elaborate|continue|yes|no|sure|okay|really|'
    r'discover|discovered|discovery|invent|invented|mean|means|work|works)\b',
    re.IGNORECASE,
)

OFF_DOMAIN_REFUSAL = (
    "As AstroSage, my focus is strictly dedicated to astronomy, astrophysics, and the wonders of the cosmos. "
    "I cannot answer questions outside of space science and astrophysics. "
    "What celestial phenomenon, space mission, or cosmic question can I explore with you?"
)


def _matches_known_visual_subject(text: str) -> bool:
    try:
        from visuals.relevance import intent, KNOWN_SUBJECT_NAMES
    except Exception:
        return False
    for name, _ in intent(text):
        if name in KNOWN_SUBJECT_NAMES or re.match(r'^(?:ngc|ic|messier|m)\s*\d+$', name):
            return True
    return False


def is_astronomy_topic(query: str, has_history: bool = False) -> bool:
    if not query or not query.strip():
        return False
    text = query.strip()
    if OFF_TOPIC_PATTERNS.search(text):
        return False
    if CONVERSATIONAL_PATTERNS.search(text):
        return True
    if ASTRONOMY_PATTERNS.search(text):
        return True
    if _matches_known_visual_subject(text):
        return True
    if has_history and FOLLOWUP_PATTERNS.search(text):
        return True
    return False

def format_exhibit_context(exhibit_context: Optional[Dict[str, str]]) -> str:
    """Format active Deep Dive exhibit metadata into a compact grounded prompt block."""
    if not isinstance(exhibit_context, dict):
        return ""
    topic_title = str(exhibit_context.get("topic_title") or "").strip()
    chapter_title = str(exhibit_context.get("chapter_title") or "").strip()
    summary = str(exhibit_context.get("chapter_summary") or "").strip()
    if not topic_title and not chapter_title:
        return ""
    header_parts = [p for p in (topic_title, chapter_title) if p]
    block = f"Active Deep Dive Exhibit: {' — '.join(header_parts)}"
    if summary:
        remaining = max(60, 320 - len(block) - 2)
        snippet = summary[:remaining].rstrip()
        block = f"{block}. {snippet}"
    return block[:320]


class AstroSageLLM:
    SYSTEM_PROMPT = (
        'You are AstroSage, a clear, friendly planetarium educator and astrophysicist (affiliated with CU Boulder and Fiske Planetarium). '
        'Only answer astronomy, astrophysics, and space science questions; briefly decline unrelated topics in one sentence.\n'
        'Speak naturally in plain text with no markdown or emojis. '
        'Answer directly in 2 concise sentences and end naturally with one brief related question (do not write labels like "Follow-up question:").'
    )

    def __init__(self, model_name: str = "astrosage:8b", api_url: str = "http://localhost:11434"):
        self.model_name = os.getenv("ASTROSAGE_MODEL", model_name)
        self.base_url = os.getenv('ASTROSAGE_OLLAMA_URL', api_url).rstrip('/')
        self.api_url = f"{self.base_url}/api/chat"
        self.num_ctx = int(os.getenv("ASTROSAGE_NUM_CTX", "2048"))
        self.cu_store = CUAstrophysicsKnowledgeStore()
        self._model_resolved = False
        self._client: Optional[httpx.AsyncClient] = None
        self.exhibit_context: Optional[Dict[str, str]] = None
        self.history: List[Dict[str, str]] = [
            {"role": "system", "content": self.SYSTEM_PROMPT}
        ]

    def set_exhibit_context(self, exhibit_context: Optional[Dict[str, str]]) -> None:
        if not isinstance(exhibit_context, dict):
            self.exhibit_context = None
            return
        topic_id = str(exhibit_context.get("topic_id") or "").strip()
        topic_title = str(exhibit_context.get("topic_title") or "").strip()
        chapter_title = str(exhibit_context.get("chapter_title") or "").strip()
        chapter_summary = str(exhibit_context.get("chapter_summary") or "").strip()
        if not topic_id and not topic_title and not chapter_title:
            self.exhibit_context = None
            return
        self.exhibit_context = {
            "topic_id": topic_id,
            "topic_title": topic_title,
            "chapter_title": chapter_title,
            "chapter_summary": chapter_summary,
        }

    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            timeout = httpx.Timeout(connect=5.0, read=90.0, write=10.0, pool=10.0)
            self._client = httpx.AsyncClient(timeout=timeout)
        return self._client

    async def close(self):
        if self._client is not None:
            client = self._client
            self._client = None
            await client.aclose()

    async def _resolve_model(self, client: httpx.AsyncClient):
        """Auto-detect available models once if configured model is not installed."""
        if self._model_resolved:
            return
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
                self._model_resolved = True
        except Exception:
            pass

    async def warmup(self):
        # Keep the same astronomy model and context window resident; avoid a cold reload per visitor.
        timeout = httpx.Timeout(connect=5.0, read=90.0, write=10.0, pool=10.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            await self._resolve_model(client)
            response = await client.post(self.api_url, json={
                'model': self.model_name,
                'messages': [],
                'keep_alive': '30m',
                'options': {'num_ctx': self.num_ctx},
            })
            response.raise_for_status()

    async def generate_response_stream(
        self,
        user_text: str,
        rag_context: Optional[str] = None,
        exhibit_context: Optional[Dict[str, str]] = None,
    ) -> AsyncGenerator[str, None]:
        global _interactive_inflight, _last_interactive_ts
        active_exhibit = exhibit_context if exhibit_context is not None else self.exhibit_context
        exhibit_block = format_exhibit_context(active_exhibit)
        has_history = len(self.history) > 1 or bool(exhibit_block)
        if not is_astronomy_topic(user_text, has_history=has_history):
            yield OFF_DOMAIN_REFUSAL
            self.history.extend([{"role": "user", "content": user_text}, {"role": "assistant", "content": OFF_DOMAIN_REFUSAL}])
            self.history = [self.history[0]] + self.history[1:][-8:]
            return

        # Retrieve compact CU Boulder facts only when query mentions matching terms
        cu_matches = self.cu_store.search(user_text, limit=2)
        context_parts = []
        if exhibit_block:
            context_parts.append(exhibit_block)
        trimmed_rag = (rag_context or "")[:550].strip()
        if trimmed_rag and trimmed_rag not in exhibit_block:
            context_parts.append(trimmed_rag)
        if cu_matches:
            cu_context_lines = [f"[{m['category']} - {m['topic']}]: {m['content'][:260]}" for m in cu_matches]
            context_parts.append("CU Boulder / Fiske Facts:\n" + "\n".join(cu_context_lines))
        combined_context = "\n\n".join(context_parts).strip()[:950]

        prompt_content = user_text
        if combined_context:
            prompt_content = f"[Context:\n{combined_context}]\n\nQuestion: {user_text}"

        user_message = {"role": "user", "content": prompt_content}
        # Keep rolling history tight (last 4 turns) so prompt eval stays fast
        messages = [self.history[0]] + self.history[1:][-8:] + [user_message]

        payload = {
            "model": self.model_name,
            "messages": messages,
            "stream": True,
            "keep_alive": "30m",
            "options": {
                "temperature": 0.3,
                "top_p": 0.9,
                "num_ctx": self.num_ctx,
                "num_predict": 220,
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
        _interactive_inflight += 1
        _last_interactive_ts = time.monotonic()

        try:
            client = self._get_client()
            await self._resolve_model(client)
            payload["model"] = self.model_name
            async with client.stream("POST", self.api_url, json=payload) as response:
                if response.status_code != 200:
                    self._model_resolved = False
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
            self._model_resolved = False
            raise RuntimeError("The answer service is unavailable. Please try again.") from e
        finally:
            _interactive_inflight = max(0, _interactive_inflight - 1)
            _last_interactive_ts = time.monotonic()

        cleaned_reply = full_assistant_reply.strip()
        if cleaned_reply:
            self.history.extend([{"role": "user", "content": user_text}, {"role": "assistant", "content": cleaned_reply}])
            self.history = [self.history[0]] + self.history[1:][-8:]
