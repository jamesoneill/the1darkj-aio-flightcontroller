import unittest
from build import decode


class Corruption(unittest.TestCase):
    def test_intel_hex(self):
        eof = b':00000001FF\n'
        good = b':03000000022FFDCF\n'
        self.assertEqual(decode(good+eof),{0:2,1:47,2:253})
        for fault in (good, eof, good+good+eof, good+eof+good, good.replace(b'CF',b'CE')+eof,
                      good.replace(b'03',b'02')+eof,b':01F7FF000009\n'+eof,b':0100000200FD\n'+eof):
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                decode(fault)


if __name__ == '__main__':
    unittest.main()
