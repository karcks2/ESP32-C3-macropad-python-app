import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from macro_core import (default_config, find_port, load_config, save_config,
                        parse_shortcut, validate_macro, PRESETS, Protocol)


class MacroTests(unittest.TestCase):
    def test_defaults(self):
        cfg = default_config()
        self.assertEqual(list(cfg['macros']), ['a', 'b', 'c', 'd'])
        self.assertEqual(cfg['macros']['d']['value'], 'D')

    def test_shortcut(self):
        self.assertEqual(parse_shortcut('Ctrl + Shift + S'), ['ctrl', 'shift', 's'])
        self.assertEqual(parse_shortcut('Windows+D'), ['win', 'd'])
        self.assertEqual(parse_shortcut('Mute'), ['media_volume_mute'])

    def test_presets(self):
        for value in PRESETS.values():
            parse_shortcut(value)

    def test_invalid(self):
        for shortcut in ('', 'Ctrl+', 'Ctrl', 'A+B', 'Ctrl+Ctrl+C', 'Ctrl+Shift', 'Ctrl+F21'):
            with self.subTest(shortcut=shortcut), self.assertRaises(ValueError):
                parse_shortcut(shortcut)

    def test_text(self):
        self.assertEqual(validate_macro('Text', 'Tere, õäö!')['value'], 'Tere, õäö!')
        with self.assertRaises(ValueError):
            validate_macro('Text', '')
        self.assertEqual(validate_macro('Disabled', 'A')['value'], '')

    def test_save_reload(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'settings.json'
            cfg = default_config()
            self.assertEqual(load_config(path), (cfg, None))
            cfg['port'] = 'COM5'
            cfg['macros']['a'] = {'kind': 'Text', 'value': 'Tere!'}
            save_config(path, cfg)
            self.assertEqual(load_config(path), (cfg, None))
            path.write_text('broken', encoding='utf-8')
            fallback, warning = load_config(path)
            self.assertEqual(fallback, default_config())
            self.assertTrue(warning)

    def test_protocol(self):
        p = Protocol()
        self.assertEqual(p.feed(b'a\r'), [])
        self.assertEqual(p.feed(b'\nb\nc\r\n'), ['a', 'b', 'c'])
        self.assertEqual(p.feed(b'GPIO 2: 1\r\n\xff\n'), [])
        self.assertEqual(p.feed(b'x'*100+b'a\nd\n'), ['d'])

    def test_ports(self):
        esp = SimpleNamespace(device='COM4', vid=0x303A, pid=0x1001)
        esp2 = SimpleNamespace(device='COM6', vid=0x303A, pid=0x1001)
        other = SimpleNamespace(device='COM8', vid=0, pid=1)
        self.assertEqual(find_port([esp, other], 'Auto'), ('COM4', None))
        self.assertIsNone(find_port([esp, esp2], 'Auto')[0])
        self.assertEqual(find_port([esp, esp2], 'COM6'), ('COM6', None))
        self.assertIsNone(find_port([other], 'Auto')[0])
        self.assertIsNone(find_port([], 'COM6')[0])


if __name__ == '__main__':
    unittest.main()
