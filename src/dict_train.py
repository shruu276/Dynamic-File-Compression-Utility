import random
import pathlib
from typing import List

try:
    import zstandard as zstd
except ImportError:
    zstd = None

def train_dict(glob_pattern: str = "samples/*.log", dict_size: int = 112 * 1024) -> str:
    """
    Train a zstd dictionary from a set of sample files matching a glob pattern.
    Useful for compressing many small files with high similarity (e.g. log streams, JSON payloads).
    """
    if zstd is None:
        raise ImportError("zstandard library is required for dictionary training.")

    # Find matching files
    # Allow absolute patterns or relative search in current directory
    path_parts = glob_pattern.split('/', 1)
    if len(path_parts) > 1 and path_parts[0] == "":
        # Absolute path glob
        search_dir = pathlib.Path("/")
        pattern = glob_pattern
    else:
        search_dir = pathlib.Path(".")
        pattern = glob_pattern

    paths = list(search_dir.glob(pattern))
    if not paths:
        # Check if the glob is absolute, like C:/...
        # Let's support simpler search by parsing the directory from the glob
        glob_path = pathlib.Path(glob_pattern)
        parent_dir = glob_path.parent
        file_pattern = glob_path.name
        if parent_dir.exists():
            paths = list(parent_dir.glob(file_pattern))
            
    if not paths:
        raise FileNotFoundError(f"No sample files found matching pattern: {glob_pattern}")

    samples: List[bytes] = []
    
    for path in paths:
        if not path.is_file():
            continue
        try:
            data = path.read_bytes()
            if not data:
                continue
            
            # Divide file into 4KB chunks and sample them randomly
            chunk_size = 4096
            max_samples_per_file = min(50, len(data) // chunk_size)
            
            if len(data) <= chunk_size:
                samples.append(data)
            else:
                # Add sample slices
                indices = random.sample(range(0, len(data) - chunk_size, chunk_size), max_samples_per_file) if max_samples_per_file > 0 else [0]
                for idx in indices:
                    samples.append(data[idx:idx + chunk_size])
        except Exception as e:
            print(f"Skipping {path.name} during dictionary sampling: {e}")

    if not samples:
        raise ValueError("Could not extract any valid sample bytes from matching files.")

    # Train zstd dictionary
    dictionary = zstd.train_dictionary(dict_size, samples)
    
    dict_id = f"zstd_{dict_size}_{len(paths)}"
    dict_file_name = f"{dict_id}.dict"
    
    # Save dictionary bytes
    pathlib.Path(dict_file_name).write_bytes(dictionary.as_bytes())
    
    return dict_id
