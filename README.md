# VXP Signer

**Sign MediaTek MRE `.vxp` apps for Nokia Series 30+ phones — offline, from a friendly desktop GUI.**

![VXP Signer](vxpsigner.png)

---

## What is this?

Nokia Series 30+ phones (Nokia 216, 105, 3310 (2017), ...) don't run Java ME and they don't run KaiOS.
They run **MediaTek MRE** (MAUI Runtime Environment) apps: native ARM programs packed into `.vxp` files.

The phone **refuses to launch a `.vxp` unless it is signed with the IMSI of the SIM card that is
currently in the phone**. The "signature" isn't crypto — it's just a tag table at the end of the file:

- tag `0x12` must contain `"9" + IMSI` (ASCII)
- tag `0x02` (app id) is set to `0xFFFFFFFF`

Online signing tools exist, but they ask you to **upload your IMSI** to someone else's server.
Your IMSI identifies your SIM card. You shouldn't have to hand it over to sign an app on your own phone.

**VXP Signer does the whole thing locally on your machine.** No network, no accounts, no telemetry.

> This project is a GUI version of the offline signer concept from
> [mduomarco-sketch/nokia216-new-life](https://github.com/mduomarco-sketch/nokia216-new-life)
> (`tools/vxpsign.py`) — a wonderful repo about giving a Nokia 216 a new life with homebrew apps,
> an HTTPS browser, a launcher and more. Go check it out if you want to actually *build* MRE apps.
> Big thanks for the reverse-engineering work that made tools like this possible.

## Features

- 🖱️ **Drag & drop** a `.vxp` anywhere in the window (with `tkinterdnd2` installed)
- 🔢 **Live IMSI validation** — the input border turns green when you've typed 14–15 digits
- 📂 **Auto output path** — suggests `app_signed.vxp` next to the original
- 🛡️ **Fully offline** — your IMSI never leaves your computer
- ⚠️ **Overwrite protection** — asks before replacing the original file
- 📦 **Single-file `.exe` build** — no Python required on the target machine

## Requirements

- **Python 3.10+** (only if you run from source)
- Tkinter (bundled with standard Python installers on Windows)

Optional:

```
pip install tkinterdnd2   # enables drag & drop
```

Without it, the app still works — you just use the **Browse…** buttons.

## Usage

### Run from source

```
python vxpsigner_gui.py
```

1. **Application (.vxp)** — browse to (or drag in) the `.vxp` you want to sign.
2. **IMSI (14–15 digits)** — enter the IMSI of the SIM currently in the phone.
3. **Save signed app as** — pick the output path (pre-filled automatically).
4. Click **SIGN & SAVE**.
5. Copy the signed file to the phone's memory card (e.g. `D:\Apps\`) and open it from
   *File manager → Memory card → Apps*.

### Build a standalone exe

```
build.bat
```

This installs `pyinstaller` + `tkinterdnd2` and produces a single windowed
`dist\VXPSigner.exe` you can copy anywhere.

## Finding your IMSI

The Nokia doesn't show it anywhere. Easiest ways:

- Dial `*#06#` on some phones (shows IMEI, **not** IMSI — don't mix them up. For IMSI, You can try and dial this code: `*#*#4636#*#*` on Android);
- Put the SIM in an Android phone and read it over adb:
  `service call iphonesubinfo N` (the method number varies by Android version —
  the nokia216-new-life repo has a `tools/get_imsi.py` that tries a range and decodes the result);
- Some carriers/apps show it in the SIM toolkit or account pages.

It's the 15-digit number starting with your country code, e.g. `214011234567890`.

**Note:** if you swap SIM cards, you have to re-sign every app for the new IMSI.

## How signing works (for the curious)

```python
TAG_APPID = 0x02
TAG_IMSI  = 0x12

# the file ends with a 12-byte footer pointing at a tag table
offset = struct.unpack_from("<I", data, len(data) - 12)[0]

# walk the table: [tag:u32][length:u32][value...][tag:0 terminator]
#  - set tag 0x02 value to 0xFFFFFFFF
#  - replace tag 0x12 value with b"9" + imsi, fixing its length field
```

All edits are applied back-to-front so offsets stay valid, and the output is written to a new
file. The original `.vxp` is never modified unless you explicitly choose to overwrite it.

## Repository layout

```
vxp/
├── vxpsigner_gui.py   # the app (UI + signing logic, single file)
├── vxpsigner.png       # screenshot / logo used in this README
├── vxpsigner.ico       # app icon
├── build.bat           # one-click standalone exe build
├── LICENSE             # MIT
└── README.md
```

## Disclaimer

Use this to run **your own** homebrew/legally obtained `.vxp` apps on **your own** phone.
The tool only rewrites an app-id/IMSI tag table — it doesn't crack, unlock or modify any
phone firmware. Signing an app with your own IMSI is exactly what the phone expects the
original developer to do.

Not affiliated with Nokia or MediaTek.

## Credits & license

- Concept and reverse engineering of the MRE `.vxp` tag format:
  [mduomarco-sketch/nokia216-new-life](https://github.com/mduomarco-sketch/nokia216-new-life) (MIT)
- This project: MIT — see [LICENSE](LICENSE).
