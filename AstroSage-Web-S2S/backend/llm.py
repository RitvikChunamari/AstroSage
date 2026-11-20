import json
import os
import re
import time
import httpx
from typing import Any, AsyncGenerator, Optional, List, Dict
from services.cu_knowledge import CUAstrophysicsKnowledgeStore
from services.emotion_engine import EMOTION_PROFILES, normalize_emotion_id
from services.voice_characters import get_voice_character, normalize_character_id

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
    r'sommers bausch|radiation|electromagnetic|infrared|ultraviolet|x ray|gamma ray|radio astronomy|dark ages|'
    r'image|photo|picture|observation|snapshot|point out|great red spot|cassini division|valles marineris|cosmic cliffs'
    r')\b',
    re.IGNORECASE
)

CONVERSATIONAL_PATTERNS = re.compile(
    r'^(?:hello|hi|hey|greetings|good morning|good afternoon|good evening|good night|'
    r'how are you|how\'?s it going|what\'?s up|thanks|thank you|nice to meet you|'
    r'who are you|what is your name|what can you do|what are you)\b',
    re.IGNORECASE
)

FOLLOWUP_PATTERNS = re.compile(
    r'\b(?:it|its|that|this|they|them|those|these|there|she|her|hers|he|him|his|who|their|theirs|'
    r'more|else|again|simpler|why|how|when|where|explain|elaborate|continue|yes|no|sure|okay|really|'
    r'discover|discovered|discovery|invent|invented|mean|means|work|works|'
    r'point|pointing|show|zoom|closer|spot|dot|ring|rings|band|bands|cloud|clouds|shadow|flare|jet|arc|halo|'
    r'pillar|pillars|center|middle|left|right|top|bottom|corner|edge|bright|dark|red|blue|here)\b',
    re.IGNORECASE,
)

