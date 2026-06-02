import argparse
import sys
import time
import pathlib
import json
from src.compress import compress_file
from src.verify import verify, decompress
from src.dict_train import train_dict
from src.archive import compress_folder

def benchmark_all_codecs(file_path: str):
    """
    Run compression and decompression benchmarks for all supported codecs on a file.
    Outputs a clean, comparative Markdown table of the results.
    """
    path = pathlib.Path(file_path)
    if not path.exists() or not path.is_file():
        print(f"Error: {file_path} is not a valid file for benchmarking.")
        return

    orig_size = path.stat().st_size
    print(f"\n==================================================")
    print(f" BENCHMARKING CODECS FOR: {path.name} ({orig_size} bytes)")
    print(f"==================================================")

    # We list standard and third party codecs
    codecs_to_test = ["huffman", "gzip", "bz2", "lzma"]
    
    # Try importing zstd and brotli to check if available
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

    codecs_to_test.append("store")

    results = []

    for codec in codecs_to_test:
        print(f"Running benchmark for codec: {codec}...")
        
        # Define temporary destination
        suffix = f".bench.{codec}"
        dst_file = str(path) + suffix
        dst_path = pathlib.Path(dst_file)
        
        # 1. Compress
        t0 = time.time()
        try:
            # We enforce the codec by setting the mode to the codec name if it is custom/store/etc
            # For standard ones, we simulate the strategy plan directly inside compress_file
            # To force a codec, we can mock choose_strategy inside compress or we can temporarily override it
            # We can use our compress_file by modifying mode or passing it. Let's make sure it handles codec names as mode overrides.
            manifest = compress_file(file_path, dst=dst_file, mode=codec)
            comp_time = time.time() - t0
            comp_size = dst_path.stat().st_size
            
            # 2. Decompress
            t0 = time.time()
            decomp_file = dst_file + ".restored"
            decompress(dst_file, dst=decomp_file)
            decomp_time = time.time() - t0
            
            # Check integrity
            orig_bytes = path.read_bytes()
            restored_bytes = pathlib.Path(decomp_file).read_bytes()
            integrity = "PASSED" if orig_bytes == restored_bytes else "FAILED"
            
            ratio = comp_size / orig_size if orig_size > 0 else 1.0
            
            results.append({
                "codec": codec,
                "comp_size": comp_size,
                "ratio": f"{ratio:.3f}x",
                "comp_time": f"{comp_time:.4f}s",
                "decomp_time": f"{decomp_time:.4f}s",
                "integrity": integrity
            })
            
            # Cleanup files
            dst_path.unlink(missing_ok=True)
            pathlib.Path(dst_file + ".dfc.json").unlink(missing_ok=True)
            pathlib.Path(decomp_file).unlink(missing_ok=True)
            
        except Exception as e:
            print(f"Codec {codec} benchmark failed: {e}")
            results.append({
                "codec": codec,
                "comp_size": "N/A",
                "ratio": "N/A",
                "comp_time": "N/A",
                "decomp_time": "N/A",
                "integrity": f"FAILED ({type(e).__name__})"
            })
            # Cleanup any residue
            dst_path.unlink(missing_ok=True)
            pathlib.Path(dst_file + ".dfc.json").unlink(missing_ok=True)
            if 'decomp_file' in locals():
                pathlib.Path(decomp_file).unlink(missing_ok=True)

    # Output Markdown Table
    print("\nBenchmark Results:")
    print("| Codec | Compressed Size (bytes) | Ratio (Comp/Orig) | Compression Time | Decompression Time | Integrity Check |")
    print("| :--- | :--- | :--- | :--- | :--- | :--- |")
    for r in results:
        print(f"| {r['codec'].upper()} | {r['comp_size']} | {r['ratio']} | {r['comp_time']} | {r['decomp_time']} | {r['integrity']} |")
    print("\nBenchmark completed.\n")

