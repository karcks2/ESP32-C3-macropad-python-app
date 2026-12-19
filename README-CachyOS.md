# MacroPad - CachyOS test version

1. Extract the archive and open a terminal in the extracted folder.
2. Install dependencies: `sudo pacman -S --needed tk python-pyserial python-evdev acl`
3. Connect the MacroPad and close Arduino Serial Monitor and any old MacroPad process.
4. Load the virtual input module: `sudo modprobe uinput`
5. If necessary, grant your current user temporary access to the devices:
   `sudo setfacl -m "u:$USER:rw" /dev/uinput /dev/ttyACM0`
   Adjust the serial port if it differs. These permissions may be lost after unplugging or restarting.
6. Run `python macropad.py` as your normal user. Do not run the GUI with sudo.
7. Select Auto or /dev/ttyACM0, configure macros, click Save macros and test in a different focused app.

The existing ESP32 firmware is unchanged. The Linux backend uses evdev/uinput rather than pynput, so it does not depend on X11 keyboard injection. Tkinter needs a graphical desktop with X11 or XWayland. The Linux text feature supports ASCII keys using US keyboard layout positions; other layouts may produce different text. Unicode text is not supported by this test backend. Settings are saved in ~/.config/MacroPad/settings.json by default. Windows launch files remain available. This archive was syntax-checked and all 12 unit tests passed; the actual Linux GUI, physical USB device and virtual keyboard were not tested on CachyOS.
