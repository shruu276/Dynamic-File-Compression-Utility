from dataclasses import dataclass
from typing import Optional
from src.detector import magic_type, sample_stats, guess_mime

@dataclass
class Plan:
    codec: str
    level: int
    chunk: int
    threads: int
    store: bool = False
    dict_id: Optional[str] = None

def choose_strategy(path: str, mode: str = "auto") -> Plan:
    """
    Select the optimal compression plan based on file properties and mode.
    Modes:
      - 'auto': Content-aware heuristic selection
      - 'fast': Prioritize speed (low-level zstd or gzip)
      - 'balanced': Compromise between ratio and CPU usage (default zstd)
      - 'max': Prioritize ratio (high-level lzma/xz)
    """
    # 1. Check magic type. If file is already compressed, store as-is.
    mt = magic_type(path)
    if mt in {"gzip", "bz2", "xz", "zstd", "jpeg", "png", "zip", "pdf"}:
        return Plan(codec="store", level=0, chunk=0, threads=0, store=True)

    # 2. Get MIME and entropy metrics
    mime = guess_mime(path)
    stats = sample_stats(path)
    
    entropy = stats["entropy"]
    text_ratio = stats["text_ratio"]
    
    # Heuristic text detection
    is_texty = text_ratio > 0.7 and entropy < 7.7
    
    # 3. Handle explicit speed/ratio modes
    if mode == "fast":
        return Plan(codec="zstd", level=3, chunk=1024 * 1024, threads=0)
    elif mode == "max":
        return Plan(codec="lzma", level=7, chunk=1024 * 1024, threads=0)
    elif mode == "balanced":
        return Plan(codec="zstd", level=6, chunk=2 * 1024 * 1024, threads=0)

    # 4. 'auto' Mode (heuristic-based content routing)
    # Check already-compressed media based on MIME type
    if mime.startswith("image/") or mime.startswith("video/") or mime.startswith("audio/"):
        return Plan(codec="store", level=0, chunk=0, threads=0, store=True)

    # If it is highly repetitive text (CSV, JSON, XML, Logs, etc.)
    if "text" in mime or is_texty or mime in {"application/json", "application/xml", "application/javascript"}:
        # Brotli excels at web asset text; zstd excels at logs/datasets
        if mime in {"text/html", "text/css", "application/javascript"}:
            return Plan(codec="brotli", level=5, chunk=1024 * 1024, threads=0)
        else:
            # High quality zstd for general text and logs
            return Plan(codec="zstd", level=8, chunk=4 * 1024 * 1024, threads=0)
            
    # If the entropy is extremely low (meaning it is highly compressible binary)
    if entropy < 3.0:
        return Plan(codec="lzma", level=5, chunk=1024 * 1024, threads=0)

    # Fallback default plan: zstd level 6
    return Plan(codec="zstd", level=6, chunk=2 * 1024 * 1024, threads=0)
