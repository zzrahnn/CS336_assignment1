if __name__ == "__main__":
    # ## Q1: chr(0) == Null
    # val_chr0 = chr(0)
    # print(val_chr0)
    # ## Q2: repr() = "string representation" is useful for debugging, as it shows the string representation of the object, including escape characters.
    # print(repr(val_chr0))
    # ## Q3: check null character in string. It will not take any space in the string, but it will be present in the string representation.
    # chr(0)
    # print(chr(0))
    # "this is a test" + chr(0) + "random string"
    # print(repr("this is a test" + chr(0) + "random string"))
    # print("this is a test" + chr(0) + "random string")

    # test_string ="hello! こんにちは!" # original Unicode string
    # utf8_encoded = test_string.encode("utf-8") # Bytes representation 
    # # print(utf8_encoded)
    # # list_of_bytes = list(utf8_encoded) # Bytes numbers representation
    # # print(list_of_bytes)
    # # print(len(list_of_bytes)) # Number of bytes. Same length as bytes units. For eg, \xe3 = 227. Each byte is between 0 - 255. So, the length of bytes representation is the number of bytes in the string.
    # # print(len(test_string))
    # # print(len(utf8_encoded)) # Same as len(list_of_bytes)
    # # print(utf8_encoded.decode("utf-8")) # Decoding back to original string
    
    # # What are some reasons to prefer training our tokenizer on UTF-8 encoded bytes, 
    # # rather than UTF-16 or UTF-32? 
    # # It may be helpful to compare the output of these encodings for variousinput strings.
    # # Better for storage. We can compute the length of bytes using different encodings.
    # utf16_encoded = test_string.encode("utf-16")
    # utf32_encoded = test_string.encode("utf-32")
    # print(len(utf8_encoded))
    # print(len(utf16_encoded))
    # print(len(utf32_encoded))

    # Why this is wrong? This is wrong because for some characters it's represented by multiple bytes. 
    # Now you are breaking them down by single bytes and decoding rather than decoding by a group of bytes.
    # Directly decode all bytestring at once. Don't truncate them into single bytes then decode.
    # def decode_utf8_bytes_to_str_wrong(bytestring: bytes):
    #     return bytestring.decode("utf-8")
    # # First split each byte 
    # # then put that into a string 
    # # then cast the string into byte 
    # # then decode the byte string 
    # # then join them together with no space 
    # byte_string = test_string.encode("utf-8")
    # print(byte_string)
    # print([bytes([b]) for b in byte_string])
    # print(decode_utf8_bytes_to_str_wrong("hello!こんにちは".encode("utf-8")))

    # When you take a character that requires 3 bytes to represent and you take some random sample of 2 of the 3 bytes it won't be able to decode.
    # encode_string = "こ".encode('utf-8')
    # print(encode_string)
    # print(encode_string[:2].decode("utf-8"))


    
