import os
import regex
from typing import BinaryIO
from multiprocessing import Pool
from functools import partial
from collections import Counter,defaultdict

# Problem train_bpe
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
    file.seek(0, os.SEEK_END) # moves the file read system to the end of the file.
    file_size = file.tell() # outputs the current position
    file.seek(0) # change the position to 0

    chunk_size = file_size // desired_num_chunks

    # Initial guesses for chunk boundary locations, uniformly spaced
    # Chunks start on previous index, don't include last index
    chunk_boundaries = [i * chunk_size for i in range(desired_num_chunks + 1)] # indexes of all the chunk boundary ids
    chunk_boundaries[-1] = file_size # last one shall be exactly at the boundary

    mini_chunk_size = 4096  # Read ahead by 4k bytes at a time

    for bi in range(1, len(chunk_boundaries) - 1):
        initial_position = chunk_boundaries[bi] # start of a chunk
        file.seek(initial_position)  # Start at boundary guess
        while True:
            mini_chunk = file.read(mini_chunk_size)  # Read a mini chunk

            # If EOF (end of the file), was reached early than the last chunk initiated we keep everything after that to be starting full file siles.
            if mini_chunk == b"": 
                chunk_boundaries[bi] = file_size
                break

            # Find the special token in the mini chunk
            found_at = mini_chunk.find(split_special_token)
            if found_at != -1:
                chunk_boundaries[bi] = initial_position + found_at 
                # merge the content between start point and special token to previous trunk. Start the new trunk after the special token.
                # I don't need to process the chunk_boundaries[bi] to chunk_boundaries[bi + 1] anymore because I only care about all the previous boundaries
                # up to bi is not stand between 2 special tokens.
                break
            initial_position += mini_chunk_size # if I haven't found special token scan the next mini-chunk

    # Make sure all boundaries are unique, but might be fewer than desired_num_chunks
    return sorted(set(chunk_boundaries)) # this is when you reached to the end early and remove the duplicates.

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

def merge(tokens: list[bytes], best_pair: tuple[bytes, bytes]) -> list[bytes]:
    new_tokens = []
    i = 0
    while i < len(tokens):                      # fix 1
        if i + 1 < len(tokens) and tokens[i] == best_pair[0] and tokens[i+1] == best_pair[1]:
            new_tokens.append(best_pair[0] + best_pair[1])   # concat bytes
            i += 2
        else:
            new_tokens.append(tokens[i])
            i += 1
    return new_tokens


def build_adj_pairs(pre_tokenized_counter: Counter, word_tokens: dict) -> Counter:
    # pre_tokenized_counter = [(' newest', 5), (' low', 4), (' widest', 3), ('\n', 2), ('low', 1), ('lower', 1), (' lower', 1), ('newest', 1)]
    # word_tokens = {' low' -> [b' ', b'l', b'o', b'w']}
    adj_pairs_total = Counter()
    for text, count in pre_tokenized_counter.items():
        tokens = word_tokens[text]              # current (already merged) tokens, fix 5
        for i in range(len(tokens) - 1):
            adj_pairs_total[(tokens[i], tokens[i+1])] += count   # fix 3
    return adj_pairs_total                      # fix 4


def bpe_tokenizer_trainer(pre_tokenized_counter: Counter, vocab_size: int, special_tokens: list[str]):
    # pre_tokenized_counter = [(' newest', 5), (' low', 4), (' widest', 3), ('\n', 2), ('low', 1), ('lower', 1), (' lower', 1), ('newest', 1)]
    vocab = {i: bytes([i]) for i in range(256)}
    for tok in special_tokens:                  # fix 8
        vocab[len(vocab)] = tok.encode("utf-8") # adding special token to the vocabulary.
    merges = []

    # each pre-token as a list of single bytes: ' low' -> [b' ', b'l', b'o', b'w']   THIS IS THE KEY STRUCTURE text -> tokens.
    word_tokens = {text: [bytes([b]) for b in text.encode("utf-8")] for text in pre_tokenized_counter}

    while len(vocab) < vocab_size:
        adj_pairs_total = build_adj_pairs(pre_tokenized_counter, word_tokens)
        if not adj_pairs_total:                 # nothing left to merge
            break
        best_pair = max(adj_pairs_total, key=lambda pair: (adj_pairs_total[pair], pair))
        vocab[len(vocab)] = best_pair[0] + best_pair[1]   # fix 7: id -> bytes
        merges.append(best_pair)
        for text in word_tokens:                # apply merge, keep it for next round
            # word_tokens[text] = [b' ', b'l', b'o', b'w']
            word_tokens[text] = merge(word_tokens[text], best_pair)
    return vocab, merges

# def merge(encoded_list, best_pair, new_ind):
#     new_encoded_list = []
#     i = 0
#     while i < len(encoded_list):
#         if i + 1 < len(encoded_list) and encoded_list[i] == best_pair[0] and encoded_list[i+1] == best_pair[1]:
#             new_encoded_list.append(new_ind)
#             i += 2
#         else:
#             new_encoded_list.append(encoded_list[i])
#             i += 1
#     return new_encoded_list

