# Task Manager

## Run from source

Install the Python dependencies and start the desktop app:

```sh
python3 -m pip install -r requirements.txt
python3 app.py
```

The app requires Tk 8.6 or newer. Check the Tk version used by Python with
`python3 -c 'import tkinter; print(tkinter.TkVersion)'`. Apple's Command Line
Tools Python 3.9 uses Tk 8.5, which does not render this app correctly; install
the current macOS Python from python.org and use that interpreter for both
installation and launch.

## Build a macOS app

On macOS, use a Python with Tk 8.6 or newer to install the dependencies and
build the standalone app bundle:

```sh
python3 -m pip install -r requirements.txt
python3 -m PyInstaller --clean TaskManager.spec
```

The bundle is written to `dist/Task Manager.app`. Its Finder and Dock icon uses
`assets/task-manager.icns`; the running Tk window loads
`assets/task-manager.gif` relative to `app.py`. The SVG is the editable artwork
source, and the GIF is used because older Tk builds may not support PNG images
in `PhotoImage`.

After building, drag `dist/Task Manager.app` to the Desktop (or Applications)
to launch it with a double-click in Finder. Tasks are saved in the current
user's application data folder, so launching from Finder does not depend on the
working directory.

Tasks are saved with their list date. Use the date field or previous/next
buttons to review lists from other days; existing tasks are assigned to the
current date when the database is upgraded.

The macOS bundle must be built on macOS. Tk window icons are platform/window
manager dependent; the `.icns` bundle icon is the macOS application icon and
does not guarantee a separate icon in every window title bar. The build targets
the current Mac architecture and does not configure Developer ID signing or
notarization; distributing it broadly may require both.
