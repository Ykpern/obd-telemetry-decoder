def decode(frame):
    d = bytes.fromhex(frame)
    pid = d[1] if len(d) > 1 and d[0] == 65 else None
    if pid == 12 and len(d) == 4:
        return ('rpm', (d[2] * 256 + d[3]) / 4)
    if pid == 13 and len(d) == 3:
        return ('kmh', d[2])
    if pid == 5 and len(d) == 3:
        return ('coolant_c', d[2] - 40)
    raise ValueError('Unsupported response')
if __name__ == '__main__':
    for frame in ('41 0C 1A F8', '41 0D 58', '41 05 78'):
        print(decode(frame))