# def build_adj_pairs(pre_tokenized_counter,best_pair, new_ind):
#     #pre_tokenized_counter =  [(' newest', 5), (' low', 4), (' widest', 3), ('\n', 2), ('low', 1), ('lower', 1), (' lower', 1), ('newest', 1)]
#     adj_pairs_total = Counter()
#     for text, count in pre_tokenized_counter.items():
#         encoded_list = list(text.encode("utf-8")) # [234,121,345]
#         # merge the new
#         encoded_list = merge(encoded_list, best_pair, new_ind)
#         adj_pairs = Counter()
#         # obtain adj pairs
#         for i in range(len(encoded_list)-1):
#             s_byte,e_byte = encoded_list[i],encoded_list[i+1]
#             combo = (bytes(s_byte),bytes(e_byte))
#             if combo in adj_pairs:
#                 adj_pairs[combo] += 1
#             else:
#                 adj_pairs[combo] = count
#         adj_pairs_total.update(adj_pairs)


# def bpe_tokenizer_trainer(pre_tokenized_counter: Counter, vocab_size: int, special_tokens: list[str]):
#     # Implement naive steps of BPE training.
#     # What is BPE training doing?
#     # Start with after pre_tokenization so that BPE won't train across two pieces of text. Also we don't need to train
#     # on repetitive text as well.
#     # [(' newest', 5), (' low', 4), (' widest', 3), ('\n', 2), ('low', 1), ('lower', 1), (' lower', 1), ('newest', 1)]
#     # Train a tokenizer that would represent characters or group of characters with numeric representations.

#     # Create an initial tokenizer with int -> byte
#     # We also will have a map from string -> int
#     vocab = {integer:bytes([integer]) for integer in range(256)}
#     merges = []

#     # Iterate the keys in the counter and apply counts to calculate weights
#     # Output: adjacent byte pair : counts, ties rank lexigraphically (bytes IDs are natually way to do that).
#     adj_pairs_total = Counter()
#     for text, count in pre_tokenized_counter.items():
#         encoded_list = list(text.encode("utf-8")) # [234,121,345]
#         adj_pairs = Counter()
#         # obtain adj pairs
#         for i in range(len(encoded_list)-1):
#             s_byte,e_byte = encoded_list[i],encoded_list[i+1]
#             combo = (bytes([s_byte]),bytes([e_byte]))
#             if combo in adj_pairs:
#                 adj_pairs[combo] += count
#             else:
#                 adj_pairs[combo] = count
#         adj_pairs_total.update(adj_pairs)
#     # overall adj_pairs_total = combo bytes: counts

#     max_ind = len(vocab)
#     while len(vocab) < vocab_size: # check length of the vocab if meets max vocab_size stop, output vocab otherwise still iterate
#         # Merge the most frequent pair into a new token ID + byte combo. How to add bytes together? Concat (just use +)?
#         best_pair = max(adj_pairs_total, key = lambda pair: (adj_pairs_total[pair],pair)) # can I do max(adj_pairs_total, key = adj_pairs_total.get())?
#         # if best_pair in vocab: # always wrong
#         #     adj_pairs_total.pop(best_pair,None)
#         # else:
#         max_ind += 1
#         vocab[best_pair] = max_ind # always asign to the max ind
#         adj_pairs_total = build_adj_pairs(pre_tokenized_counter,best_pair, max_ind) # merge not implemented.
#         merges.append(best_pair)
#     return vocab, merges


#### Original in class functions.
# def count_adjacent_pairs(indices: list[int]) -> dict[tuple[int, int], int]:
#    """Return a dictionary mapping each adjacent pair of tokens in `indices` to the number of times it occurs."""
#    counts = defaultdict(int)
#    for index1, index2 in zip(indices, indices[1:]):
#        counts[(index1, index2)] += 1
#    return counts

# def merge(indices: list[int], pair: tuple[int, int], new_index: int) -> list[int]:
#     """Return `indices`, but with all instances of `pair` replaced with `new_index`."""
#     new_indices = []
#     i = 0
#     while i < len(indices):
#         if i + 1 < len(indices) and indices[i] == pair[0] and indices[i + 1] == pair[1]:
#             new_indices.append(new_index)
#             i += 2
#         else:
#             new_indices.append(indices[i])
#             i += 1
#     return new_indices

# def train_bpe(string: str, num_merges: int) -> BPETokenzierParams:
#     # Goal: having an input string -> make many merges such that the input string can be represented using a 
#     # trained BPE such that the trained BPE can represent the string in a highly efficient way.
#     # start with string -> byte (byte level tokenizer)
#     indices = list(string.encode("utf-8")) # string -> byte integers
#     merges: dict[tuple[int,int],int] = {} # initiate merges into a dictionary, index1, index2 -> merged index
#     vocab: dict[int,bytes] = {x: bytes([x]) for x in range(256)} # index -> UTF8-bytes
#     for i in range(num_merges):
#         # count the number of occurences of each pair of tokens.
#         counts = count_adjacent_pairs(indices) # (byte1,byte2):count

#         # find the most common pair
#         pair = max(counts, key = counts.get())

#         # merge that pair
#         new_index = 256 + 1 # new id
#         vocab[new_index] = vocab[pair[0]] + vocab[pair[1]] # add the most frequent string pair to the new ID
#         indices = merge(indices, pair, new_index) # make the original id of the two merged pair into the new ID.
#     Compression_ratio = get_compression_ratio(string, indices)
#     return BPETokenizerParams(vocab = vocab, merges = merges)








    # vocab: dict[int, bytes] - starting with 0-256 -> bytes (010101)
    # Key start with byte-level meaning encode with UTF-8 and represent each token with 0-256 as each byte representation.
    # (Q: for characters that requires multiple bytes just put multiple bytes combined yup it's a ordered series of bytes? YES)
    # Then merge most common pair of bytes combo's together based on most common character/character group pairs.
    # Until rounds of merging is done or max vocab size is filled.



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