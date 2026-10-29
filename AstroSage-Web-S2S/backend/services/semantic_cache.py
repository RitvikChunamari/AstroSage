import os
import json
import re
import numpy as np
from typing import Optional, Dict, Any, List, Tuple

class SemanticCosmologyCache:
    """
    Sub-10ms Semantic Vector Cache for the most common cosmology questions.
    Uses TF-IDF + Character N-Gram feature vectorization for instant local matching
    without needing heavy remote APIs or paid embeddings.
    """
    def __init__(self, cache_file: str = None):
        if cache_file is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            cache_dir = os.getenv("ASTROSAGE_DATA_DIR", os.path.join(base_dir, "cache"))
            os.makedirs(cache_dir, exist_ok=True)
            self.cache_file = os.path.join(cache_dir, "semantic_qa_cache_planetarium_v3.json")
        else:
            self.cache_file = cache_file

        self.questions: List[str] = []
        self.answers: List[str] = []
        self.visual_ids: List[Optional[str]] = []
        self.vocab: Dict[str, int] = {}
        self.tfidf_matrix: Optional[np.ndarray] = None
        self.idf: Optional[np.ndarray] = None
        
        # Load pre-seeded curated knowledge base
        self._load_or_seed_cache()
        self._build_index()

    def _normalize(self, text: str) -> str:
        text = text.lower()
        text = re.sub(r"[^\w\s]", " ", text)
        return " ".join(text.split())

    def _get_ngrams(self, text: str) -> List[str]:
        words = self._normalize(text).split()
        ngrams = list(words)
        # Word bigrams
        for i in range(len(words) - 1):
            ngrams.append(f"{words[i]}_{words[i+1]}")
        # Word trigrams
        for i in range(len(words) - 2):
            ngrams.append(f"{words[i]}_{words[i+1]}_{words[i+2]}")
        return ngrams

    def _load_or_seed_cache(self):
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.questions = [item["question"] for item in data]
                    self.answers = [item["answer"] for item in data]
                    self.visual_ids = [item.get("visual_id") for item in data]
                    print(f"Loaded {len(self.questions)} verified cosmology entries from semantic cache.")
                    return
            except Exception as e:
                print(f"Error loading cache, re-seeding: {e}")

        # Comprehensive pre-seeded cosmology foundational Q&A pairs
        seeds = [
            {
                "question": "What is the estimated age of the universe?",
                "answer": "The universe is about 13.8 billion years old. Scientists estimate its age by studying its expansion and the faint light left over from the early universe. Would you like to know how astronomers measure that expansion?",
                "visual_id": "esa_planck_cmb"
            },
            {
                "question": "How old is the universe?",
                "answer": "The universe is about 13.8 billion years old. One of our main clues is the cosmic microwave background, light that has been traveling through space since the early universe. Would you like to explore what that early light tells us?",
                "visual_id": "esa_planck_cmb"
            },
            {
                "question": "What is a black hole?",
                "answer": "A black hole is a region where gravity is so strong that even light cannot escape once it crosses a boundary called the event horizon. Some form when massive stars collapse at the end of their lives. Would you like to know how astronomers detect black holes?",
                "visual_id": "eht_sagittarius_a"
            },
            {
                "question": "What is the black hole at the center of the Milky Way?",
                "answer": "The black hole at the center of the Milky Way is called Sagittarius A star. It has about four million times the mass of the Sun, and astronomers study it by tracking nearby stars and observing the hot gas around it. Would you like to explore how nearby stars reveal its mass?",
                "visual_id": "eht_sagittarius_a"
            },
            {
                "question": "What is dark matter?",
                "answer": "Dark matter is matter we detect through its gravitational effects rather than through light. It helps explain how galaxies move, but we still don't know what it is made of. Would you like to know how a galaxy's motion reveals dark matter?",
                "visual_id": "jwst_deep_field"
            },
            {
                "question": "What is dark energy?",
                "answer": "Dark energy is the name scientists give to whatever is causing the expansion of the universe to speed up. We can measure that acceleration, but its physical cause is still an open question. Would you like to explore how astronomers measure that acceleration?",
                "visual_id": "jwst_deep_field"
            },
            {
                "question": "What are the Pillars of Creation?",
                "answer": "The Pillars of Creation are tall clouds of gas and dust in the Eagle Nebula. Stars are forming inside them, and infrared observations help us see through some of the dust. Would you like to know how stars form inside these clouds?",
                "visual_id": "jwst_pillars_of_creation"
            },
            {
                "question": "Tell me about Chandrayaan 3",
                "answer": "Chandrayaan-3 is India's lunar mission that landed near the Moon's south pole in August 2023. Its rover studied the surface and detected elements including sulfur. Would you like to explore how its rover studied the lunar surface?",
                "visual_id": "isro_chandrayaan3_moon"
            },
            {
                "question": "What did ISRO discover on the Moon?",
                "answer": "Instruments aboard Chandrayaan-1 found evidence of water molecules on the Moon. Later, the Chandrayaan-3 rover detected sulfur and other elements in the surface material near its landing site. Would you like to know why finding water on the Moon matters?",
                "visual_id": "isro_chandrayaan3_moon"
            },
            {
                "question": "What is the James Webb Space Telescope?",
                "answer": "The James Webb Space Telescope observes the universe mainly in infrared light. That lets it study distant galaxies, stars forming inside dusty clouds, and the atmospheres of planets beyond our solar system. Would you like to explore how infrared light reveals hidden stars?",
                "visual_id": "jwst_deep_field"
            },
            {
                "question": "What is the Cosmic Microwave Background?",
                "answer": "The cosmic microwave background is light released when the universe was about 380,000 years old. As space expanded, that light stretched into microwaves that we can still measure today. Would you like to know what this light tells us about the early universe?",
                "visual_id": "esa_planck_cmb"
            },
            {
                "question": "What is gravitational lensing?",
                "answer": "Gravitational lensing happens when the gravity of a massive object bends the path of light passing nearby. It can make a distant galaxy appear magnified or stretched, helping astronomers study objects that would otherwise be harder to see. Would you like to explore what a lensed galaxy looks like?",
                "visual_id": "jwst_deep_field"
            },
            {
                "question": "Hello how are you today?",
                "answer": "Hello, welcome. I'm ready to help with your astronomy questions. What would you like to explore?",
                "visual_id": "jwst_deep_field"
            },
            {
                "question": "Hi AstroSage",
                "answer": "Hi, welcome to AstroSage. What would you like to learn about today?",
                "visual_id": "jwst_deep_field"
            }
        ]

        self.questions = [s["question"] for s in seeds]
        self.answers = [s["answer"] for s in seeds]
        self.visual_ids = [s["visual_id"] for s in seeds]
        self._save_cache()

    def _save_cache(self):
        data = [
            {"question": q, "answer": a, "visual_id": v}
            for q, a, v in zip(self.questions, self.answers, self.visual_ids)
        ]
        with open(self.cache_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def _build_index(self):
        """Constructs vector space index using TF-IDF."""
        doc_ngrams = [self._get_ngrams(q) for q in self.questions]
        
        # Build vocabulary
        vocab = {}
        for ngrams in doc_ngrams:
            for ng in ngrams:
                if ng not in vocab:
                    vocab[ng] = len(vocab)
        self.vocab = vocab
        num_docs = len(doc_ngrams)
        num_terms = len(vocab)
        
        if num_docs == 0 or num_terms == 0:
            return

        # Compute Document Frequency (DF)
        df = np.zeros(num_terms, dtype=np.float32)
        for ngrams in doc_ngrams:
            unique_terms = set(ngrams)
            for t in unique_terms:
                if t in vocab:
                    df[vocab[t]] += 1

        # Smooth IDF
        self.idf = np.log((num_docs + 1) / (df + 1)) + 1.0

        # Term Frequency matrix
        tf_matrix = np.zeros((num_docs, num_terms), dtype=np.float32)
        for doc_idx, ngrams in enumerate(doc_ngrams):
            for ng in ngrams:
                if ng in vocab:
                    tf_matrix[doc_idx, vocab[ng]] += 1
                    
        # Apply TF-IDF and L2 normalize
        tfidf = tf_matrix * self.idf
        norms = np.linalg.norm(tfidf, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        self.tfidf_matrix = tfidf / norms

    def query(self, user_query: str, threshold: float = 0.82) -> Optional[Tuple[str, Optional[str], float]]:
        """
        Fast lookup: returns (answer, visual_id, similarity_score) if confidence exceeds threshold, else None.
        Runs in < 5 milliseconds.
        """
        if not user_query or self.tfidf_matrix is None or len(self.vocab) == 0:
            return None

        query_ngrams = self._get_ngrams(user_query)
        q_vec = np.zeros(len(self.vocab), dtype=np.float32)
        for ng in query_ngrams:
            if ng in self.vocab:
                q_vec[self.vocab[ng]] += 1

        if np.sum(q_vec) == 0:
            return None

        q_tfidf = q_vec * self.idf
        q_norm = np.linalg.norm(q_tfidf)
        if q_norm == 0:
            return None
        q_tfidf = q_tfidf / q_norm

        # Cosine similarity vector
        similarities = np.dot(self.tfidf_matrix, q_tfidf)
        best_idx = int(np.argmax(similarities))
        best_score = float(similarities[best_idx])

        if best_score >= threshold:
            return self.answers[best_idx], self.visual_ids[best_idx], best_score

        return None

    def query_exact(self, text: str):
        normalized = self._normalize(text)
        for question, answer in zip(self.questions, self.answers):
            if self._normalize(question) == normalized:
                return answer
        return None

    def add_entry(self, question: str, answer: str, visual_id: Optional[str] = None):
        """Dynamically add new Q&A pair and rebuild index."""
        self.questions.append(question)
        self.answers.append(answer)
        self.visual_ids.append(visual_id)
        self._save_cache()
        self._build_index()
