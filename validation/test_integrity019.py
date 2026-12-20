import struct
from pathlib import Path
import unittest
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'rf'))
from integrity019 import crc32_mpeg2, verify_image


def sample():
    def segment(payload):
        return struct.pack('<II',0,len(payload))+payload
    boot=b'\xe9\x02'+bytes(6)+segment(b'abcd')+segment(b'1234')
    boot+=bytes(15)+bytes([0xef])
    app=b'\xe9\x01'+bytes(6)+segment(bytes(8)+b'hi')
    app+=bytes(5)+bytes([0xee])
    data=bytearray(boot.ljust(4096,b'\xaa')+app)
    struct.pack_into('<II',data,0x1010,len(data),crc32_mpeg2(data))
    return data


class Integrity(unittest.TestCase):
    def test_polynomial(self):
        self.assertEqual(crc32_mpeg2(b'123456789'),0x0376e6e7)

    def test_all_regions(self):
        fixture=sample()
        size=len(fixture)
        self.assertEqual(verify_image(fixture+b'ELRS',size)['segments'],[2,1])
        for at in (0,1,4,12,19,24,28,32,43,44,100,4095,4096,4097,4108,4112,4116,4120,4122,4127):
            for bit in range(8):
                changed=bytearray(fixture)
                changed[at]^=1<<bit
                with self.subTest(at=at,bit=bit), self.assertRaises(ValueError):
                    verify_image(changed,size)
        for bad in (0,4096,size-1,size+1,size+16):
            with self.assertRaises(ValueError):
                verify_image(fixture,bad)

    def test_two_bit_payload_preserves_xor(self):
        data=sample()
        data[4120]^=1
        data[4121]^=1
        with self.assertRaisesRegex(ValueError,'application CRC'):
            verify_image(data,len(data))


if __name__=='__main__':
    unittest.main()
