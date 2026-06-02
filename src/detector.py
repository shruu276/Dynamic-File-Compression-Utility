import mimetypes
import math
from collections import Counter
from typing import Dict, Optional, Any

# Dictionary mapping common magic bytes to their respective types/formats
MAGIC: Dict[bytes, str] = {
    b"\x1F\x8B": "gzip",
    b"\x42\x5A\x68": "bz2",
    b"\xFD\x37\x7A\x58\x5A\x00": "xz",  # lzma
    b"\x28\xB5\x2F\xFD": "zstd",
    b"\xFF\xD8\xFF": "jpeg",
    b"\x89PNG\r\n\x1a\n": "png",
    b"%PDF": "pdf",
    b"PK\x03\x04": "zip",
    b"HUFF": "huffman",  # Custom magic byte for our Huffman format
}

def magic_type(path: str) -> Optional[str]:
    """
    Check the beginning of the file for known magic bytes to identify its type.
    """
    try:
        with open(path, 'rb') as f:
            head = f.read(16)
        for magic_bytes, codec_type in MAGIC.items():
            if head.startswith(magic_bytes):
                return codec_type
    except IOError:
        pass
    return None

def sample_stats(path: str, sample_size: int = 256 * 1024) -> Dict[str, Any]:
    """
    Read a sample chunk from the file and calculate key statistical parameters:
    1. Shannon Entropy (0.0 to 8.0, higher means less predictable/more random)
    2. Text Ratio (ratio of printable ASCII characters + standard whitespaces to total bytes)
    3. Newline count in the sample chunk
    """
    try:
        with open(path, 'rb') as f:
            buf = f.read(sample_size)
    except IOError:
        return {"entropy": 0.0, "text_ratio": 0.0, "nl": 0}

    if not buf:
        return {"entropy": 0.0, "text_ratio": 0.0, "nl": 0}

    total = len(buf)
    
    # 1. Calculate Shannon Entropy
    counter = Counter(buf)
    entropy = -sum((count / total) * math.log2(count / total) for count in counter.values())

    # 2. Calculate Text Ratio (printable ASCII 32-126, plus tab, newline, carriage return)
    text_chars_count = sum(1 for byte in buf if 32 <= byte <= 126 or byte in (9, 10, 13))
    text_ratio = text_chars_count / total

    # 3. Calculate Newline Count
    nl_count = buf.count(b'\n')

    return {
        "entropy": entropy,
        "text_ratio": text_ratio,
        "nl": nl_count
    }

def guess_mime(path: str) -> str:
    """
    Guess the MIME type using python's built-in mimetypes library.
    Defaults to 'application/octet-stream' if unknown.
    """
    # Ensure mimetypes is initialized
    if not mimetypes.inited:
        mimetypes.init()
    mime_type, _ = mimetypes.guess_type(path)
    return mime_type or "application/octet-stream"
