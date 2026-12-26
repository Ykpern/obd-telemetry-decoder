from obd_codec import decode
assert decode('41 0C 1A F8') == ('rpm', 1726)
assert decode('41 0D 58') == ('kmh', 88)
assert decode('41 05 78') == ('coolant_c', 80)
print('Decoder tests passed')
