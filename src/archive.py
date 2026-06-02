import tarfile
import pathlib
from typing import Optional

try:
    import zstandard as zstd
except ImportError:
    zstd = None

def compress_folder(folder: str, dst: Optional[str] = None, level: int = 8) -> str:
    """
    Archive and compress an entire folder into a single file (.tar.zst or .tar.gz).
    Uses a streaming writer to compress the tar stream on-the-fly, reducing memory overhead.
    """
    folder_path = pathlib.Path(folder)
    if not folder_path.exists() or not folder_path.is_dir():
        raise FileNotFoundError(f"Folder {folder} does not exist or is not a directory.")

    # 1. Fall back to standard gzip if zstd is not available
    if zstd is None:
        dst_file = dst or str(folder_path.with_name(folder_path.name + ".tar.gz"))
        # Use standard python gzip mode in tarfile
        with tarfile.open(dst_file, "w:gz") as tar:
            tar.add(str(folder_path), arcname=folder_path.name)
        return dst_file
    
    # 2. Use modern zstandard streaming writer
    dst_file = dst or str(folder_path.with_name(folder_path.name + ".tar.zst"))
    cctx = zstd.ZstdCompressor(level=level)
    
    with open(dst_file, 'wb') as fo:
        with cctx.stream_writer(fo) as zw:
            # Open tarfile in stream-writing mode using the zstd stream writer
            with tarfile.open(mode="w|", fileobj=zw) as tar:
                tar.add(str(folder_path), arcname=folder_path.name)
                
    return dst_file
