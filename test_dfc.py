import os
import pathlib
import pytest
import shutil
import tempfile
from src.huffman import (
    build_frequency_table,
    build_huffman_tree,
    generate_huffman_codes,
    huffman_compress,
    huffman_decompress
)
from src.detector import magic_type, sample_stats, guess_mime
from src.strategy import choose_strategy
from src.compress import compress_file
from src.verify import decompress, verify
from src.dict_train import train_dict
from src.archive import compress_folder

# Helper: Create a temporary file with content
@pytest.fixture
def temp_workspace():
    # Setup temporary directory for test files
    temp_dir = tempfile.mkdtemp()
    yield pathlib.Path(temp_dir)
    # Cleanup after tests
    shutil.rmtree(temp_dir)

def test_huffman_frequency_table():
    data = b"hello world"
    freq = build_frequency_table(data)
    assert freq[ord('h')] == 1
    assert freq[ord('l')] == 3
    assert freq[ord('o')] == 2

def test_huffman_roundtrip_simple():
    data = b"hello huffman coding project test!"
    compressed = huffman_compress(data)
    decompressed = huffman_decompress(compressed)
    assert data == decompressed

def test_huffman_roundtrip_empty():
    data = b""
    compressed = huffman_compress(data)
    decompressed = huffman_decompress(compressed)
    assert data == decompressed

def test_huffman_single_char():
    data = b"aaaaa"
    compressed = huffman_compress(data)
    decompressed = huffman_decompress(compressed)
    assert data == decompressed

def test_detector_magic_and_stats(temp_workspace):
    # 1. Test Magic bytes detection
    zst_file = temp_workspace / "test.zst"
    # Write zstd magic bytes header: \x28\xB5\x2F\xFD
    zst_file.write_bytes(b"\x28\xB5\x2F\xFDsomecompresseddata")
    assert magic_type(str(zst_file)) == "zstd"

    # 2. Test Entropy stats
    text_file = temp_workspace / "text.txt"
    text_content = "logline number 1\nlogline number 2\nlogline number 3\n"
    text_file.write_text(text_content)
    
    stats = sample_stats(str(text_file))
    assert stats["entropy"] > 0
    assert stats["text_ratio"] == 1.0  # All characters are printable ASCII/newlines
    assert stats["nl"] == 3

def test_strategy_selection(temp_workspace):
    # Create simple text file
    txt_file = temp_workspace / "doc.txt"
    txt_file.write_text("Hello world! This is a simple document that has many text characters. " * 50)
    
    plan = choose_strategy(str(txt_file), mode="auto")
    # For a simple text file, auto should route to either zstd or brotli (since they are text-optimized)
    assert plan.codec in {"zstd", "brotli", "gzip"}

    # Test already compressed file
    gz_file = temp_workspace / "archive.gz"
    gz_file.write_bytes(b"\x1F\x8Bcompressedcontent")
    plan_compressed = choose_strategy(str(gz_file), mode="auto")
    assert plan_compressed.codec == "store"
    assert plan_compressed.store is True

def test_codecs_roundtrip(temp_workspace):
    src = temp_workspace / "input.txt"
    src.write_text("Log payload entry: user logged in. " * 100)

    # Test each codec roundtrip
    codecs_to_test = ["gzip", "bz2", "lzma", "huffman", "store"]
    
    try:
        import zstandard
        codecs_to_test.append("zstd")
    except ImportError:
        pass

    try:
        import brotli
        codecs_to_test.append("brotli")
    except ImportError:
        pass

    for codec in codecs_to_test:
        dst = temp_workspace / f"output.{codec}"
        manifest = compress_file(str(src), dst=str(dst), mode=codec)
        
        # Verify decompression
        decomp = temp_workspace / f"decomp.{codec}"
        decompress(str(dst), dst=str(decomp))
        
        assert src.read_bytes() == decomp.read_bytes()
        assert verify(str(dst) + ".dfc.json")

def test_manifest_verification_tampered(temp_workspace):
    src = temp_workspace / "input.txt"
    src.write_text("Data integrity is very important.")

    dst = temp_workspace / "compressed.gz"
    manifest = compress_file(str(src), dst=str(dst), mode="gzip")
    manifest_file = str(dst) + ".dfc.json"

    # Verification should pass initially
    assert verify(manifest_file)

    # Tamper with compressed file by appending garbage bytes
    with open(dst, "ab") as f:
        f.write(b"corruptedbytes")

    # Verification should fail now
    assert not verify(manifest_file)

def test_folder_archive(temp_workspace):
    # Create folder with files
    folder = temp_workspace / "my_folder"
    folder.mkdir()
    (folder / "file1.txt").write_text("content 1")
    (folder / "file2.txt").write_text("content 2")

    archive_out = temp_workspace / "archive.tar.compressed"
    compress_folder(str(folder), dst=str(archive_out))
    
    assert archive_out.exists()
