"""MacroPad desktop application for Windows 10/11."""
import ctypes
from ctypes import wintypes
import os
import queue
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import ttk, messagebox

from macro_core import (BUTTONS, PINS, PRESETS, default_config, parse_shortcut,
                        validate_macro, load_config, save_config, Protocol, find_port)

APP_DIR = (Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'MacroPad' if sys.platform == 'win32' else Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config') / 'MacroPad')
SETTINGS = APP_DIR / 'settings.json'
BAUD = 115200


class Connection(threading.Thread):
    def __init__(self, events, serial, list_ports, selection):
        super().__init__(daemon=True)
        self.events = events
        self.serial = serial
        self.list_ports = list_ports
        self.selection = selection
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.version = 0
        self.last_status = None

    def select(self, selection):
        with self.lock:
            self.selection = selection
            self.version += 1

    def current(self):
        with self.lock:
            return self.selection, self.version

    def status(self, text, connected=False):
        status = (text, connected)
        if status != self.last_status:
            self.events.put(('status', status))
            self.last_status = status

    def run(self):
        while not self.stop_event.is_set():
            selection, version = self.current()
            try:
                port, reason = find_port(self.list_ports.comports(), selection)
                if port is None:
                    self.status(reason)
                    self.stop_event.wait(1)
                    continue
                with self.serial.Serial(port, BAUD, timeout=0.1) as device:
                    device.reset_input_buffer()
                    parser = Protocol()
                    self.status(f'Connected  /  {port}', True)
                    next_check = time.monotonic() + 1
                    while not self.stop_event.is_set() and self.current()[1] == version:
                        chunk = device.read(device.in_waiting or 1)
                        for key in parser.feed(chunk):
                            self.events.put(('button', (key, time.monotonic(), version)))
                        if time.monotonic() >= next_check:
                            if not any(p.device == port for p in self.list_ports.comports()):
                                break
                            next_check = time.monotonic() + 1
                    self.status('Disconnected / reconnecting...')
            except (self.serial.SerialException, OSError) as exc:
                self.status(f'USB unavailable: {exc}')
            self.stop_event.wait(0.7)


class MacroPadApp:
    def __init__(self, root, serial, list_ports, controller, key_enum, key_code):
        self.root = root
        self.list_ports = list_ports
        self.keyboard = controller
        self.key_enum = key_enum
        self.key_code = key_code
        self.config, warning = load_config(SETTINGS)
        self.events = queue.Queue()
        self.connected = False
        self.last_button = {}
        self.rows = {}
        self.paused = tk.BooleanVar(value=False)
        self.port = tk.StringVar(value=self.config['port'])
        self.status_text = tk.StringVar(value='Searching for MacroPad...')
        self.footer = tk.StringVar(value=warning or 'Changes take effect when you click Save macros.')
        self.root.title('MacroPad | USB Macro Controller')
        self.root.geometry('790x540')
        self.root.minsize(720, 510)
        self.root.configure(bg='#eef2f6')
        self.root.protocol('WM_DELETE_WINDOW', self.close)
        self.build()
        self.refresh_ports()
        self.worker = Connection(self.events, serial, list_ports, self.config['port'])
        self.worker.start()
        self.root.after(30, self.poll)

    def build(self):
        s = ttk.Style(self.root)
        s.theme_use('clam')
        s.configure('.', font=('Segoe UI', 10))
        s.configure('TFrame', background='#eef2f6')
        s.configure('Card.TFrame', background='#ffffff')
        s.configure('TLabel', background='#eef2f6', foreground='#14243a')
        s.configure('Card.TLabel', background='#ffffff', foreground='#14243a')
        s.configure('Heading.TLabel', font=('Segoe UI', 23, 'bold'))
        s.configure('Sub.TLabel', foreground='#516174')
        s.configure('TButton', padding=(12, 7))
        s.configure('Accent.TButton', background='#2459c4', foreground='white', font=('Segoe UI', 10, 'bold'))
        s.map('Accent.TButton', background=[('active', '#1746a3'), ('disabled', '#a8b5c8')])
        s.configure('TCheckbutton', background='#eef2f6')
        s.configure('TCombobox', padding=4)
        s.configure('TEntry', padding=5)
        body = ttk.Frame(self.root, padding=(24, 18))
        body.pack(fill='both', expand=True)
        ttk.Label(body, text='MacroPad', style='Heading.TLabel').pack(anchor='w')
        ttk.Label(body, text='4-key USB controller  /  configure shortcuts and text', style='Sub.TLabel').pack(anchor='w', pady=(0, 15))
        connection = ttk.Frame(body, style='Card.TFrame', padding=12)
        connection.pack(fill='x', pady=(0, 12))
        connection.columnconfigure(1, weight=1)
        self.dot = tk.Label(connection, text='●', fg='#b87919', bg='white', font=('Segoe UI', 15))
        self.dot.grid(row=0, column=0, sticky='w', padx=(0, 8))
        ttk.Label(connection, textvariable=self.status_text, style='Card.TLabel', wraplength=415).grid(row=0, column=1, sticky='w')
        ttk.Label(connection, text='Port', style='Card.TLabel').grid(row=0, column=2, padx=(8, 5))
        self.port_box = ttk.Combobox(connection, textvariable=self.port, state='readonly', width=11, postcommand=self.refresh_ports)
        self.port_box.grid(row=0, column=3, sticky='e')
        self.port_box.bind('<<ComboboxSelected>>', self.change_port)
        ttk.Button(connection, text='Refresh', command=self.refresh_ports).grid(row=0, column=4, padx=(7, 0))
        card = ttk.Frame(body, style='Card.TFrame', padding=14)
        card.pack(fill='both', expand=True)
        card.columnconfigure(2, weight=1)
        for col, label in enumerate(('BUTTON', 'ACTION TYPE', 'SHORTCUT / TEXT', 'PRESETS')):
            ttk.Label(card, text=label, style='Card.TLabel', font=('Segoe UI', 9, 'bold')).grid(row=0, column=col, sticky='w', padx=(0, 9), pady=(0, 8))
        for i, (key, pin) in enumerate(zip(BUTTONS, PINS), 1):
            existing = self.config['macros'][key]
            kind = tk.StringVar(value=existing['kind'])
            value = tk.StringVar(value=existing['value'])
            preset = tk.StringVar(value='Choose...')
            indicator = tk.Label(card, text=f'{i}  /  GPIO {pin}', font=('Segoe UI', 10, 'bold'), bg='#e8eef8', fg='#24446d', padx=9, pady=8, anchor='w')
            indicator.grid(row=i, column=0, sticky='ew', padx=(0, 10), pady=5)
            types = ttk.Combobox(card, textvariable=kind, values=('Shortcut', 'Text', 'Disabled'), state='readonly', width=11)
            types.grid(row=i, column=1, sticky='ew', padx=(0, 10), pady=5)
            entry = ttk.Entry(card, textvariable=value)
            entry.grid(row=i, column=2, sticky='ew', padx=(0, 10), pady=5)
            presets = ttk.Combobox(card, textvariable=preset, values=tuple(PRESETS), state='readonly', width=17)
            presets.grid(row=i, column=3, sticky='ew', pady=5)
            self.rows[key] = (kind, value, preset, entry, presets, indicator)
            types.bind('<<ComboboxSelected>>', lambda e, k=key: self.update_row(k))
            presets.bind('<<ComboboxSelected>>', lambda e, k=key: self.apply_preset(k))
            self.update_row(key)
        ttk.Label(card, text='Examples: Ctrl+C, Ctrl+Shift+S, F5, Mute. Text types the entered text.', style='Card.TLabel', wraplength=680).grid(row=5, column=0, columnspan=4, sticky='w', pady=(11, 0))
        actions = ttk.Frame(body)
        actions.pack(fill='x', pady=(13, 6))
        ttk.Checkbutton(actions, text='Pause macros', variable=self.paused).pack(side='left')
        ttk.Button(actions, text='Reset defaults', command=self.reset).pack(side='right')
        ttk.Button(actions, text='Save macros', style='Accent.TButton', command=self.save).pack(side='right', padx=8)
        ttk.Label(body, textvariable=self.footer, style='Sub.TLabel', wraplength=720).pack(anchor='w')
        ttk.Label(body, text='Keep this window open or minimized. Macros run in the active app, not in this window.', style='Sub.TLabel', wraplength=720).pack(anchor='w', pady=(5, 0))

    def update_row(self, key):
        kind, value, preset, entry, presets, indicator = self.rows[key]
        entry.configure(state='disabled' if kind.get() == 'Disabled' else 'normal')
        presets.configure(state='readonly' if kind.get() == 'Shortcut' else 'disabled')
        if kind.get() != 'Shortcut':
            preset.set('Choose...')

    def apply_preset(self, key):
        kind, value, preset, *_ = self.rows[key]
        if preset.get() in PRESETS:
            kind.set('Shortcut')
            value.set(PRESETS[preset.get()])
            self.update_row(key)

    def refresh_ports(self):
        try:
            choices = ['Auto'] + sorted(p.device for p in self.list_ports.comports())
            if self.port.get() not in choices:
                choices.append(self.port.get())
            self.port_box.configure(values=choices)
        except OSError as exc:
            self.footer.set(f'Could not list USB ports: {exc}')

    def change_port(self, event=None):
        new = dict(self.config, port=self.port.get())
        try:
            save_config(SETTINGS, new)
        except OSError as exc:
            self.port.set(self.config['port'])
            messagebox.showerror('Save failed', str(exc), parent=self.root)
            return
        self.config = new
        self.connected = False
        self.worker.select(new['port'])
        self.status_text.set('Searching for MacroPad...')
        self.dot.configure(fg='#b87919')

    def save(self):
        macros = {}
        for i, key in enumerate(BUTTONS, 1):
            kind, value, *_ = self.rows[key]
            try:
                macro = validate_macro(kind.get(), value.get())
                if macro['kind'] == 'Shortcut':
                    self.resolve(macro['value'])
                elif macro['kind'] == 'Text' and sys.platform.startswith('linux'):
                    self.keyboard.validate_text(macro['value'])
                macros[key] = macro
            except (ValueError, AttributeError) as exc:
                messagebox.showerror(f'Button {i}', str(exc), parent=self.root)
                return
        new = {'port': self.config['port'], 'macros': macros}
        try:
            save_config(SETTINGS, new)
        except OSError as exc:
            messagebox.showerror('Save failed', str(exc), parent=self.root)
            return
        self.config = new
        self.footer.set('Saved. Switch to another window and press a physical button.')

    def reset(self):
        for key, macro in default_config()['macros'].items():
            kind, value, preset, *_ = self.rows[key]
            kind.set(macro['kind'])
            value.set(macro['value'])
            preset.set('Choose...')
            self.update_row(key)
        self.footer.set('Defaults restored in editor. Click Save macros to apply.')

    def resolve(self, value):
        if sys.platform.startswith('linux'):
            return self.keyboard.resolve(value)
        result = []
        for token in parse_shortcut(value):
            if len(token) == 1:
                result.append(self.key_code.from_vk(ord(token.upper())))
            else:
                try:
                    result.append(getattr(self.key_enum, 'cmd' if token == 'win' else token))
                except AttributeError as exc:
                    raise ValueError(f'Key {token} is not available on this system.') from exc
        return result

    def our_window_active(self):
        if sys.platform.startswith('linux'):
            return self.root.focus_displayof() is not None
        user32 = ctypes.windll.user32
        user32.GetForegroundWindow.restype = wintypes.HWND
        user32.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
        user32.GetWindowThreadProcessId.restype = wintypes.DWORD
        hwnd = user32.GetForegroundWindow()
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        return pid.value == os.getpid()

    def execute(self, macro):
        if macro['kind'] == 'Text':
            self.keyboard.type(macro['value'])
        elif macro['kind'] == 'Shortcut':
            pressed = []
            try:
                for key in self.resolve(macro['value']):
                    self.keyboard.press(key)
                    pressed.append(key)
            finally:
                for key in reversed(pressed):
                    try:
                        self.keyboard.release(key)
                    except Exception:
                        pass

    def poll(self):
        for _ in range(100):
            try:
                event, data = self.events.get_nowait()
            except queue.Empty:
                break
            if event == 'status':
                text, self.connected = data
                self.status_text.set(text)
                self.dot.configure(fg='#17834c' if self.connected else '#b87919')
            elif event == 'button':
                key, when, version = data
                if version != self.worker.current()[1] or time.monotonic() - when > 0.6:
                    continue
                indicator = self.rows[key][-1]
                self.last_button[key] = when
                indicator.configure(bg='#2459c4', fg='white')
                self.root.after(260, lambda k=key, w=when: self.clear_indicator(k, w))
                macro = self.config['macros'][key]
                if self.paused.get() or self.our_window_active():
                    self.footer.set(f'Button {BUTTONS.index(key)+1} detected (macro not sent).')
                else:
                    try:
                        self.execute(macro)
                        self.footer.set(f'Button {BUTTONS.index(key)+1}: {macro["kind"]} executed.' if macro['kind'] != 'Disabled' else f'Button {BUTTONS.index(key)+1} is disabled.')
                    except Exception as exc:
                        self.footer.set(f'Macro failed: {exc}')
        self.root.after(30, self.poll)

    def clear_indicator(self, key, when):
        if self.last_button.get(key) == when:
            self.rows[key][-1].configure(bg='#e8eef8', fg='#24446d')

    def close(self):
        self.worker.stop_event.set()
        if sys.platform.startswith('linux'):
            self.keyboard.close()
        self.root.destroy()


def main():
    root = tk.Tk()
    root.withdraw()
    if sys.platform != 'win32' and not sys.platform.startswith('linux'):
        messagebox.showerror('MacroPad', 'This desktop app is built for Windows 10/11.', parent=root)
        root.destroy()
        return
    try:
        import serial
        from serial.tools import list_ports
        if sys.platform.startswith('linux'):
            from linux_keyboard import LinuxKeyboard
            MacroPadApp(root, serial, list_ports, LinuxKeyboard(), None, None)
        else:
            from pynput.keyboard import Controller, Key, KeyCode
            MacroPadApp(root, serial, list_ports, Controller(), Key, KeyCode)
    except Exception as exc:
        messagebox.showerror('MacroPad startup failed', f'{exc}\n\nCheck dependencies and USB/uinput permissions (see README).' if sys.platform.startswith('linux') else f'{exc}\n\nRun Start MacroPad.cmd to check dependencies.', parent=root)
        root.destroy()
        return
    root.deiconify()
    root.mainloop()


if __name__ == '__main__':
    main()
