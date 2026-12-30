# pylint: skip-file
import io
import unittest
from alibabacloud_oss_v2 import io_utils

class TestIoUtils(unittest.TestCase):
    def test_section_read_at_uses_relative_offset_without_advancing(self):
        source = io_utils.ReadAtReader(io.BytesIO(b'prefixABCDEsuffix'))
        part = io_utils.SectionReader(source, 6, 5)
        self.assertEqual(part.read(2), b'AB')
        self.assertEqual(part.read_at(0, 2), b'AB')
        self.assertEqual(part.read_at(4, 20), b'E')
        self.assertEqual(part.read_at(1), b'BCDE')
        self.assertEqual(part.tell(), 2)
        self.assertEqual(part.read(), b'CDE')

    def test_section_read_at_after_eof_stays_inside_the_part(self):
        source = io_utils.ReadAtReader(io.BytesIO(b'prefixABCDEsuffix'))
        part = io_utils.SectionReader(source, 6, 5)
        part.seek(5)
        self.assertEqual(part.read_at(0), b'ABCDE')
        self.assertEqual(part.read_at(-1, 1), b'')
        self.assertEqual(part.read_at(5, 1), b'')
        self.assertEqual(part.read_at(2, 0), b'')
        self.assertEqual(part.tell(), 5)
        self.assertEqual(part.read(), b'')

    def test_limit_reader(self):
        rb = io.StringIO("hello")
        r = io_utils.LimitReader(rb, 2)
        d = r.read()
        self.assertEqual('he', d)

        rb = io.StringIO("hello")
        r = io_utils.LimitReader(rb, 3)
        d = r.read(10)
        self.assertEqual('hel', d)
 
        rb = io.StringIO("hello")
        r = io_utils.LimitReader(rb, 3)
        d = r.read(1)
        self.assertEqual('h', d)


        rb = io.BytesIO(b"hello")
        r = io_utils.LimitReader(rb, 2)
        d = r.read()
        self.assertEqual(b'he', d)

        rb = io.BytesIO(b"hello")
        r = io_utils.LimitReader(rb, 3)
        d = r.read(10)
        self.assertEqual(b'hel', d)
 
        rb = io.BytesIO(b"hello")
        r = io_utils.LimitReader(rb, 3)
        d = r.read(1)
        self.assertEqual(b'h', d)