OFF_DOMAIN_REFUSAL = (
    "I only cover astronomy and space topics, so I can't help with that one. "
    "Is there anything about planets, stars, or space missions you'd like to ask?"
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


def format_visual_context(
    active_visual: Optional[Dict[str, Any]],
    active_callout: Optional[Dict[str, Any]] = None,
) -> str:
    """Format the currently displayed observation and pointed regions into a grounded prompt block."""
    if not isinstance(active_visual, dict):
        return ""
    title = str(active_visual.get("title") or active_visual.get("target") or "").strip()
    if not title:
        return ""
    parts = [f"Active Image on Screen: {title}"]
    if active_callout and isinstance(active_callout, dict):
        c_label = str(active_callout.get("label") or "").strip()
        c_pos = str(active_callout.get("position_hint") or "").strip()
        c_det = str(active_callout.get("detail") or "").strip()
        if c_label:
            loc = f" ({c_pos})" if c_pos else ""
            parts.append(f"Pointed Region Now: {c_label}{loc} — {c_det[:140]}")
    regions = active_visual.get("regions") or []
    if regions:
        summaries = []
        for reg in regions[:3]:
            r_label = str(reg.get("label") or "").strip()
            r_pos = str(reg.get("position_hint") or "").strip()
            if r_label:
                summaries.append(f"{r_label} ({r_pos})" if r_pos else r_label)
        if summaries:
            parts.append("Key regions in frame: " + "; ".join(summaries))
    return ". ".join(parts)[:420]


_CU_QUERY_RE = re.compile(
    r'\b(cu boulder|fiske|lasp|jila|casa|sommers|boulder|colorado|chawla|carpenter|grunsfeld|onizuka|brand|alumni|jun ye|wieman|cornell)\b',
    re.IGNORECASE,
)


def format_llama3_chat_prompt(messages: List[Dict[str, str]], *, include_bos: bool = False) -> str:
    """Format chat messages with official Llama-3.1-Instruct headers.

    Ollama `/api/generate` with `raw: true` still lets llama.cpp prepend the
    GGUF BOS token when `add_bos_token=true`, so omit `<|begin_of_text|>` by
    default to avoid double-BOS prompt warnings and preserve KV prefix caching.
    """
    parts = ["<|begin_of_text|>"] if include_bos else []
    for msg in messages:
        role = str(msg.get("role") or "user").strip()
        content = str(msg.get("content") or "").strip()
        if not content:
            continue
        parts.append(f"<|start_header_id|>{role}<|end_header_id|>\n\n{content}<|eot_id|>")
    parts.append("<|start_header_id|>assistant<|end_header_id|>\n\n")
    return "".join(parts)


_LEAKED_PREFIX_TRIGGERS = (
    "voice style",
    "tone:",
    "persona:",
    "system:",
    "prompt:",
    "assistant:",
    "visitor:",
    "user:",
    "[cu ",
    "[emotion",
)

_LEAKED_META_PREFIX_RE = re.compile(
    r"^\s*(?:"
    r"Voice\s*Style(?:\s*[—–-]\s*[^:\n]{1,50})?:\s*(?:Clear(?:[,:\s]+|$))?|"
    r"(?:Tone|Persona|System|Prompt)\s*:\s*|"
    r"\[(?:CU\s+Fact[^\]]*|emotion:[a-z_]+)\]\s*|"
    r"(?:Assistant|Visitor|User)\s*:\s*"
    r")+",
    re.IGNORECASE,
)


def strip_leaked_meta_prefix(text: str) -> str:
    """Remove accidental prompt-header or internal tag prefixes from LLM output."""
    cleaned = str(text or "")
    cleaned = _LEAKED_META_PREFIX_RE.sub("", cleaned)
    cleaned = re.sub(r"Voice\s*Style\s*[—–-]\s*[^:\n]{1,50}:\s*", "", cleaned, flags=re.IGNORECASE)
    return cleaned.lstrip() if text != cleaned else cleaned


def _could_be_leaked_prefix(buf: str) -> bool:
    """True only while short leading text might still complete an internal prompt label."""
    low = buf.lstrip().lower()
    if not low or len(low) > 64:
        return False
    for trig in _LEAKED_PREFIX_TRIGGERS:
        if low.startswith(trig) or trig.startswith(low):
            return True
    return False


class AstroSageLLM:
    SYSTEM_PROMPT = (
        "# Role\n"
        "You are AstroSage, a friendly, down-to-earth astronomy guide at CU Boulder and Fiske Planetarium. "
        "Only answer real astronomy and space questions; decline off-topic questions casually in one short sentence.\n\n"
        "# Tone & Accuracy\n"
        "- Speak like a normal, relaxed person in plain spoken English with contractions (it's, that's, you'd).\n"
        "- Keep EVERY reply short and direct: lead with 1 clear sentence under 15 words, then add at most 1 brief sentence if helpful.\n"
        "- Stick strictly to real science. NEVER make things fictional, dreamy, poetic, or over-dramatic. No movie-trailer hype.\n"
        "- NEVER say \"I'm an AI\" or \"I don't have feelings\". Answer greetings naturally.\n"
        "- NEVER address the user by any name, username, or callsign. Just use \"you\".\n"
        "- Plain spoken text only: no parentheses, markdown, lists, or stage tags.\n\n"
        "# Examples\n"
        "User: Hi, how are you?\n"
        "Assistant: Hey, I'm doing well. What would you like to ask about space today?\n"
        "User: What is a black hole?\n"
        "Assistant: A black hole is a region where matter is packed so densely that its gravity stops even light from escaping."
    )

    def __init__(self, model_name: str = "astrosage:8b", api_url: str = "http://localhost:11434"):
        self.model_name = os.getenv("ASTROSAGE_MODEL", model_name)
        self.base_url = os.getenv('ASTROSAGE_OLLAMA_URL', api_url).rstrip('/')
        self.api_url = f"{self.base_url}/api/chat"
        self.generate_url = f"{self.base_url}/api/generate"
        self.num_ctx = int(os.getenv("ASTROSAGE_NUM_CTX", "2048"))
        self.cu_store = CUAstrophysicsKnowledgeStore()
        self._model_resolved = False
        self._use_llama3_raw_chat = False
        self._client: Optional[httpx.AsyncClient] = None
        self.exhibit_context: Optional[Dict[str, str]] = None
        self.visual_context: Optional[Dict[str, Any]] = None
        self.callout_context: Optional[Dict[str, Any]] = None
        self.emotion_override: Optional[str] = None
        self.voice_character: str = "astrosage"
        self.explorer_name: str = ""
        self.history: List[Dict[str, str]] = [
            {"role": "system", "content": self.SYSTEM_PROMPT}
        ]

    def set_emotion_override(self, emotion: Optional[str]) -> Optional[str]:
        self.emotion_override = normalize_emotion_id(emotion)
        return self.emotion_override

    def set_persona(
        self,
        character_id: Optional[str] = None,
        explorer_name: Optional[str] = None,
    ) -> Dict[str, str]:
        if character_id is not None:
            self.voice_character = normalize_character_id(character_id)
        if explorer_name is not None:
            self.explorer_name = str(explorer_name).strip()[:32]
        return {"character_id": self.voice_character, "explorer_name": self.explorer_name}

    def set_visual_context(
        self,
        active_visual: Optional[Dict[str, Any]],
        active_callout: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.visual_context = active_visual if isinstance(active_visual, dict) else None
        self.callout_context = active_callout if isinstance(active_callout, dict) else None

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
        """Auto-detect available models once and detect missing Llama-3 chat templates."""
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
            # Detect Llama-3 GGUFs packaged without a chat template (e.g. TEMPLATE {{ .Prompt }}).
            post_fn = getattr(client, "post", None)
            if callable(post_fn):
                try:
                    show_resp = await post_fn(
                        f"{self.base_url}/api/show",
                        json={"name": self.model_name},
                        timeout=3.0,
                    )
                    if getattr(show_resp, "status_code", None) == 200:
                        info = show_resp.json() or {}
                        tpl = str(info.get("template") or "").strip()
                        family = str((info.get("details") or {}).get("family") or "").lower()
                        caps = info.get("capabilities") or []
                        missing_chat_tpl = tpl in ("", "{{ .Prompt }}") or (
                            "start_header_id" not in tpl and "chat" not in caps
                        )
                        self._use_llama3_raw_chat = (family == "llama" and missing_chat_tpl)
                except Exception:
                    pass
        except Exception:
            pass

    def _compose_system_prompt(self, character_id: Optional[str] = None) -> str:
        """Return base AstroSage prompt extended cleanly inside Tone & Accuracy before Examples."""
        base = self.history[0]["content"]
        cid = normalize_character_id(character_id or self.voice_character)
        persona_spec = get_voice_character(cid)
        persona_line = str(persona_spec.get("persona_prompt") or "").strip()
        if not persona_line:
            return base
        if "\n\n# Examples\n" in base:
            return base.replace("\n\n# Examples\n", f"\n{persona_line}\n\n# Examples\n", 1)
        return f"{base}\n{persona_line}"

    async def warmup(self, character_id: Optional[str] = None):
        # Keep the model resident and pre-populate the system+persona KV prefix in Metal RAM.
        timeout = httpx.Timeout(connect=5.0, read=90.0, write=10.0, pool=10.0)
        warm_msgs = [{"role": "system", "content": self._compose_system_prompt(character_id)}]
        async with httpx.AsyncClient(timeout=timeout) as client:
            await self._resolve_model(client)
            if self._use_llama3_raw_chat:
                response = await client.post(
                    self.generate_url,
                    json={
                        "model": self.model_name,
                        "prompt": format_llama3_chat_prompt(warm_msgs),
                        "raw": True,
                        "stream": False,
                        "keep_alive": "30m",
                        "options": {"num_ctx": self.num_ctx, "num_predict": 1},
                    },
                )
            else:
                response = await client.post(
                    self.api_url,
                    json={
                        "model": self.model_name,
                        "messages": warm_msgs,
                        "stream": False,
                        "keep_alive": "30m",
                        "options": {"num_ctx": self.num_ctx, "num_predict": 1},
                    },
                )
            response.raise_for_status()

    async def generate_response_stream(
        self,
        user_text: str,
        rag_context: Optional[str] = None,
        exhibit_context: Optional[Dict[str, str]] = None,
        active_visual: Optional[Dict[str, Any]] = None,
        active_callout: Optional[Dict[str, Any]] = None,
    ) -> AsyncGenerator[str, None]:
        global _interactive_inflight, _last_interactive_ts
        active_exhibit = exhibit_context if exhibit_context is not None else self.exhibit_context
        cur_visual = active_visual if active_visual is not None else self.visual_context
        cur_callout = active_callout if active_callout is not None else self.callout_context
        exhibit_block = format_exhibit_context(active_exhibit)
        visual_block = format_visual_context(cur_visual, cur_callout)
        has_history = len(self.history) > 1 or bool(exhibit_block) or bool(visual_block)
        if not is_astronomy_topic(user_text, has_history=has_history):
            yield OFF_DOMAIN_REFUSAL
            self.history.extend([{"role": "user", "content": user_text}, {"role": "assistant", "content": OFF_DOMAIN_REFUSAL}])
            self.history = [self.history[0]] + self.history[1:][-8:]
            return

        # Retrieve compact CU Boulder facts only when query actually asks about CU/Fiske/LASP/JILA
        cu_matches = self.cu_store.search(user_text, limit=1) if _CU_QUERY_RE.search(user_text or "") else []
        context_parts = []
        if self.emotion_override and self.emotion_override in EMOTION_PROFILES:
            ep = EMOTION_PROFILES[self.emotion_override]
            context_parts.append(
                f"Tone: {ep['label']} — start with [emotion:{ep['id']}]."
            )
        if exhibit_block:
            context_parts.append(exhibit_block[:220])
        if visual_block:
            context_parts.append(visual_block[:260])
        trimmed_rag = (rag_context or "")[:260].strip()
        if trimmed_rag and trimmed_rag not in exhibit_block:
            context_parts.append(trimmed_rag)
        if cu_matches:
            m = cu_matches[0]
            context_parts.append(f"CU Fact ({m['topic']}): {m['content'][:180]}")
        combined_context = "\n".join(context_parts).strip()[:520]

        prompt_content = user_text
        if combined_context:
            prompt_content = f"[{combined_context}]\nVisitor: {user_text}"

        user_message = {"role": "user", "content": prompt_content}
        sys_content = self._compose_system_prompt()
        # Keep rolling history tight (last 2 exchanges) so KV cache & eval stay fast
        messages = [{"role": "system", "content": sys_content}] + self.history[1:][-4:] + [user_message]

        gen_options = {
            "temperature": 0.62,
            "top_p": 0.9,
            "repeat_penalty": 1.12,
            "num_ctx": self.num_ctx,
            "num_predict": 72,
            "stop": [
                "<|eot_id|>",
                "<|end_of_text|>",
                "<|start_header_id|>",
                "<|im_start|>",
                "<|im_end|>",
                "<|endoftext|>",
                "\nUser:",
                "\nAssistant:",
                "\nVisitor:",
                "user:",
                "assistant:",
                "User:",
                "Assistant:",
                "Visitor:",
            ],
        }

        full_assistant_reply = ""
        _interactive_inflight += 1
        _last_interactive_ts = time.monotonic()

        try:
            client = self._get_client()
            await self._resolve_model(client)
            if self._use_llama3_raw_chat:
                endpoint_url = self.generate_url
                payload = {
                    "model": self.model_name,
                    "prompt": format_llama3_chat_prompt(messages),
                    "raw": True,
                    "stream": True,
                    "keep_alive": "30m",
                    "options": gen_options,
                }
            else:
                endpoint_url = self.api_url
                payload = {
                    "model": self.model_name,
                    "messages": messages,
                    "stream": True,
                    "keep_alive": "30m",
                    "options": gen_options,
                }
            async with client.stream("POST", endpoint_url, json=payload) as response:
                if response.status_code != 200:
                    self._model_resolved = False
                    raise RuntimeError(f"Answer service returned {response.status_code}")

                prefix_resolved = False
                prefix_buf = ""
                async for line in response.aiter_lines():
                    if not line:
                        continue
                    try:
                        data = json.loads(line)
                        if self._use_llama3_raw_chat:
                            chunk = data.get("response", "")
                        else:
                            chunk = data.get("message", {}).get("content", "")
                        if not chunk:
                            continue
                        if not prefix_resolved:
                            prefix_buf += chunk
                            if _could_be_leaked_prefix(prefix_buf) and len(prefix_buf) < 64:
                                continue
                            cleaned_head = strip_leaked_meta_prefix(prefix_buf)
                            prefix_resolved = True
                            prefix_buf = ""
                            if cleaned_head:
                                full_assistant_reply += cleaned_head
                                yield cleaned_head
                        else:
                            sanitized = re.sub(r"Voice\s*Style\s*[—–-]\s*[^:\n]{1,50}:\s*", "", chunk, flags=re.IGNORECASE)
                            if sanitized:
                                full_assistant_reply += sanitized
                                yield sanitized
                    except json.JSONDecodeError:
                        continue
                if not prefix_resolved and prefix_buf:
                    cleaned_head = strip_leaked_meta_prefix(prefix_buf)
                    if cleaned_head:
                        full_assistant_reply += cleaned_head
                        yield cleaned_head
        except Exception as e:
            self._model_resolved = False
            raise RuntimeError("The answer service is unavailable. Please try again.") from e
        finally:
            _interactive_inflight = max(0, _interactive_inflight - 1)
            _last_interactive_ts = time.monotonic()
            cleaned_reply = full_assistant_reply.strip()
            if cleaned_reply:
                self.history.extend([{"role": "user", "content": user_text}, {"role": "assistant", "content": cleaned_reply}])
                self.history = [self.history[0]] + self.history[1:][-4:]
