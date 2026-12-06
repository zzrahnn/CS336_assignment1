import os
import regex
from typing import BinaryIO
from multiprocessing import Pool
from functools import partial
from collections import Counter,defaultdict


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

def merge():
    pass

def bpe_tokenizer_trainer(pre_tokenized_counter: Counter, vocab_size: int, special_tokens: list[str]):
    # Implement naive steps of BPE training.
    # What is BPE training doing?
    # Start with after pre_tokenization so that BPE won't train across two pieces of text. Also we don't need to train
    # on repetitive text as well.
    # [(' newest', 5), (' low', 4), (' widest', 3), ('\n', 2), ('low', 1), ('lower', 1), (' lower', 1), ('newest', 1)]
    # Train a tokenizer that would represent characters or group of characters with numeric representations.

    # Create an initial tokenizer with int -> byte
    vocab = {integer:bytes([integer]) for integer in range(256)}

    # Iterate the keys in the counter and apply counts to calculate weights
    # Output: adjacent byte pair : counts, ties rank lexigraphically (bytes IDs are natually way to do that).
    adj_pairs_total = Counter()
    for text, count in pre_tokenized_counter.items():
        encoded_list = list(text.encode("utf-8")) # [234,121,345]
        adj_pairs = Counter()
        # obtain adj pairs
        for i in range(len(encoded_list)-1):
            s_byte,e_byte = encoded_list[i],encoded_list[i+1]
            combo = (bytes(s_byte),bytes(e_byte))
            if combo in adj_pairs:
                adj_pairs[combo] += 1
            else:
                adj_pairs[combo] = count
        adj_pairs_total.update(adj_pairs)

    count = len(vocab)
    while len(vocab) < vocab_size: # check length of the vocab if meets max vocab_size stop, output vocab otherwise still iterate
        # Merge the most frequent pair into a new token ID + byte combo. How to add bytes together? Concat (just use +)?
        best_pair = max(adj_pairs_total, key = lambda pair: (adj_pairs_total[pair],pair))
        if best_pair in vocab: # always wrong
            adj_pairs_total.pop(best_pair,None)
        else:
            count += 1
            vocab[best_pair] = count
            merge() # merge not implemented.






    # vocab: dict[int, bytes] - starting with 0-256 -> bytes (010101)
    # Key start with byte-level meaning encode with UTF-8 and represent each token with 0-256 as each byte representation.
    # (Q: for characters that requires multiple bytes just put multiple bytes combined yup it's a ordered series of bytes? YES)
    # Then merge most common pair of bytes combo's together based on most common character/character group pairs.
    # Until rounds of merging is done or max vocab size is filled.




def pre_tokenization(ind_pair: tuple[int,int], filepath: str) -> Counter:
    """
    Input index pairs of file locations and output list of bytes in UTF-8 for the subest strings.
    """
    PAT = r"""'(?:[sdmt]|ll|ve|re)| ?\p{L}+| ?\p{N}+| ?[^\s\p{L}\p{N}]+|\s+(?!\S)|\s+"""
    start,end = ind_pair
    with open(filepath, "rb") as file:
        file.seek(start)
        chunk = file.read(end-start).decode("utf-8", errors="ignore")
    # Find all instances that matches these patterns.
    # It tries from left to right to find the first one that matches.
    tokens = regex.findall(PAT, chunk)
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
    worker_f = partial(pre_tokenization, filepath = filepath)
    with Pool(num_processes) as pool:
        char_counts = pool.map(worker_f,boundary_pairs) # how do I merge it back for each results??
        # Run pre-tokenization on your chunk and store the counts for each pre-token
    total_counts = Counter()

    for counter in char_counts:
        total_counts.update(counter)

    # removing special tokens - NOT DONE YET
    # Implement naive steps of BPE training.
    # What is BPE training doing?
    # Start with after pre_tokenization so that BPE won't train across two pieces of text. Also we don't need to train
    # on repetitive text as well.
    # [(' newest', 5), (' low', 4), (' widest', 3), ('\n', 2), ('low', 1), ('lower', 1), (' lower', 1), ('newest', 1)]
    # Train a tokenizer that would represent characters or group of characters with numeric representations.
    # vocab: dict[int, bytes] - starting with 0-256 -> bytes (010101)
    # Key start with byte-level meaning encode with UTF-8 and represent each token with 0-256 as each byte representation.
    # (Q: for characters that requires multiple bytes just put multiple bytes combined yup it's a ordered series of bytes? YES)
    # Then merge most common pair of bytes combo's together based on most common character/character group pairs.
    # Until rounds of merging is done or max vocab size is filled.


    print(total_counts.most_common(10))