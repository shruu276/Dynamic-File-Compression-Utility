# Interview Preparation Guide: Dynamic File Compression Utility

This guide contains key questions, answers, and strategies to help you explain this project in technical interviews for Software Engineer, DSA, Backend, and System Programming roles.

---

## 1. Explain your project.

### HR / Behavioral Answer
> "For my course project, I built a **Dynamic File Compression Utility**. It is a smart, command-line tool designed to solve a real-world problem: how to compress files efficiently without manual tuning. 
>
> In production environments, files are highly diverse. Text logs, binary executables, and media files all have different characteristics, and applying the wrong compression algorithm waste CPU or storage. My utility automatically analyzes the content of any file—by reading its magic bytes and calculating its Shannon entropy—and routes it to the optimal compression engine (like Gzip, Zstd, Brotli, or Lzma).
>
> Additionally, to demonstrate my core understanding of data structures and algorithms, I implemented a custom **Huffman Coding Engine** from scratch, which handles binary tree construction, min-heap priority queues, and bitwise serialization/deserialization. The project includes full unit test coverage and comparative benchmarking features, making it a production-ready demonstration of software engineering principles."

### Deep Technical Answer
> "The project is structured as a modular compression pipeline in Python consisting of five key stages: **Detector**, **Strategy Selector**, **Huffman DSA Engine**, **Streaming Codecs**, and **Verifier**.
>
> 1. **Detector**: Samples the first 256KB of a file, using binary magic headers for quick matching and calculates the **Shannon Entropy** ($H = -\sum P_i \log_2 P_i$) of the byte frequencies to measure compressibility. It also computes a **Text Ratio** (printable ASCII concentration) to identify text vs. binary payloads.
> 2. **Strategy Selector**: Maps the detector's telemetry to a compression plan. If a file is already compressed (e.g. JPEG, PNG, ZIP), it applies a 'store' strategy to prevent CPU waste. If it is high-entropy text (like logs or JSON), it uses Zstd or Brotli. For low-entropy structured binaries, it uses LZMA.
> 3. **Huffman DSA Engine**: A from-scratch Huffman implementation. It builds a frequency table, uses Python's `heapq` as a Min-Heap (priority queue) to construct a Huffman Binary Tree, generates prefix-free binary codes, and uses custom `BitWriter` / `BitReader` classes to serialize the tree header and pack bits into raw binary files.
> 4. **Streaming Codecs**: Leverages streaming wrappers for `gzip`, `bz2`, `lzma`, `brotli`, and `zstandard` to process files in memory-safe chunks (e.g. 1MB-4MB), ensuring the tool can compress multi-gigabyte files without crashing.
> 5. **Verifier**: A sidecar JSON manifest is generated during compression containing sizes, codec settings, and a SHA-256 hash. The `verify` command decompresses the output, calculates its SHA-256 checksum, and compares it with the manifest to ensure 100% lossless data integrity."

---

## 2. What is the time and space complexity of Huffman Coding?

### Answer:
*   **Time Complexity**: 
    *   **Frequency Map Creation**: $O(N)$ where $N$ is the number of bytes in the file. We loop through the file once.
    *   **Building the Tree**: $O(K \log K)$ where $K$ is the number of unique bytes (at most 256 for a byte stream). We perform $K$ insertions and pops on a Min-Heap of size $K$. Since $K \le 256$, this is effectively $O(1)$ constant time in practice, but theoretically $O(K \log K)$ relative to vocabulary size.
    *   **Code Generation**: $O(K)$ to traverse the tree and assign codes.
    *   **Compression (Writing bits)**: $O(N)$ to map each byte to its Huffman code and write it.
    *   **Overall Time Complexity**: $O(N)$ dominated by file reading/writing.
*   **Space Complexity**: 
    *   **Memory**: $O(K)$ space to store the frequency map, the Huffman tree, and the code lookup table. Since $K \le 256$, the memory footprint is negligible ($<1$ MB), making it highly space-efficient.

---

## 3. Why is Huffman Coding called a "Greedy Algorithm"?

### Answer:
Huffman Coding is greedy because it makes the locally optimal choice at each step with the hope of finding the global optimum. Specifically, during tree construction:
1. It pops the **two nodes with the smallest frequencies** from the heap.
2. It merges them into a single parent node.
3. This local selection (combining the absolute smallest remaining weights) guaranteed to produce an optimal prefix-free code structure globally (minimum weighted path length of the binary tree).

---

## 4. What is a prefix-free code, and why is it important in compression?

### Answer:
A **prefix-free code** (or prefix code) is a code system where no valid code is a prefix of any other code. For example, if 'A' is encoded as `01`, no other character can have a code starting with `01` (like `011` or `010`).
*   **Importance**: It allows the decompressor to decode the bitstream on-the-fly in a single pass without ambiguity. When reading bits one by one (e.g. `0`, `1`, `0`, ...), the moment the bit sequence matches a leaf node character in the Huffman tree, we can output that character immediately without needing a separator character or looking ahead.

