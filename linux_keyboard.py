"""Linux virtual keyboard; no global keyboard listener."""
from macro_core import parse_shortcut

SPECIAL = {'ctrl':'LEFTCTRL', 'alt':'LEFTALT', 'shift':'LEFTSHIFT', 'win':'LEFTMETA',
           'esc':'ESC', 'page_up':'PAGEUP', 'page_down':'PAGEDOWN',
           'media_volume_mute':'MUTE', 'media_volume_up':'VOLUMEUP',
           'media_volume_down':'VOLUMEDOWN', 'media_play_pause':'PLAYPAUSE',
           'media_next':'NEXTSONG', 'media_previous':'PREVIOUSSONG'}
PUNCT = {' ':'SPACE', '\n':'ENTER', '\t':'TAB', '-':'MINUS', '=':'EQUAL',
         '[':'LEFTBRACE', ']':'RIGHTBRACE', '\\':'BACKSLASH', ';':'SEMICOLON',
         "'":'APOSTROPHE', ',':'COMMA', '.':'DOT', '/':'SLASH', '`':'GRAVE'}
SHIFTED = dict(zip('!@#$%^&*()_+{}|:"<>?~', '1234567890-=[]\\;\',./`'))


def resolve(value, e):
    return [getattr(e, 'KEY_' + SPECIAL.get(token, token.upper())) for token in parse_shortcut(value)]


def text_keys(value, e):
    result = []
    for char in value:
        shift = char in SHIFTED or char in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
        base = SHIFTED.get(char, char.lower())
        if base in PUNCT:
            name = PUNCT[base]
        elif base in 'abcdefghijklmnopqrstuvwxyz0123456789' and len(base) == 1:
            name = base.upper()
        else:
            raise ValueError('Linux test version supports US-layout ASCII text only.')
        result.append((getattr(e, 'KEY_' + name), shift))
    return result


class LinuxKeyboard:
    def __init__(self):
        from evdev import UInput, ecodes
        self.e = ecodes
        names = set(SPECIAL.values()) | set(PUNCT.values()) | set('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789')
        names |= {'ENTER','TAB','SPACE','BACKSPACE','DELETE','INSERT','HOME','END','UP','DOWN','LEFT','RIGHT'}
        names |= {f'F{i}' for i in range(1,21)}
        self.device = UInput({ecodes.EV_KEY: sorted({getattr(ecodes,'KEY_'+n) for n in names})}, name='MacroPad Virtual Keyboard')

    def resolve(self, value):
        return resolve(value, self.e)

    def validate_text(self, value):
        text_keys(value, self.e)

    def press(self, key):
        self.device.write(self.e.EV_KEY, key, 1)
        self.device.syn()

    def release(self, key):
        self.device.write(self.e.EV_KEY, key, 0)
        self.device.syn()

    def type(self, value):
        for key, shift in text_keys(value, self.e):
            if shift:
                self.press(self.e.KEY_LEFTSHIFT)
            try:
                self.press(key)
                self.release(key)
            finally:
                if shift:
                    self.release(self.e.KEY_LEFTSHIFT)

    def close(self):
        self.device.close()
