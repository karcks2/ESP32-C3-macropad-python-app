"""Pure configuration and protocol helpers (no GUI or hardware required)."""
import json
from pathlib import Path

BUTTONS = ('a', 'b', 'c', 'd')
PINS = (8, 10, 4, 2)
MODIFIERS = {'ctrl', 'alt', 'shift', 'win'}
ALIASES = {'control': 'ctrl', 'windows': 'win', 'cmd': 'win',
           'escape': 'esc', 'return': 'enter', 'del': 'delete',
           'pageup': 'page_up', 'pagedown': 'page_down', 'spacebar': 'space',
           'mute': 'media_volume_mute', 'volumeup': 'media_volume_up',
           'volumedown': 'media_volume_down', 'playpause': 'media_play_pause',
           'nexttrack': 'media_next', 'prevtrack': 'media_previous'}
NAMED = {'enter', 'esc', 'tab', 'space', 'backspace', 'delete', 'insert',
         'home', 'end', 'page_up', 'page_down', 'up', 'down', 'left', 'right',
         'media_volume_mute', 'media_volume_up', 'media_volume_down',
         'media_play_pause', 'media_next', 'media_previous'} | {f'f{i}' for i in range(1, 21)}
PRESETS = {'Copy': 'Ctrl+C', 'Paste': 'Ctrl+V', 'Cut': 'Ctrl+X', 'Undo': 'Ctrl+Z',
           'Redo': 'Ctrl+Y', 'Save': 'Ctrl+S', 'Select all': 'Ctrl+A',
           'Switch window': 'Alt+Tab', 'Show desktop': 'Win+D',
           'Mute audio': 'Mute', 'Volume up': 'VolumeUp', 'Volume down': 'VolumeDown',
           'Play / pause': 'PlayPause', 'Next track': 'NextTrack', 'Previous track': 'PrevTrack'}


def default_config():
    return {'port': 'Auto', 'macros': {k: {'kind': 'Shortcut', 'value': k.upper()} for k in BUTTONS}}


def parse_shortcut(value):
    raw = value.strip().lower().split('+')
    tokens = [ALIASES.get(t.strip(), t.strip()) for t in raw]
    if not tokens or any(not t for t in tokens):
        raise ValueError('Enter a shortcut, e.g. Ctrl+Shift+S.')
    if len(set(tokens)) != len(tokens):
        raise ValueError('A shortcut cannot contain the same key twice.')
    if any(t not in MODIFIERS for t in tokens[:-1]) or tokens[-1] in MODIFIERS:
        raise ValueError('Use modifiers followed by one key, e.g. Ctrl+C.')
    key = tokens[-1]
    if key not in NAMED and not (len(key) == 1 and key in 'abcdefghijklmnopqrstuvwxyz0123456789'):
        raise ValueError('Unsupported key. Use letters, digits, F1-F20 or a named key.')
    return tokens


def validate_macro(kind, value):
    if kind == 'Shortcut':
        parse_shortcut(value)
    elif kind == 'Text':
        if not value or len(value) > 500:
            raise ValueError('Enter between 1 and 500 characters of text.')
    elif kind != 'Disabled':
        raise ValueError('Unknown macro type.')
    return {'kind': kind, 'value': value if kind != 'Disabled' else ''}


def load_config(path):
    path = Path(path)
    if not path.exists():
        return default_config(), None
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        port = data['port']
        if not isinstance(port, str) or not port:
            raise ValueError('Invalid port')
        macros = {}
        for k in BUTTONS:
            entry = data['macros'][k]
            if not isinstance(entry['value'], str):
                raise ValueError('Invalid macro value')
            macros[k] = validate_macro(entry['kind'], entry['value'])
        return {'port': port, 'macros': macros}, None
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return default_config(), f'Could not load settings: {exc}. Defaults loaded; save to replace.'


def save_config(path, config):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding='utf-8')
    temp.replace(path)


class Protocol:
    def __init__(self):
        self.buffer = bytearray()
        self.discard = False

    def feed(self, chunk):
        events = []
        for byte in chunk:
            if byte == 10:
                if not self.discard:
                    line = bytes(self.buffer).strip(b'\r')
                    if line in (b'a', b'b', b'c', b'd'):
                        events.append(line.decode('ascii'))
                self.buffer.clear()
                self.discard = False
            elif not self.discard:
                self.buffer.append(byte)
                if len(self.buffer) > 64:
                    self.buffer.clear()
                    self.discard = True
        return events


def find_port(ports, selection):
    if selection != 'Auto':
        if any(p.device == selection for p in ports):
            return selection, None
        return None, f'Waiting for {selection}...'
    matches = [p.device for p in ports if (p.vid, p.pid) == (0x303A, 0x1001)]
    if len(matches) == 1:
        return matches[0], None
    if len(matches) > 1:
        return None, 'Multiple ESP32 devices found. Select the MacroPad serial port.'
    return None, 'Waiting for MacroPad USB connection...'
