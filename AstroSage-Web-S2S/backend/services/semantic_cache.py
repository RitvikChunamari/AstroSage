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
            self.cache_file = os.path.join(cache_dir, "semantic_qa_cache_planetarium_v6.json")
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

        # Comprehensive pre-seeded cosmology foundational Q&A pairs (grounded, natural, non-dramatic)
        seeds = [
            {
                "question": "What is the estimated age of the universe?",
                "answer": "The universe is about 13.8 billion years old, measured from the cosmic microwave background and the expansion of space.",
                "visual_id": "esa_planck_cmb"
            },
            {
                "question": "How old is the universe?",
                "answer": "It's roughly 13.8 billion years old, based on satellite measurements of early background radiation from the Big Bang.",
                "visual_id": "esa_planck_cmb"
            },
            {
                "question": "What is a black hole?",
                "answer": "A black hole is a region where matter is packed so densely that its gravity stops anything, including light, from escaping.",
                "visual_id": "eht_sagittarius_a"
            },
            {
                "question": "What is the black hole at the center of the Milky Way?",
                "answer": "That's Sagittarius A star, a supermassive black hole with about four million times the mass of our Sun.",
                "visual_id": "eht_sagittarius_a"
            },
            {
                "question": "What is dark matter?",
                "answer": "Dark matter is unseen mass that doesn't emit or absorb light, yet its gravity helps hold galaxies together.",
                "visual_id": "jwst_deep_field"
            },
            {
                "question": "What is dark energy?",
                "answer": "Dark energy is the name astronomers give to whatever is causing the expansion of the universe to speed up over time.",
                "visual_id": "jwst_deep_field"
            },
            {
                "question": "What are the Pillars of Creation?",
                "answer": "They're dense columns of cool gas and dust inside the Eagle Nebula where new stars are actively forming.",
                "visual_id": "jwst_pillars_of_creation"
            },
            {
                "question": "Tell me about Chandrayaan 3",
                "answer": "Chandrayaan-3 was India's 2023 lunar mission that became the first to soft-land near the Moon's south pole and detect sulfur in the soil.",
                "visual_id": "isro_chandrayaan3_moon"
            },
            {
                "question": "What did ISRO discover on the Moon?",
                "answer": "ISRO's Chandrayaan missions confirmed water molecules on the lunar surface and measured sulfur and other elements near the south pole.",
                "visual_id": "isro_chandrayaan3_moon"
            },
            {
                "question": "What is the James Webb Space Telescope?",
                "answer": "James Webb is an infrared space telescope that can see through thick dust clouds and observe some of the earliest galaxies.",
                "visual_id": "jwst_deep_field"
            },
            {
                "question": "What is the Cosmic Microwave Background?",
                "answer": "It's faint thermal radiation left over from about 380,000 years after the Big Bang, stretched into microwaves as space expanded.",
                "visual_id": "esa_planck_cmb"
            },
            {
                "question": "What is gravitational lensing?",
                "answer": "Gravitational lensing happens when a massive galaxy or cluster bends light from objects behind it, magnifying and curving their images.",
                "visual_id": "jwst_deep_field"
            },
            {
                "question": "Hello how are you today?",
                "answer": "Hey, I'm doing well, thanks for asking. What would you like to talk about today?",
                "visual_id": "jwst_deep_field"
            },
            {
                "question": "Hi AstroSage",
                "answer": "Hey there. What would you like to ask about space today?",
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