---

## 5. How did you handle file serialization in the Huffman Engine?

### Answer:
To make the compressed file decodable, we must save the Huffman Tree structure (or the frequency table) inside the compressed file header.
*   **Header Format**: I designed a custom binary header layout:
    1.  **Magic Number (4 bytes)**: `b"HUFF"` to identify the file format.
    2.  **Original Size (4 bytes)**: Unsigned 32-bit integer indicating total decompressed bytes. This tells the decoder exactly when to stop, ignoring any padding bits in the final byte.
    3.  **Table Size (2 bytes)**: Unsigned 16-bit integer representing the number of entries in the frequency table.
    4.  **Entries**: For each entry, we write 1 byte (the character value) and 4 bytes (its frequency as a 32-bit integer).
*   **Payload**: The bit-packed stream follows the header. We buffer bits and write them to disk as full bytes using our custom `BitWriter`.

---

## 6. How does your utility choose the best codec in "auto" mode?

### Answer:
The **Strategy Chooser** uses heuristic rules based on content metrics:
1.  **Already Compressed Files**: If the file extension or magic bytes match known formats (`zip`, `pdf`, `png`, `jpeg`, etc.), the strategy is set to `store` (0% compression, 100% bypass). Compressing them again would waste CPU and potentially increase file size.
2.  **Repetitive Text/Logs**: If the MIME type is text-based or the printable text ratio is $>70\%$ and entropy is low ($<7.7$), Zstd or Brotli is selected. Zstd level 8 is used for logs and general text, while Brotli is selected for web text assets (JS, HTML, CSS) where it excels.
3.  **Highly Structured Binary**: If the file has very low entropy ($<3.0$), it indicates highly redundant binary patterns. LZMA is selected because its large dictionary size yields the highest compression ratios for structured binaries.
4.  **Fallback**: Defaults to Zstandard level 6, providing an optimal balance between speed and compression ratio.

---

## 7. What is the difference between lossless and lossy compression?

### Answer:
*   **Lossless Compression** (used in this project): Reconstructs the original data exactly, bit-for-bit, during decompression. Algorithms like Huffman, LZ77, Zstd, and Brotli are lossless. It is mandatory for text, code, executables, databases, and logs where a single flipped bit can corrupt the entire file.
*   **Lossy Compression**: Discards "unimportant" details that human senses are unlikely to notice (e.g. high-frequency colors in JPEGs or inaudible sounds in MP3s). It achieves much higher compression ratios but does not allow exact reconstruction of the original file.

---

## 8. What is "Dictionary Training" in compression, and when is it useful?

### Answer:
*   **Definition**: Standard compression algorithms build a dictionary of repeated strings on-the-fly as they scan a single file. For small files (e.g. 1KB logs or JSON API responses), the file ends before a useful dictionary can be built. Dictionary training involves feeding a representative sample set of small files into a training algorithm (like `zstd.train_dictionary`) to pre-generate a static dictionary of common patterns.
*   **Usefulness**: When compressing thousands of small, similar files (e.g. database rows, network packets, microservice logs), using a pre-trained dictionary improves both the compression ratio and speed dramatically (sometimes by $2\times$ to $5\times$) because the compressor doesn't have to rebuild the dictionary from scratch for each file.

---

## 9. How does your project prevent memory exhaustion on large files?

### Answer:
Memory exhaustion is prevented through **Streaming IO**:
*   Instead of loading the entire file into RAM (e.g. `file.read()`), the core compression and decompression pipelines process the data in **chunks** (typically 1MB to 4MB).
*   For example, when using Zstandard, we wrap the output file in a `cctx.stream_writer(fo)` and feed it chunk-by-chunk using `iter(lambda: fi.read(chunk_size), b'')`. 
*   This bounds the memory usage to the size of a few buffers (a few megabytes), allowing the utility to compress files that are much larger than the available physical RAM.

---

## 10. If you had to scale this utility to compress files concurrently, how would you do it?

### Answer:
To leverage multi-core CPUs for parallel compression:
1.  **Block Splitting**: Slice the input file into independent blocks (e.g., 8MB chunks).
2.  **Worker Pool**: Spawn a pool of threads or processes (using Python's `ThreadPoolExecutor` or `ProcessPoolExecutor`). Each worker compresses its assigned block independently using the selected codec.
3.  **Frame Header / Indexing**: Write a main coordinator that attaches an index header at the beginning of the compressed output. The index stores the offset and size of each compressed block so that the decompressor knows how to seek and decompress blocks in parallel.
4.  **Zstd Skippable Frames**: Alternatively, write blocks as Zstd "skippable frames" which can be concatenated directly and parsed during decompression.
