import heapq
import io
from typing import Dict, Tuple, Optional

class HuffmanNode:
    """
    Represent a node in the Huffman Tree.
    Supports comparison based on frequency for priority queue operations.
    """
    def __init__(self, char: Optional[int], freq: int, 
                 left: Optional['HuffmanNode'] = None, 
                 right: Optional['HuffmanNode'] = None):
        self.char = char  # Store character as integer byte (0-255) or None
        self.freq = freq
        self.left = left
        self.right = right

    def is_leaf(self) -> bool:
        return self.left is None and self.right is None

    def __lt__(self, other: 'HuffmanNode') -> bool:
        # Primary sort key is frequency
        if self.freq != other.freq:
            return self.freq < other.freq
        # Secondary sort key (tie-breaker): leaf node characters
        # Treat None (internal node) as 0 or 256 for consistent tie-breaking
        self_char = self.char if self.char is not None else -1
        other_char = other.char if other.char is not None else -1
        return self_char < other_char


class BitWriter:
    """
    Helper class to write raw bits into a binary stream.
    Pads the final byte with zeros on flush.
    """
    def __init__(self, stream):
        self.stream = stream
        self.current_byte = 0
        self.bit_count = 0

    def write_bit(self, bit: int):
        # bit should be 0 or 1
        self.current_byte = (self.current_byte << 1) | (bit & 1)
        self.bit_count += 1
        if self.bit_count == 8:
            self.stream.write(bytes([self.current_byte]))
            self.current_byte = 0
            self.bit_count = 0

    def write_bits(self, bit_string: str):
        for char in bit_string:
            self.write_bit(1 if char == '1' else 0)

    def flush(self):
        if self.bit_count > 0:
            # Shift remaining bits to the left to align with byte boundary
            self.current_byte <<= (8 - self.bit_count)
            self.stream.write(bytes([self.current_byte]))
            self.current_byte = 0
            self.bit_count = 0


class BitReader:
    """
    Helper class to read raw bits from a binary stream.
    """
    def __init__(self, stream):
        self.stream = stream
        self.current_byte = 0
        self.bit_count = 0

    def read_bit(self) -> Optional[int]:
        if self.bit_count == 0:
            byte_data = self.stream.read(1)
            if not byte_data:
                return None  # End of stream
            self.current_byte = byte_data[0]
            self.bit_count = 8
        
        # Extract the MSB
        bit = (self.current_byte >> (self.bit_count - 1)) & 1
        self.bit_count -= 1
        return bit


def build_frequency_table(data: bytes) -> Dict[int, int]:
    """
    Calculate character/byte frequencies from input data.
    """
    freq_map = {}
    for byte in data:
        freq_map[byte] = freq_map.get(byte, 0) + 1
    return freq_map


def build_huffman_tree(freq_table: Dict[int, int]) -> Optional[HuffmanNode]:
    """
    Build Huffman Tree using a priority queue (min-heap).
    """
    if not freq_table:
        return None

    # Populate leaf nodes in min-heap
    heap = [HuffmanNode(char, freq) for char, freq in freq_table.items()]
    heapq.heapify(heap)

    # Special case: only 1 unique character in file
    if len(heap) == 1:
        node = heapq.heappop(heap)
        parent = HuffmanNode(None, node.freq, left=node)
        return parent

    # Loop until tree is fully formed (only 1 node left in heap)
    while len(heap) > 1:
        left_node = heapq.heappop(heap)
        right_node = heapq.heappop(heap)
        
        # Merge nodes
        parent = HuffmanNode(None, left_node.freq + right_node.freq, left=left_node, right=right_node)
        heapq.heappush(heap, parent)

    return heap[0]


def generate_huffman_codes(root: Optional[HuffmanNode]) -> Dict[int, str]:
    """
    Traverse tree and generate prefix codes for each character.
    """
    codes = {}
    if not root:
        return codes

    def traverse(node: HuffmanNode, current_code: str):
        if node.is_leaf():
            # If the tree has only 1 leaf, path is "0"
            codes[node.char] = current_code if current_code else "0"
            return
        if node.left:
            traverse(node.left, current_code + "0")
        if node.right:
            traverse(node.right, current_code + "1")

    traverse(root, "")
    return codes


def huffman_compress(data: bytes) -> bytes:
    """
    Compress byte array using Huffman coding.
    Returns serialized binary payload with headers and packed bitstream.
    """
    if not data:
        # Return empty byte stream with HUFF magic header and 0 size
        return b"HUFF" + (0).to_bytes(4, 'big') + (0).to_bytes(2, 'big')

    # 1. Frequency mapping
    freq_table = build_frequency_table(data)
    
    # 2. Build Huffman tree
    root = build_huffman_tree(freq_table)
    
    # 3. Generate codes
    codes = generate_huffman_codes(root)
    
    # 4. Write binary structure into bytes buffer
    out_buf = io.BytesIO()
    
    # Header: Magic bytes (4 bytes)
    out_buf.write(b"HUFF")
    
    # Header: Decompressed size (4 bytes)
    out_buf.write(len(data).to_bytes(4, 'big'))
    
    # Header: Frequency table size (2 bytes)
    out_buf.write(len(freq_table).to_bytes(2, 'big'))
    
    # Header: Frequency entries (each is 1 byte character + 4 bytes frequency)
    for char, freq in freq_table.items():
        out_buf.write(bytes([char]))
        out_buf.write(freq.to_bytes(4, 'big'))
        
    # Write encoded payload
    writer = BitWriter(out_buf)
    for byte in data:
        writer.write_bits(codes[byte])
    writer.flush()
    
    return out_buf.getvalue()


def huffman_decompress(comp_data: bytes) -> bytes:
    """
    Decompress byte array that was compressed with huffman_compress.
    Rebuilds tree from serialized frequency table and decodes bitstream.
    """
    if len(comp_data) < 10:
        raise ValueError("Invalid Huffman file: File is too small.")
        
    in_buf = io.BytesIO(comp_data)
    
    # Check Magic Number
    magic = in_buf.read(4)
    if magic != b"HUFF":
        raise ValueError(f"Invalid header magic: {magic}")
        
    # Read decompressed size and table size
    orig_size = int.from_bytes(in_buf.read(4), 'big')
    table_size = int.from_bytes(in_buf.read(2), 'big')
    
    if orig_size == 0:
        return b""
        
    # Rebuild frequency table
    freq_table = {}
    for _ in range(table_size):
        char_data = in_buf.read(1)
        if not char_data:
            raise ValueError("Corrupted frequency table in header.")
        char = char_data[0]
        freq = int.from_bytes(in_buf.read(4), 'big')
        freq_table[char] = freq
        
    # Rebuild tree
    root = build_huffman_tree(freq_table)
    if not root:
        raise ValueError("Failed to reconstruct Huffman Tree.")
        
    # Decode bitstream
    reader = BitReader(in_buf)
    decomp_data = bytearray()
    
    current_node = root
    bytes_decoded = 0
    
    while bytes_decoded < orig_size:
        bit = reader.read_bit()
        if bit is None:
            # Reached end of stream before reading all expected bytes
            break
            
        if bit == 0:
            current_node = current_node.left
        else:
            current_node = current_node.right
            
        if current_node is None:
            raise ValueError("Invalid bitstream: Reached null branch during decoding.")
            
        if current_node.is_leaf():
            decomp_data.append(current_node.char)
            bytes_decoded += 1
            current_node = root  # Reset to root for next character
            
    return bytes(decomp_data)
