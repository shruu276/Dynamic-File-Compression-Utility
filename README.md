# Dynamic File Compression Utility 🚀

A high-performance, content-aware lossless compression utility featuring a dual-engine core: an educational **from-scratch Huffman Coding engine** (for Data Structures & Algorithms demonstrations) and an **adaptive modern codec pipeline** (using Zstandard, Brotli, GZIP, BZIP2, and LZMA) that heuristically auto-selects the best codec and settings per file type.

This project is designed as an industry-grade software engineering and computer science portfolio piece, demonstrating tree structures, greedy algorithms, binary streams, and adaptive systems design.

---

## 📸 Project Workflow

```text
Input File ──► Content Detector (Entropy/MIME) ──► Strategy Selector
                                                         │
               ┌─────────────────────────────────────────┴─────────┐
               ▼ (If --mode huffman)                               ▼ (If --mode auto/fast/max)
     ┌──────────────────┐                                ┌───────────────────┐
     │ Huffman Tree     │                                │ Adaptive Codec    │
     │ Custom Min-Heap  │                                │ (Zstd, Brotli,    │
     │ Bit Serialization│                                │ Gzip, Bzip2, XZ)  │
     └─────────┬────────┘                                └─────────┬─────────┘
               │                                                   │
               ▼                                                   ▼
       Compressed file (.huff)                              Compressed file (.zst/.br/etc.)
       + Metadata Manifest (.dfc.json)                      + Metadata Manifest (.dfc.json)
```

---

## ✨ Features

- **Dual-Engine Design**:
  - **Academic DSA Engine**: Fully custom Huffman Coding written from scratch. Includes frequency maps, custom binary tree nodes, priority queue (Min-Heap) tree building, recursive code map builders, and bit-level serialization headers.
  - **Production-Grade Engine**: Dynamic integration of `zstd`, `brotli`, `gzip`, `bz2`, and `lzma`.
- **Heuristic Content Routing**: Automatically samples file segments (first 256KB), calculates **Shannon Entropy**, assesses printable ASCII density (Text Ratio), and parses binary magic headers to select the optimal codec.
- **Data Integrity Manifest**: Creates a sidecar `.dfc.json` metadata manifest containing original checksum (SHA-256), codec settings, ratio, compression duration, and sizes. The verification engine performs roundtrip verification.
- **Comparative Benchmarking Engine**: Built-in CLI benchmarking suite that runs all codecs on any file and prints a formatted Markdown comparison table displaying sizes, ratios, compression/decompression speeds, and validation status.
- **Zstd Dictionary Training**: Trains custom dictionary files (`.dict`) from repetitive text corpora (logs, CSVs, JSON responses) to boost speed and ratios for tiny files.
- **Folder Tar-Streaming**: Compresses whole directories on-the-fly into streaming compressed tar archives, bypassing full-file memory loads.

---

## 🛠️ Data Structures & Algorithms (DSA) Concepts

This project showcases several fundamental computer science concepts:
1. **Min-Heap (Priority Queue)**: Used to retrieve the two lowest frequency nodes in $O(\log K)$ time during Huffman Tree construction.
2. **Binary Tree**: Custom node implementation representing character leaves and internal path weights. Traversing this tree builds unique prefix-free codes.
3. **Hash Maps / Hash Tables**: For $O(N)$ character counting and $O(1)$ code lookups during encoding.
4. **Greedy Paradigm**: Merges the two absolute lowest frequencies locally at each step, yielding a mathematically proven optimal prefix code.
5. **Bit Manipulation**: Direct reading and writing of single-bit structures using custom buffers to write packed byte boundaries.

---

## 📁 Repository Structure

```text
Dynamic-File-Compression-Utility/
│
├── input_files/          # Sample datasets for compression testing
├── compressed_files/     # Output folder for compressed binaries
├── decompressed_files/   # Output folder for recovered data
├── src/                  # Source package
│   ├── detector.py       # Content characteristics analyzer (magic, entropy)
│   ├── strategy.py       # Heuristics picker for optimal plans
│   ├── huffman.py        # From-scratch Huffman Coding DSA implementation
│   ├── compress.py       # Compression interface coordinator
│   ├── verify.py         # Decompression and SHA-256 integrity verifier
│   ├── dict_train.py     # custom Zstd dictionary builder
│   ├── archive.py        # Directory streaming tar compressor
│   └── cli.py            # Command Line Interface subcommands & benchmarks
│
├── outputs/              # Folder to store benchmarking logs/reports
├── docs/                 # Interview preparation and technical writeups
│   └── interview_prep.md # Detailed interview Q&A guide
│
├── README.md             # Project documentation
├── requirements.txt      # Third-party library dependencies
├── .gitignore            # Git exclusion rules
├── main.py               # Root application entry point
└── test_dfc.py           # Pytest unit testing suite
```