def main():
    parser = argparse.ArgumentParser(
        prog="dfc",
        description="Dynamic File Compression Utility (Dual DSA Huffman + Adaptive Codec Pipeline)"
    )
    
    subparsers = parser.add_subparsers(dest="cmd", help="Subcommand to execute")

    # Subcommand: compress
    compress_parser = subparsers.add_parser("compress", help="Compress a file")
    compress_parser.add_argument("path", help="Path to the file to compress")
    compress_parser.add_argument(
        "--mode", 
        choices=["auto", "fast", "balanced", "max", "huffman"], 
        default="auto", 
        help="Compression mode (auto chooses optimal codec, huffman runs custom DSA)"
    )
    compress_parser.add_argument("--output", help="Optional output path")
    compress_parser.add_argument("--dict", help="Optional path to trained zstd dictionary file")

    # Subcommand: decompress
    decompress_parser = subparsers.add_parser("decompress", help="Decompress a compressed file (.huff, .zst, .br, .gz, .bz2, .xz)")
    decompress_parser.add_argument("path", help="Path to the compressed file")
    decompress_parser.add_argument("--output", help="Optional output path")
    decompress_parser.add_argument("--dict", help="Optional path to trained zstd dictionary file")

    # Subcommand: verify
    verify_parser = subparsers.add_parser("verify", help="Verify integrity of compressed file using its manifest JSON")
    verify_parser.add_argument("manifest", help="Path to the .dfc.json manifest file")
    verify_parser.add_argument("--dict", help="Optional path to dictionary file if compressed with a dictionary")

    # Subcommand: train-dict
    train_parser = subparsers.add_parser("train-dict", help="Train a zstd dictionary from sample files")
    train_parser.add_argument("--glob", default="samples/*.log", help="File pattern matching sample files (e.g. 'input_files/*.txt')")
    train_parser.add_argument("--size", type=int, default=112 * 1024, help="Size of dictionary in bytes (default 112KB)")

    # Subcommand: archive
    archive_parser = subparsers.add_parser("archive", help="Compress a whole folder/directory into an archive")
    archive_parser.add_argument("folder", help="Path to the folder to archive")
    archive_parser.add_argument("--output", help="Optional output path (defaults to folder_name.tar.zst)")
    archive_parser.add_argument("--level", type=int, default=8, help="Compression level (1-19, default 8)")

    # Subcommand: benchmark
    benchmark_parser = subparsers.add_parser("benchmark", help="Compare speed and ratios of all codecs on a single file")
    benchmark_parser.add_argument("path", help="Path to the file to benchmark")

    args = parser.parse_args()

    if args.cmd == "compress":
        try:
            t0 = time.time()
            man = compress_file(args.path, dst=args.output, mode=args.mode, dict_path=args.dict)
            elapsed = time.time() - t0
            print(f"SUCCESS: Compressed file saved to {man['output']}")
            print(f"Manifest saved to {man['output']}.dfc.json")
            print(f"Codec: {man['codec'].upper()} (Level {man['level']})")
            print(f"Original Size: {man['orig_bytes']} bytes")
            print(f"Compressed Size: {man['out_bytes']} bytes")
            print(f"Compression Ratio: {man['compression_ratio']:.3f}x (lower is better)")
            print(f"Time Taken: {elapsed:.2f}s")
        except Exception as e:
            print(f"Error compressing file: {e}", file=sys.stderr)
            sys.exit(1)

    elif args.cmd == "decompress":
        try:
            t0 = time.time()
            out_file = decompress(args.path, dst=args.output, dict_path=args.dict)
            elapsed = time.time() - t0
            print(f"SUCCESS: Decompressed file saved to {out_file}")
            print(f"Time Taken: {elapsed:.2f}s")
        except Exception as e:
            print(f"Error decompressing file: {e}", file=sys.stderr)
            sys.exit(1)

    elif args.cmd == "verify":
        try:
            is_ok = verify(args.manifest, dict_path=args.dict)
            if is_ok:
                print("VERIFICATION OK: Decompressed file content matches original SHA-256 checksum!")
            else:
                print("VERIFICATION FAIL: Decompressed file does NOT match original SHA-256 hash or file has been tampered with!")
                sys.exit(1)
        except Exception as e:
            print(f"Error verifying file: {e}", file=sys.stderr)
            sys.exit(1)

    elif args.cmd == "train-dict":
        try:
            print(f"Starting dictionary training using glob pattern: '{args.glob}'")
            dict_id = train_dict(args.glob, args.size)
            print(f"SUCCESS: Dictionary trained and saved to file: {dict_id}.dict")
        except Exception as e:
            print(f"Error training dictionary: {e}", file=sys.stderr)
            sys.exit(1)

    elif args.cmd == "archive":
        try:
            t0 = time.time()
            archive_file = compress_folder(args.folder, dst=args.output, level=args.level)
            elapsed = time.time() - t0
            print(f"SUCCESS: Folder archived to {archive_file}")
            print(f"Time Taken: {elapsed:.2f}s")
        except Exception as e:
            print(f"Error archiving folder: {e}", file=sys.stderr)
            sys.exit(1)

    elif args.cmd == "benchmark":
        benchmark_all_codecs(args.path)

    else:
        parser.print_help()

if __name__ == "__main__":
    main()
