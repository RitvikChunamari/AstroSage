import os
import json
import asyncio
import urllib.request
from typing import Dict, Any, Optional

class AstroSageModelUpdater:
    """
    Automated background watcher for AstroSage model releases and GGUF updates.
    Checks the free HuggingFace Hub API for newly committed model weights or quantized releases.
    """
    def __init__(self, repo_id: str = "AstroSage/AstroSage-8B"):
        self.repo_id = repo_id
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.cache_dir = os.getenv("ASTROSAGE_DATA_DIR", os.path.join(base_dir, "cache"))
        os.makedirs(self.cache_dir, exist_ok=True)
        self.version_file = os.path.join(self.cache_dir, "model_version.json")
        self.last_sha: Optional[str] = None
        self._load_cached_version()

    def _load_cached_version(self):
        if os.path.exists(self.version_file):
            try:
                with open(self.version_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.last_sha = data.get("sha")
            except Exception:
                pass

    def _save_cached_version(self, sha: str):
        self.last_sha = sha
        try:
            with open(self.version_file, "w", encoding="utf-8") as f:
                json.dump({"sha": sha, "repo": self.repo_id}, f)
        except Exception:
            pass

    async def check_for_updates(self) -> Dict[str, Any]:
        """
        Non-blocking background check for new AstroSage model updates.
        Returns update status dictionary.
        """
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, self._check_sync)

    def _check_sync(self) -> Dict[str, Any]:
        api_url = f"https://huggingface.co/api/models/{self.repo_id}"
        req = urllib.request.Request(api_url, headers={"User-Agent": "AstroSage-Local-Agent"})
        try:
            with urllib.request.urlopen(req, timeout=5) as response:
                if response.status == 200:
                    data = json.loads(response.read().decode("utf-8"))
                    current_sha = data.get("sha", "")
                    
                    if not self.last_sha:
                        self._save_cached_version(current_sha)
                        return {"status": "current", "sha": current_sha, "message": "Initialized version tracking."}
                        
                    if current_sha and current_sha != self.last_sha:
                        print(f"[ModelUpdater] New AstroSage release detected: {current_sha[:8]}")
                        self._save_cached_version(current_sha)
                        return {
                            "status": "update_available",
                            "new_sha": current_sha,
                            "previous_sha": self.last_sha,
                            "message": f"A newer AstroSage model revision is available ({current_sha[:8]})."
                        }
                    else:
                        return {"status": "up_to_date", "sha": self.last_sha, "message": "AstroSage model is up to date."}
        except Exception as e:
            return {"status": "check_failed", "error": str(e)}

        return {"status": "unknown"}
