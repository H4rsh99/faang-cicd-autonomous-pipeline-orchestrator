import hashlib
import json
from typing import Dict, Any, Optional

class ContentAddressableCache:
    """FAANG-Scale Build Cache (CAS) indexing step inputs to SHA-256 hashes."""

    def __init__(self):
        self.cache_store: Dict[str, Dict[str, Any]] = {}

    def compute_step_hash(self, step_name: str, cmd: str, env_vars: Dict[str, str], input_files_hash: str = "") -> str:
        """Computes deterministic SHA-256 Content-Addressable Hash for build inputs."""
        payload = f"{step_name}:{cmd}:{json.dumps(env_vars, sort_keys=True)}:{input_files_hash}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def get_cached_result(self, step_hash: str) -> Optional[Dict[str, Any]]:
        """Returns cached output if available (Cache Hit)."""
        return self.cache_store.get(step_hash)

    def store_cached_result(self, step_hash: str, output: str, exit_code: int = 0):
        """Stores step output in CAS storage."""
        self.cache_store[step_hash] = {
            "output": output,
            "exit_code": exit_code,
            "cached": True
        }