---

## 🚀 Installation & Setup

### Prerequisites
- Python 3.10 or higher.

### 1. Clone & Enter Project Directory
```bash
git clone https://github.com/yourusername/Dynamic-File-Compression-Utility.git
cd Dynamic-File-Compression-Utility
```

### 2. Set Up Virtual Environment (Recommended)
**Windows (PowerShell)**:
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```
**Mac / Linux**:
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

---

## 💻 How To Run the Utility

The application is run via `main.py` with standard subcommands.

### 1. Compress a File (Auto Heuristic Mode)
```bash
python main.py compress input_files/sample_text.txt
```
*Auto mode analyzes the file and compresses it. For instance, text files will generate `.zst` or `.br` output.*

### 2. Compress a File (Custom Huffman DSA Mode)
```bash
python main.py compress input_files/sample_text.txt --mode huffman --output compressed_files/sample_text.huff
```

### 3. Decompress a File
```bash
python main.py decompress compressed_files/sample_text.huff --output decompressed_files/recovered.txt
```

### 4. Verify File Integrity
```bash
python main.py verify compressed_files/sample_text.huff.dfc.json
```
*Decompresses the file in a temp directory, compares the SHA-256 checksum, and confirms integrity.*

### 5. Train a Custom Dictionary (Zstd)
```bash
python main.py train-dict --glob "input_files/*.log" --size 114688
```

### 6. Archive a Directory
```bash
python main.py archive input_files/ --output compressed_files/input_archive.tar.zst
```

### 7. Run Comparative Benchmarks
Compare all codecs side-by-side:
```bash
python main.py benchmark input_files/sample_text.txt
```

---

## 📊 Sample Benchmark Output

```text
==================================================
 BENCHMARKING CODECS FOR: sample_text.txt (500000 bytes)
==================================================
Running benchmark for codec: huffman...
Running benchmark for codec: gzip...
Running benchmark for codec: bz2...
Running benchmark for codec: lzma...
Running benchmark for codec: zstd...
Running benchmark for codec: brotli...
Running benchmark for codec: store...

Benchmark Results:
| Codec | Compressed Size (bytes) | Ratio (Comp/Orig) | Compression Time | Decompression Time | Integrity Check |
| :--- | :--- | :--- | :--- | :--- | :--- |
| HUFFMAN  | 274351 | 0.549x | 0.0812s | 0.0910s | PASSED |
| GZIP     | 213512 | 0.427x | 0.0241s | 0.0053s | PASSED |
| BZ2      | 185121 | 0.370x | 0.0381s | 0.0120s | PASSED |
| LZMA     | 165140 | 0.330x | 0.2110s | 0.0192s | PASSED |
| ZSTD     | 171241 | 0.342x | 0.0090s | 0.0031s | PASSED |
| BROTLI   | 169010 | 0.338x | 0.0652s | 0.0062s | PASSED |
| STORE    | 500000 | 1.000x | 0.0011s | 0.0009s | PASSED |

Benchmark completed.
```

---

## 🧪 Running Automated Tests

Run the test suite using pytest to confirm all components are functioning correctly:
```bash
pytest test_dfc.py -v
```

---

## 🎓 Learning Outcomes

By building and studying this project, you will learn:
- How to apply priority queues (min-heaps) to build optimal prefix-free codes.
- How memory-safe chunked file streaming protects production applications from Out-Of-Memory (OOM) crashes.
- How to serialize custom binary formats with precise headers and bit-packing operations.
- How to evaluate file heuristics using Shannon Entropy and text ratio metrics.
- The fundamental speed vs. ratio trade-offs between Huffman, LZ77, Burrows-Wheeler, and modern dictionary-trained compressors.
- Writing production-quality unit testing and verification suites for data-critical pipelines.
