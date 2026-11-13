"""
Comprehensive Knowledge Store for University of Colorado Boulder Astrophysics & Fiske Planetarium.
Contains verified research dossiers, mission history, facilities, faculty, alumni, and discoveries.
Used by AstroSageLLM, RAG context retrieval, and Trivia question generation.
"""
import re
from typing import Dict, List, Any, Optional

_QUERY_STOPWORDS = frozenset({
    "what", "which", "where", "when", "while", "whose", "whom",
    "this", "that", "these", "those", "there", "their", "them", "they", "then", "than",
    "more", "most", "some", "many", "much", "such", "about", "with", "from", "into",
    "onto", "over", "under", "after", "before", "between", "through", "during", "above", "below",
    "have", "having", "been", "being", "were", "does", "doing", "done",
    "will", "would", "could", "should", "might", "must",
    "just", "only", "also", "very", "even", "here", "your", "ours", "mine", "hers",
    "tell", "explain", "know", "like", "want", "need", "give", "make", "made",
    "work", "works", "happen", "happens", "happened", "really", "actually",
    "anything", "something", "everything", "nothing", "question", "answer",
})


def extract_content_terms(text: str, min_len: int = 4) -> set[str]:
    """Return meaningful lowercase alphanumeric tokens excluding conversational stopwords."""
    if not text:
        return set()
    return {
        tok
        for tok in re.findall(rf"[a-z0-9]{{{min_len},}}", text.lower())
        if tok not in _QUERY_STOPWORDS
    }

