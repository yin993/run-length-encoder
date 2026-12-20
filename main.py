from os import environ, listdir

inp = environ.get("MAKEFUN_INPUT_DIR", "/input")
outd = environ.get("MAKEFUN_OUTPUT_DIR", "/output")
name = listdir(inp)[0]
s = open(inp + "/" + name, "rb").read().rstrip(b"\r\n")
n = len(s)
if not n:
    result = b""
else:
    # Boundary mask, one byte per letter: 1 where a run starts, else 0.
    # XOR with the input shifted by one byte is nonzero exactly at run
    # starts (the first byte XORs against 0 and letters are nonzero).
    x = int.from_bytes(s)
    to_one = b"\x00" + b"\x01" * 255
    mask = (x ^ (x >> 8)).to_bytes(n).translate(to_one)
    if mask.count(0, 0, 8192) * 8 < min(n, 8192):
        # Almost every run has length 1: interleave letters with "1" in
        # bulk, then splice in the true count at each longer run.
        out = bytearray(n * 2)
        out[0::2] = s
        out[1::2] = b"1" * n
        find = mask.find
        pos = find(0)
        if pos < 0:
            result = out
        else:
            res = bytearray()
            start = 0
            while pos >= 0:
                end = find(1, pos)
                if end < 0:
                    end = n
                res += out[start * 2:(pos - 1) * 2 + 1]
                res += str(end - pos + 1).encode()
                start = end
                pos = find(0, end)
            res += out[start * 2:]
            result = res
    else:
        # Run letters: keep only run-start bytes (AND with 0xFF there,
        # then delete the zeroed bytes). Run lengths minus one are the
        # zero-segment lengths between the mask's 1 bytes.
        letters = (x & int.from_bytes(
            mask.translate(b"\x00" + b"\xff" * 255))).to_bytes(n)
        letters = letters.translate(None, b"\x00")
        segs = mask.split(b"\x01")
        del segs[0]
        try:
            seglens = bytes(map(len, segs))
            digits = seglens.translate(b"123456789" + bytes(247))
        except ValueError:
            # A run longer than 256: lengths need wider storage, and any
            # length past 255 must be marked for the splice below even
            # when its low byte happens to look like a short run.
            from array import array
            raw = array("I", map(len, segs)).tobytes()
            digits = bytearray(
                raw[0::4].translate(b"123456789" + bytes(247)))
            for part in (raw[1::4], raw[2::4]):
                marks = part.translate(to_one)
                pos = marks.find(1)
                while pos >= 0:
                    digits[pos] = 0
                    pos = marks.find(1, pos + 1)
        out = bytearray(len(letters) * 2)
        out[0::2] = letters
        out[1::2] = digits
        pos = digits.find(0)
        if pos < 0:
            result = out
        else:
            # Counts of 10 or more were left as a zero marker; splice
            # the true count in at those few runs.
            res = bytearray()
            start = 0
            while pos >= 0:
                res += out[start * 2:pos * 2]
                res.append(letters[pos])
                res += str(len(segs[pos]) + 1).encode()
                start = pos + 1
                pos = digits.find(0, start)
            res += out[start * 2:]
            result = res
open(outd + "/" + name[:-2] + "out", "wb").write(result)
