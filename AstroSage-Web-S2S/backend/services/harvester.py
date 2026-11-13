import os
import json
import asyncio
import feedparser
import urllib.request
from datetime import datetime
from typing import List, Dict, Any, Optional
from services.cu_knowledge import extract_content_terms

class DailyKnowledgeHarvester:
    """
    Automated background ingestion pipeline.
    Harvests cutting-edge cosmology papers and mission discoveries every day from:
    1. arXiv astro-ph.CO (Cosmology and Nongalactic Astrophysics RSS)
    2. NASA Astronomy Picture of the Day (APOD)
    3. NASA Breaking News RSS
    
    100% free, zero paid subscriptions, runs locally at low priority.
    """
    def __init__(self):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.cache_dir = os.getenv("ASTROSAGE_DATA_DIR", os.path.join(base_dir, "cache"))
        os.makedirs(self.cache_dir, exist_ok=True)
        self.data_file = os.path.join(self.cache_dir, "daily_knowledge.json")
        self.items: List[Dict[str, Any]] = []
        self.load_local_data()

    def load_local_data(self):
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, "r", encoding="utf-8") as f:
                    self.items = json.load(f)
                    print(f"Loaded {len(self.items)} recent cosmological findings from local cache.")
            except Exception as e:
                print(f"Could not load daily knowledge cache: {e}")
                self.items = []

    def save_local_data(self):
        try:
            with open(self.data_file, "w", encoding="utf-8") as f:
                json.dump(self.items, f, indent=2)
        except Exception as e:
            print(f"Failed to save daily knowledge: {e}")

    async def harvest_all(self, semantic_cache=None):
        """Asynchronously harvest all feeds without blocking the event loop."""
        print("[Harvester] Starting daily cosmic knowledge ingestion...")
        loop = asyncio.get_running_loop()
        
        # Run network requests in background thread pool
        new_items = await loop.run_in_executor(None, self._fetch_all_sync)
        if new_items:
            # Merge and de-duplicate by title
            existing_titles = {item["title"].lower() for item in self.items}
            added_count = 0
            for item in new_items:
                if item["title"].lower() not in existing_titles:
                    self.items.insert(0, item)
                    existing_titles.add(item["title"].lower())
                    added_count += 1
            
            # Keep the latest 100 most recent findings
            self.items = self.items[:100]
            self.save_local_data()
            print(f"[Harvester] Ingestion complete. Added {added_count} new discoveries. Total: {len(self.items)}")

    def get_cu_learning_stats(self) -> Dict[str, Any]:
        return {
            "total_discoveries": len(self.items),
            "cu_related_findings": len([i for i in self.items if 'colorado' in (i.get('summary', '') + i.get('title', '')).lower()]),
            "last_harvest": self.items[0].get('timestamp', '') if self.items else 'N/A'
        }

    async def train_and_update_knowledge(self, semantic_cache=None) -> Dict[str, Any]:
        await self.harvest_all(semantic_cache)
        return self.get_cu_learning_stats()

    def _fetch_all_sync(self) -> List[Dict[str, Any]]:
        import ssl
        import certifi
        ssl_ctx = ssl.create_default_context(cafile=certifi.where())
        fetched = []
        
        # 1. Harvest arXiv Cosmology RSS
        try:
            arxiv_url = "https://rss.arxiv.org/rss/astro-ph.CO"
            feed = feedparser.parse(urllib.request.urlopen(urllib.request.Request(arxiv_url, headers={"User-Agent": "AstroSage-Local-Agent"}), context=ssl_ctx, timeout=10).read())
            for entry in feed.entries[:10]:
                title = entry.get("title", "").replace("\n", " ").strip()
                summary = entry.get("summary", "").replace("\n", " ").strip()
                # Clean html tags from summary
                summary = summary.replace("<p>", "").replace("</p>", "").strip()
                link = entry.get("link", "")
                fetched.append({
                    "source": "arXiv astro-ph.CO (Cosmology)",
                    "title": title,
                    "summary": summary[:1800],
                    "link": link,
                    "timestamp": datetime.now().isoformat()
                })
        except Exception as e:
            print(f"[Harvester] arXiv fetch notice: {e}")

        # 2. Harvest NASA APOD (100% Free Public API)
        try:
            import ssl
            import certifi
            ssl_ctx = ssl.create_default_context(cafile=certifi.where())
            apod_url = "https://api.nasa.gov/planetary/apod?api_key=DEMO_KEY"
            req = urllib.request.Request(apod_url, headers={"User-Agent": "AstroSage-Local-Agent"})
            with urllib.request.urlopen(req, context=ssl_ctx, timeout=5) as response:
                if response.status == 200:
                    data = json.loads(response.read().decode("utf-8"))
                    fetched.append({
                        "source": "NASA Astronomy Picture of the Day",
                        "title": data.get("title", "NASA APOD"),
                        "summary": data.get("explanation", "")[:1800],
                        "image_url": data.get("url", ""),
                        "link": "https://apod.nasa.gov",
                        "timestamp": data.get("date", datetime.now().isoformat())
                    })
        except Exception as e:
            print(f"[Harvester] NASA APOD notice: {e}")


        # 3. Harvest NASA Breaking News RSS
        try:
            nasa_rss = "https://www.nasa.gov/news-release/feed/"
            feed = feedparser.parse(urllib.request.urlopen(urllib.request.Request(nasa_rss, headers={"User-Agent": "AstroSage-Local-Agent"}), context=ssl_ctx, timeout=10).read())
            for entry in feed.entries[:5]:
                title = entry.get("title", "").strip()
                summary = entry.get("summary", "").strip()
                fetched.append({
                    "source": "NASA Breaking News",
                    "title": title,
                    "summary": summary[:1800] if len(summary) > 250 else summary,
                    "link": entry.get("link", ""),
                    "timestamp": datetime.now().isoformat()
                })
        except Exception as e:
            print(f"[Harvester] NASA news notice: {e}")

        # 4. Daily Internet Harvester for University of Colorado Boulder Astrophysics & Space Discoveries
        try:
            cu_arxiv = "http://export.arxiv.org/api/query?search_query=cat:astro-ph+AND+(all:%22University+of+Colorado%22+OR+all:LASP+OR+all:JILA)&start=0&max_results=8&sortBy=submittedDate&sortOrder=descending"
            feed = feedparser.parse(urllib.request.urlopen(urllib.request.Request(cu_arxiv, headers={"User-Agent": "AstroSage-Local-Agent"}), context=ssl_ctx, timeout=10).read())
            for entry in feed.entries[:6]:
                title = entry.get("title", "").replace("\n", " ").strip()
                summary = entry.get("summary", "").replace("\n", " ").strip()
                summary = summary.replace("<p>", "").replace("</p>", "").strip()
                link = entry.get("link", "")
                fetched.append({
                    "source": "CU Boulder / LASP Astrophysics Research",
                    "category": "CU Astrophysics",
                    "title": f"CU Research: {title}",
                    "summary": summary[:1800],
                    "link": link,
                    "timestamp": datetime.now().isoformat()
                })
        except Exception as e:
            print(f"[Harvester] CU Boulder astrophysics fetch notice: {e}")

        return fetched

    def get_recent_context(self, user_query: str) -> Optional[str]:
        """
        Retrieves relevant daily findings to inject into the LLM prompt
        when the user asks about recent discoveries, news, or latest updates.
        """
        if not self.items:
            return None
            
        q_lower = user_query.lower()
        is_cu_query = any(w in q_lower for w in ["cu", "boulder", "fiske", "lasp", "maven", "jila", "sommers", "colorado"])
        if is_cu_query:
            cu_items = [item for item in self.items if "cu" in item.get("source", "").lower() or item.get("category") == "CU Astrophysics" or "colorado" in item.get("title", "").lower() or "lasp" in item.get("title", "").lower()]
            if cu_items:
                lines = ["Latest CU Boulder Astrophysics Discoveries:"]
                for it in cu_items[:2]:
                    lines.append(f"- [{it['source']}] {it['title']}: {it['summary'][:260]}")
                return "\n".join(lines)

        needs_latest = any(w in q_lower for w in ["latest", "recent", "news", "today", "new discovery", "new paper", "current finding", "what's new", "whats new"])
        
        if needs_latest:
            # Pick top 2 most recent items cleanly bounded for low prompt latency
            context_lines = ["Recent astrophysical and cosmological updates:"]
            for item in self.items[:2]:
                context_lines.append(f"- [{item['source']}] {item['title']}: {item['summary'][:260]}")
            return "\n".join(context_lines)

        # Keyword matching against harvested articles (whole words, stopwords excluded)
        q_terms = extract_content_terms(q_lower, min_len=4)
        if not q_terms:
            return None
        matches = []
        for item in self.items:
            t_terms = extract_content_terms(item.get("title", ""), min_len=5)
            if q_terms & t_terms:
                matches.append(item)
                if len(matches) >= 2:
                    break

        if matches:
            context_lines = ["Current related observations:"]
            for item in matches:
                context_lines.append(f"- [{item['source']}] {item['title']}: {item['summary'][:260]}")
            return "\n".join(context_lines)

        return None
