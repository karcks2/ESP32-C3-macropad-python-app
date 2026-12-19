# MacroPad

Nelja füüsilise nupuga USB-macropad. Vali rakenduses ise, mida iga nupp teeb: klahvikombinatsioon, tekst, helitugevus või muusika juhtimine.

## Kiire alustamine (Windows 10 / 11)

### Kui said ZIP-faili või kloonisid repositooriumi

1. Paki ZIP täielikult lahti (Extract all). Kui kloonisid repositooriumi, ava kloonitud kaust.
2. Ühenda MacroPad USB-andmekaabliga arvutiga.
3. Tee topeltklõps failil **Start MacroPad.cmd**.
4. Esimesel käivitusel võib programm küsida luba Pythoni paigaldamiseks WinGeti kaudu. Kinnita, kui soovid jätkata. Vajalikud teegid paigaldatakse automaatselt eraldi kasutajapõhisesse keskkonda. Esimesel seadistamisel on vaja internetti.
5. Rakendus avaneb automaatselt. Oota, kuni ühenduse olek on **Connected / COM...**.

Järgmistel kordadel piisab sama käivitusfaili avamisest. Arduino IDE-d ega VS Code'i pole vaja.

Kui WinGet puudub või Pythoni paigaldus ei õnnestu, paigalda Python 3.13 aadressilt https://www.python.org/downloads/windows/ (Tcl/Tk ja pip peavad olema kaasas) ning käivita fail uuesti.

### Kui said MacroPad.exe faili

Ühenda MacroPad ja ava **MacroPad.exe**. Pythonit ega sõltuvusi eraldi paigaldama ei pea. EXE on võimalik ehitada allpool oleva juhendi järgi; lähtekoodi ZIP ei sisalda juba kompileeritud EXE-faili. Ise ehitatud allkirjastamata rakendus võib Windowsis kuvada tundmatu avaldaja hoiatuse. Käivita ainult usaldusväärsest allikast saadud tarkvara.

## Nuppude seadistamine

- **Shortcut:** sisesta klahvikombinatsioon, näiteks `Ctrl+C`, `Ctrl+Shift+S`, `Alt+Tab`, `F5` või `Win+D`.
- **Text:** sisesta tekst, mida nupp peab kirjutama (kuni 500 tähemärki).
- **Disabled:** lülita nupp välja.
- **Presets:** vali valmis funktsioon, näiteks Copy, Paste, Mute või Play / pause.

Vajuta **Save macros**, et muudatused rakendada ja salvestada. Seaded jäävad alles ka pärast rakenduse sulgemist. **Reset defaults** taastab redaktoris algse konfiguratsiooni; seejärel vajuta Save macros.

| Nupp | GPIO | Vaikimisi |
| --- | --- | --- |
| 1 | 8 | a |
| 2 | 10 | b |
| 3 | 4 | c |
| 4 | 2 | d |

Nupu indikaator vilgub füüsilise nupuvajutuse korral. Kui MacroPadi enda aken on aktiivne, kuvatakse nupuvajutus, kuid klahvikombinatsiooni ei saadeta. Testimiseks ava Notepad või muu tavaline rakendus, klõpsa selle aknas ja vajuta füüsilisi nuppe.

## Igapäevane kasutamine

Hoia rakendus avatuna või minimeerituna. **Pause macros** peatab klahvivajutuste saatmise, kuid jätab ühenduse tööle. USB eemaldamisel proovib rakendus automaatselt uuesti ühenduda. Akna sulgemine peatab rakenduse. Programm ei käivitu koos Windowsiga automaatselt.

## Kui midagi ei tööta

- **Waiting for MacroPad:** kontrolli USB-andmekaablit ja proovi teist USB-porti.
- **Multiple ESP32 devices:** vali õige COM-port rakenduse Port-menüüst. Auto valib üksiku seadme VID/PID 303A:1001 järgi; sama identifikaatoriga teisi ESP32 seadmeid ei eristata automaatselt.
- **USB unavailable / Access denied:** sulge Arduino Serial Monitor ja muud MacroPadi koopiad.
- **Connected, aga nupp ei vilgu:** seadmel peab olema tähtede saatmise firmware, mitte GPIO testprogramm. Kontrolli juhtmestikku ja firmware'i.
- **Nupp vilgub, aga midagi ei juhtu:** lülita Pause macros välja, salvesta seaded ja testi teises aktiivses aknas. Windows võib blokeerida sisendi kõrgemate õigustega rakendustesse.
- **Mõni klahvikombinatsioon ei tööta:** sihtrakendus või klaviatuuripaigutus võib mõjutada tulemust.

## Arendajale: ühe EXE-faili tegemine

Windowsis käivita esmalt `Start MacroPad.cmd` ja seejärel `Build EXE.cmd`. Valmis fail on `dist/MacroPad.exe`.

GitHubis: laadi kogu projekti sisu repositooriumi (ka peidetud `.github` kaust), ava **Actions > Build Windows app > Run workflow** või tee push main/master harusse. Pärast edukat build'i laadi selle run'i Artifacts jaotisest alla `MacroPad-Windows`. Paki artifact lahti ja jaga EXE-faili. Workflow ei loo automaatselt GitHub Release'i. Soovi korral lisa EXE käsitsi Releases jaotisse.

PyInstaller peab Windowsi EXE koostamiseks töötama Windowsis. Lähtekood on Python/Tkinter, pyserial ja pynput.

## Firmware

`firmware/firmware.ino` on ESP32-C3 jaoks. Arduino IDE seaded: DFRobot Beetle ESP32-C3 (või vastav tegelik plaat), USB CDC On Boot = Enabled, 115200 baud. GPIO 2, 4, 10 ja 8 on sisemise pull-up'iga ühendatud nuppudega GND-sse. Firmware saadab ühe rea (`a`, `b`, `c` või `d`) iga vajutuse kohta. GPIO2 ja GPIO8 on strapping-pinid; ära hoia neid nuppe all seadme käivitamisel.

Seaded: `%LOCALAPPDATA%\MacroPad\settings.json`. Lähtekoodi käivitusfail kasutab eraldi keskkonda `%LOCALAPPDATA%\MacroPad\venv`. Rakendus ei vaja tööks kontot, WiFit, Bluetoothi ega võrguühendust pärast seadistamist. Klaviatuurisisendit ei salvestata; rakendus loeb ainult USB Seriali nupukäske.

## Testid

`python -m unittest discover -s tests -v` kontrollib konfiguratsiooni, klahvikombinatsioonide valideerimist, Serial-protokolli ja pordivalikut. Füüsilise seadmega Windowsi testi tuleb teha eraldi.
