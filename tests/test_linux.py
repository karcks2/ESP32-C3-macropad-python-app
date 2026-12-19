import unittest
from linux_keyboard import resolve, text_keys

class FakeCodes:
    def __getattr__(self, name):
        return name

class LinuxMappingTests(unittest.TestCase):
    def test_shortcut(self):
        self.assertEqual(resolve('Ctrl+Shift+S', FakeCodes()), ['KEY_LEFTCTRL','KEY_LEFTSHIFT','KEY_S'])
    def test_media(self):
        self.assertEqual(resolve('PlayPause', FakeCodes()), ['KEY_PLAYPAUSE'])
    def test_text(self):
        self.assertEqual(text_keys('Ab!', FakeCodes()), [('KEY_A',True),('KEY_B',False),('KEY_1',True)])
    def test_unsupported_text(self):
        with self.assertRaises(ValueError):
            text_keys('õ', FakeCodes())