CU_ASTROPHYSICS_FACTS = [
    {
        "category": "Fiske Planetarium",
        "topic": "Dome & Projection System",
        "content": "Fiske Planetarium at CU Boulder features a 65-foot (20-meter) diameter dome, making it one of the largest planetariums in the United States. It utilizes an 8K Digistar fulldome digital projection system alongside the classic Minolta Megastar IIA optical projector that projects 10 million distinct stars.",
        "keywords": ["fiske", "planetarium", "dome", "8k", "digistar", "megastar", "projector", "seats", "204"]
    },
    {
        "category": "Fiske Planetarium",
        "topic": "History & Location",
        "content": "Fiske Planetarium opened in 1975 thanks to a generous bequest from Wallace Franz Fiske (class of 1917). Located on Regent Drive on the CU Boulder campus next to Sommers-Bausch Observatory, Fiske serves over 100,000 visitors annually with astronomical shows, live star talks by CU researchers, and laser performances.",
        "keywords": ["fiske", "wallace", "1975", "regent", "boulder", "sommers-bausch"]
    },
    {
        "category": "LASP",
        "topic": "Planetary Missions Record",
        "content": "The Laboratory for Atmospheric and Space Physics (LASP) at CU Boulder was founded in 1948, predating NASA. LASP is the only university research institute in the world to have designed, built, and operated scientific instruments that have visited every single planet in the Solar System, as well as Pluto and the Sun.",
        "keywords": ["lasp", "every planet", "solar system", "1948", "predates nasa", "instruments"]
    },
    {
        "category": "LASP",
        "topic": "MAVEN Mars Mission",
        "content": "NASA's MAVEN (Mars Atmosphere and Volatile EvolutioN) mission was conceived, developed, and led by scientists at CU Boulder's LASP. MAVEN entered orbit around Mars in 2014 and revealed how the solar wind and radiation stripped away over 90% of the Martian atmosphere and surface water over billions of years.",
        "keywords": ["maven", "mars", "atmosphere", "water", "solar wind", "lasp", "bruce jakosky", "shannon curry"]
    },
    {
        "category": "LASP",
        "topic": "Student Dust Counter on New Horizons",
        "content": "The Student Dust Counter (SDC) aboard NASA's New Horizons spacecraft to Pluto was designed, built, tested, and operated entirely by CU Boulder undergraduate and graduate students at LASP. It has traveled over 5 billion miles and holds the world record for the most distant student-built instrument ever operated.",
        "keywords": ["sdc", "student dust counter", "new horizons", "pluto", "student built", "lasp"]
    },
    {
        "category": "LASP",
        "topic": "Cassini UVIS & Saturn's Rings",
        "content": "CU Boulder LASP Professor Larry Esposito served as Principal Investigator for the Ultraviolet Imaging Spectrograph (UVIS) on NASA's Cassini spacecraft at Saturn. UVIS discovered active water-ice geysers erupting from the south pole of moon Enceladus and mapped the intricate clumping structure of Saturn's rings.",
        "keywords": ["cassini", "uvis", "saturn", "rings", "enceladus", "geysers", "larry esposito", "lasp"]
    },
    {
        "category": "LASP",
        "topic": "Solar Irradiance & Climate (SORCE & TSIS-1)",
        "content": "LASP leads global measurement of solar energy input to Earth through missions including SORCE and TSIS-1 (Total and Spectral Solar Irradiance Sensor) aboard the International Space Station, measuring solar variability with accuracy down to parts-per-million.",
        "keywords": ["tsis", "sorce", "solar irradiance", "sun", "energy", "iss", "climate", "lasp"]
    },
    {
        "category": "CASA",
        "topic": "Cosmic Origins Spectrograph (Hubble)",
        "content": "The Center for Astrophysics and Space Astronomy (CASA) at CU Boulder designed and built the Cosmic Origins Spectrograph (COS), installed on the Hubble Space Telescope during Space Shuttle mission STS-125 in 2009. COS is the most sensitive ultraviolet spectrograph ever flown, analyzing the cosmic web and intergalactic gas.",
        "keywords": ["casa", "cos", "cosmic origins spectrograph", "hubble", "sts-125", "ultraviolet", "spectrograph"]
    },
    {
        "category": "JILA",
        "topic": "Bose-Einstein Condensate (Nobel 2001)",
        "content": "JILA, a joint institute between CU Boulder and NIST founded in 1962, was the site of the creation of the world's first Bose-Einstein Condensate (BEC) in 1995. CU physics professors Carl Wieman and Eric Cornell cooled rubidium atoms to 20 nanokelvins above absolute zero, earning the 2001 Nobel Prize in Physics.",
        "keywords": ["jila", "bose-einstein", "bec", "nobel", "carl wieman", "eric cornell", "rubidium", "absolute zero"]
    },
    {
        "category": "JILA",
        "topic": "Optical Atomic Clocks (Jun Ye)",
        "content": "JILA Fellow and CU Boulder Professor Jun Ye created the world's most precise optical strontium atomic clock. The clock is so extraordinarily accurate it would lose less than one second over 30 billion years (longer than the age of the universe) and can measure gravitational time dilation over fractions of a millimeter.",
        "keywords": ["jila", "jun ye", "atomic clock", "strontium", "optical lattice", "general relativity", "time dilation"]
    },
    {
        "category": "JILA",
        "topic": "Optical Frequency Comb (Nobel 2005)",
        "content": "CU Boulder and JILA physicist John L. 'Jan' Hall was awarded the 2005 Nobel Prize in Physics for developing the optical frequency comb technique, enabling laser-based precision measurements of optical frequencies and light waves with unprecedented accuracy.",
        "keywords": ["jan hall", "john hall", "frequency comb", "nobel", "laser", "precision spectroscopy", "jila"]
    },
    {
        "category": "Sommers-Bausch Observatory",
        "topic": "Telescopes & Astronomical Training",
        "content": "The Sommers-Bausch Observatory (SBO) is operated by CU Boulder's Department of Astrophysical and Planetary Sciences (APS). SBO houses 24-inch, 18-inch, and 16-inch reflecting telescopes, solar viewing heliostats, and research-grade CCD cameras, serving as an on-campus teaching and observing laboratory.",
        "keywords": ["sommers-bausch", "sbo", "observatory", "telescope", "24-inch", "aps", "campus"]
    },
    {
        "category": "Alumni Astronauts",
        "topic": "Kalpana Chawla & Space Pioneers",
        "content": "CU Boulder has educated 20 NASA astronauts. Among them is Kalpana Chawla (PhD 1988 Aerospace Engineering), the first woman of Indian origin in space; Scott Carpenter (BS 1949), original Mercury 7 astronaut aboard Aurora 7; Ellison Onizuka; Vance Brand (Apollo-Soyuz); and John Grunsfeld (Hubble repair astronaut).",
        "keywords": ["kalpana chawla", "scott carpenter", "ellison onizuka", "vance brand", "john grunsfeld", "astronauts", "alumni", "20 astronauts"]
    },
    {
        "category": "APS",
        "topic": "Exoplanet Atmospheres & Kepler Science",
        "content": "Astronomers in CU Boulder's APS department pioneered techniques to detect exoplanetary atmospheres using transmission spectroscopy during stellar transits, and contributed fundamental discoveries to NASA's Kepler and TESS missions.",
        "keywords": ["exoplanet", "kepler", "tess", "atmosphere", "transit", "aps", "boulder"]
    },
    {
        "category": "APS",
        "topic": "Lunar & Space Radio Astronomy",
        "content": "CU Boulder Professor Jack Burns leads the Network for Exploration and Space Science (NESS), designing radio telescopes for the far side of the Moon (such as ROLSES and LuSEE-Night) to peer into the Cosmic Dark Ages before the first stars ignited.",
        "keywords": ["jack burns", "lunar", "far side", "radio astronomy", "dark ages", "ness", "lusee"]
    }
]

class CUAstrophysicsKnowledgeStore:
    def __init__(self):
        self.facts = CU_ASTROPHYSICS_FACTS
        self._fact_terms = [extract_content_terms(f["content"], min_len=4) for f in self.facts]

    def search(self, query: str, limit: int = 3) -> List[Dict[str, Any]]:
        q_lower = query.lower()
        q_terms = extract_content_terms(q_lower, min_len=4)
        scored = []
        for idx, fact in enumerate(self.facts):
            kw_score = 0
            for kw in fact["keywords"]:
                if re.search(rf"\b{re.escape(kw.lower())}\b", q_lower):
                    kw_score += 3
            content_hits = len(q_terms & self._fact_terms[idx])
            score = kw_score + content_hits
            if kw_score >= 3 or content_hits >= 2:
                scored.append((score, fact))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [item[1] for item in scored[:limit]]

    def get_full_overview(self) -> str:
        lines = ["=== University of Colorado Boulder Astrophysics & Fiske Planetarium Corpus ==="]
        for f in self.facts:
            lines.append(f"[{f['category']} - {f['topic']}]: {f['content']}")
        return "\n".join(lines)
