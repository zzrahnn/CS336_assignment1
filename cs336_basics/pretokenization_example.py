import os
import re
from typing import BinaryIO
from multiprocessing import Pool
from functools import partial
from collections import Counter


def find_chunk_boundaries(
    file: BinaryIO,
    desired_num_chunks: int,
    split_special_token: bytes,
) -> list[int]:
    """
    Chunk the file into parts that can be counted independently.
    May return fewer chunks if the boundaries end up overlapping.
    """
    assert isinstance(split_special_token, bytes), "Must represent special token as a bytestring"

    # Get total file size in bytes
    file.seek(0, os.SEEK_END)
    file_size = file.tell()
    file.seek(0)

    chunk_size = file_size // desired_num_chunks

    # Initial guesses for chunk boundary locations, uniformly spaced
    # Chunks start on previous index, don't include last index
    chunk_boundaries = [i * chunk_size for i in range(desired_num_chunks + 1)]
    chunk_boundaries[-1] = file_size

    mini_chunk_size = 4096  # Read ahead by 4k bytes at a time

    for bi in range(1, len(chunk_boundaries) - 1):
        initial_position = chunk_boundaries[bi]
        file.seek(initial_position)  # Start at boundary guess
        while True:
            mini_chunk = file.read(mini_chunk_size)  # Read a mini chunk

            # If EOF, this boundary should be at the end of the file
            if mini_chunk == b"":
                chunk_boundaries[bi] = file_size
                break

            # Find the special token in the mini chunk
            found_at = mini_chunk.find(split_special_token)
            if found_at != -1:
                chunk_boundaries[bi] = initial_position + found_at
                break
            initial_position += mini_chunk_size

    # Make sure all boundaries are unique, but might be fewer than desired_num_chunks
    return sorted(set(chunk_boundaries))

def pre_tokenization(ind_pair: tuple[int,int], filepath: str) -> Counter:
    """
    Input index pairs of file locations and output list of bytes in UTF-8 for the subest strings.
    """
    PAT = r"""'(?:[sdmt]|ll|ve|re)| ?\p{L}+| ?\p{N}+| ?[^\s\p{L}\p{N}]+|\s+(?!\S)|\s+"""
    start,end = ind_pair
    with open(filepath, "rb") as file:
        file.seek(start)
        chunk = file.read(end-start).decode("utf-8", errors="ignore")
    tokens = re.findall(PAT, chunk) # I don't understand this.
    return Counter(tokens)

## Usage
if __name__ == "__main__":
    filepath = "test.txt"
    num_processes = 4
    with open(filepath, "rb") as f:
        boundaries = find_chunk_boundaries(f, num_processes, b"<|endoftext|>")

        # The following is a serial implementation, but you can parallelize this
        # by sending each start/end pair to a set of processes.
        # boundary pairs i and i+1
    boundary_pairs = [(start, end) for start,end in zip(boundaries[:-1], boundaries[1:])]
    worker_f = partial(pre_tokenization, filepath)
    with Pool(num_processes) as pool:
        char_counts = pool.map(worker_f,boundary_pairs) # how do I merge it back for each results??
        # Run pre-tokenization on your chunk and store the counts for each pre-token
    total_counts = Counter()

    for counter in char_counts:
        total_counts.update(counter)

    print(total_counts.most_common(10))