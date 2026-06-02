import os
import gzip
import bz2
import lzma
import json
import hashlib
import pathlib
from typing import Optional

# Try loading third-party libraries; fall back to dummy objects if not installed
try:
    import zstandard as zstd
except ImportError:
    zstd = None

try:
    import brotli
except ImportError:
    brotli = None

from src.huffman import huffman_decompress

def sha256_stream(fp) -> str:
    """
    Compute SHA-256 checksum of an open binary file stream.
    """
    h = hashlib.sha256()
    for chunk in iter(lambda: fp.read(1024 * 1024), b""):
        h.update(chunk)
    return h.hexdigest()

def decompress(src: str, dst: Optional[str] = None, dict_path: Optional[str] = None) -> str:
    """
    Decompress a file based on its file extension.
    Exposes support for all codecs (zstd, brotli, gzip, bz2, lzma, huffman, store).
    Returns the path to the decompressed file.
    """
    src_path = pathlib.Path(src)
    if not src_path.exists():
        raise FileNotFoundError(f"Source file {src} does not exist.")

    # 1. Map extension to codec
    ext = src_path.suffix.lower()
    ext_to_codec = {
        ".zst": "zstd", ".zstd": "zstd", ".zstandard": "zstd",
        ".br": "brotli", ".brotli": "brotli",
        ".gz": "gzip", ".gzip": "gzip",
        ".bz2": "bz2", ".bzip2": "bz2",
        ".xz": "lzma", ".lzma": "lzma",
        ".huff": "huffman", ".huffman": "huffman",
        ".store": "store"
    }
    
    if ext not in ext_to_codec:
        raise ValueError(f"Unsupported file extension for decompression: {ext}")
        
    codec = ext_to_codec[ext]
    
    if dst:
        dst_path = pathlib.Path(dst)
    else:
        if codec == "store":
            dst_path = src_path.with_suffix(".restored")
        else:
            dst_path = src_path.with_suffix("")

    # 2. Decompress based on codec type
    if codec == "store":
        with open(src, "rb") as fi, open(dst_path, "wb") as fo:
            for chunk in iter(lambda: fi.read(1024 * 1024), b""):
                fo.write(chunk)

    elif codec == "huffman":
        # Custom Huffman Engine
        comp_data = src_path.read_bytes()
        decompressed_bytes = huffman_decompress(comp_data)
        dst_path.write_bytes(decompressed_bytes)

    elif codec == "zstd":
        if zstd is None:
            raise ImportError("zstandard library is required to decompress .zst files.")
        
        # Load optional dictionary
        if dict_path:
            dict_data = pathlib.Path(dict_path).read_bytes()
            zstd_dict = zstd.ZstdExtractionDict(dict_data)
            dctx = zstd.ZstdDecompressor(dict_data=zstd_dict)
        else:
            dctx = zstd.ZstdDecompressor()

        with open(src, "rb") as fi, open(dst_path, "wb") as fo:
            with dctx.stream_reader(fi) as dr:
                for chunk in iter(lambda: dr.read(1024 * 1024), b""):
                    fo.write(chunk)

    elif codec == "brotli":
        if brotli is None:
            raise ImportError("brotli library is required to decompress .br files.")
        
        compressed_bytes = src_path.read_bytes()
        decompressed_bytes = brotli.decompress(compressed_bytes)
        dst_path.write_bytes(decompressed_bytes)

    elif codec == "gzip":
        with gzip.open(src, "rb") as fi, open(dst_path, "wb") as fo:
            for chunk in iter(lambda: fi.read(1024 * 1024), b""):
                fo.write(chunk)

    elif codec == "bz2":
        with bz2.open(src, "rb") as fi, open(dst_path, "wb") as fo:
            for chunk in iter(lambda: fi.read(1024 * 1024), b""):
                fo.write(chunk)

    elif codec == "lzma":
        with lzma.open(src, "rb") as fi, open(dst_path, "wb") as fo:
            for chunk in iter(lambda: fi.read(1024 * 1024), b""):
                fo.write(chunk)

    return str(dst_path.resolve())

def verify(manifest_path: str, dict_path: Optional[str] = None) -> bool:
    """
    Decompress a file to a temp location and verify its SHA-256 hash matches 
    the original checksum stored in the JSON manifest file.
    """
    m_path = pathlib.Path(manifest_path)
    if not m_path.exists():
        raise FileNotFoundError(f"Manifest file {manifest_path} does not exist.")

    with open(m_path, "r") as f:
        manifest = json.load(f)

    comp_file = manifest["output"]
    original_sha256 = manifest["sha256"]

    # Decompress to temporary file
    temp_verify_file = comp_file + ".verify.tmp"
    
    try:
        decompress(comp_file, temp_verify_file, dict_path=dict_path)
        
        # Calculate checksum of decompressed file
        with open(temp_verify_file, "rb") as f:
            decomp_sha256 = sha256_stream(f)
            
        is_valid = (decomp_sha256 == original_sha256)
    except Exception as e:
        print(f"Error during verification decompression: {e}")
        is_valid = False
    finally:
        # Clean up temp file
        if os.path.exists(temp_verify_file):
            os.remove(temp_verify_file)

    return is_valid
