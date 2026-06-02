import os
import gzip
import bz2
import lzma
import json
import hashlib
import time
import pathlib
from typing import Optional, Dict, Any

# Try loading third-party libraries; fall back to dummy objects if not installed
try:
    import zstandard as zstd
except ImportError:
    zstd = None

try:
    import brotli
except ImportError:
    brotli = None

from src.huffman import huffman_compress
from src.strategy import choose_strategy, Plan

def sha256_file(path: str) -> str:
    """
    Calculate SHA-256 hash of a file efficiently by reading in chunks.
    """
    sha256_hash = hashlib.sha256()
    with open(path, "rb") as f:
        # Read in 1MB chunks
        for byte_block in iter(lambda: f.read(1024 * 1024), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

def compress_file(src: str, dst: Optional[str] = None, mode: str = "auto", dict_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Compress a file using either the custom Huffman engine or an adaptive codec strategy.
    Writes the compressed file along with a metadata manifest file (.dfc.json).
    """
    src_path = pathlib.Path(src)
    if not src_path.exists():
        raise FileNotFoundError(f"Source file {src} does not exist.")

    # 1. Determine strategy plan
    valid_codecs = {"gzip", "bz2", "lzma", "zstd", "brotli", "huffman", "store"}
    if mode in valid_codecs:
        default_chunk = 1024 * 1024
        levels = {"zstd": 6, "brotli": 5, "gzip": 6, "bz2": 9, "lzma": 6, "huffman": 1, "store": 0}
        plan = Plan(codec=mode, level=levels[mode], chunk=default_chunk, threads=0, store=(mode == "store"))
    else:
        plan = choose_strategy(src, mode)

    # 2. Check for third-party dependencies if selected
    if plan.codec == "zstd" and zstd is None:
        # Fall back to gzip if zstandard is not installed
        plan.codec = "gzip"
        plan.level = min(plan.level, 9)
    if plan.codec == "brotli" and brotli is None:
        plan.codec = "gzip"
        plan.level = min(plan.level, 9)

    # 3. Setup destination path
    ext_map = {
        "store": ".store",
        "huffman": ".huff",
        "zstd": ".zst",
        "brotli": ".br",
        "gzip": ".gz",
        "bz2": ".bz2",
        "lzma": ".xz"
    }
    
    suffix = ext_map.get(plan.codec, ".compressed")
    dst_file = dst or str(src_path) + suffix
    dst_path = pathlib.Path(dst_file)

    # Dictionary statistics
    dict_size = 0
    if dict_path and plan.codec == "zstd" and zstd:
        plan.dict_id = pathlib.Path(dict_path).stem
        dict_data = pathlib.Path(dict_path).read_bytes()
        dict_size = len(dict_data)
        zstd_dict = zstd.ZstdCompressionDict(dict_data)
    else:
        zstd_dict = None

    t0 = time.time()

    # 4. Perform compression based on codec
    if plan.codec == "store":
        # Copy file as-is
        with open(src, "rb") as fi, open(dst_file, "wb") as fo:
            for chunk in iter(lambda: fi.read(1024 * 1024), b""):
                fo.write(chunk)

    elif plan.codec == "huffman":
        # DSA Custom Huffman Engine
        raw_data = src_path.read_bytes()
        compressed_bytes = huffman_compress(raw_data)
        dst_path.write_bytes(compressed_bytes)

    elif plan.codec == "zstd" and zstd:
        # Modern zstd streaming compression
        if zstd_dict:
            cctx = zstd.ZstdCompressor(level=plan.level, dict_data=zstd_dict)
        else:
            cctx = zstd.ZstdCompressor(level=plan.level, threads=plan.threads)
            
        with open(src, "rb") as fi, open(dst_file, "wb") as fo:
            with cctx.stream_writer(fo) as zw:
                for chunk in iter(lambda: fi.read(plan.chunk), b''):
                    zw.write(chunk)

    elif plan.codec == "brotli" and brotli:
        # Brotli streaming compression
        # quality ranges from 0 to 11
        compressor = brotli.Compressor(quality=plan.level)
        with open(src, "rb") as fi, open(dst_file, "wb") as fo:
            for chunk in iter(lambda: fi.read(plan.chunk), b''):
                fo.write(compressor.process(chunk))
            fo.write(compressor.finish())

    elif plan.codec == "gzip":
        # Standard GZIP compression
        with open(src, "rb") as fi, gzip.open(dst_file, "wb", compresslevel=plan.level) as fo:
            for chunk in iter(lambda: fi.read(plan.chunk), b''):
                fo.write(chunk)

    elif plan.codec == "bz2":
        # Standard BZ2 compression (compress level max is 9)
        level = min(plan.level, 9)
        with open(src, "rb") as fi, bz2.open(dst_file, "wb", compresslevel=level) as fo:
            for chunk in iter(lambda: fi.read(plan.chunk), b''):
                fo.write(chunk)

    elif plan.codec == "lzma":
        # Standard LZMA (xz) compression
        preset = min(plan.level, 9)
        with open(src, "rb") as fi, lzma.open(dst_file, "wb", preset=preset) as fo:
            for chunk in iter(lambda: fi.read(plan.chunk), b''):
                fo.write(chunk)

    else:
        raise ValueError(f"Unknown codec: {plan.codec}")

    duration = time.time() - t0

    # 5. Create manifest metadata report
    orig_bytes = src_path.stat().st_size
    out_bytes = dst_path.stat().st_size
    
    # Avoid division by zero for empty files
    ratio = out_bytes / orig_bytes if orig_bytes > 0 else 1.0

    manifest = {
        "source": str(src_path.resolve()),
        "output": str(dst_path.resolve()),
        "codec": plan.codec,
        "level": plan.level,
        "chunk": plan.chunk,
        "dict_id": plan.dict_id,
        "dict_size": dict_size,
        "sha256": sha256_file(src),
        "orig_bytes": orig_bytes,
        "out_bytes": out_bytes,
        "compression_ratio": ratio,
        "duration_seconds": duration,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
    }

    # Write manifest sidecar file
    manifest_path = dst_file + ".dfc.json"
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)

    return manifest
