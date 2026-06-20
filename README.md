# Linux Clipboard Manager

A beautifully designed, fully-featured, and lightweight clipboard manager built for Linux (Mint/Ubuntu) using Python and PyQt6.

## ✨ Features

- **Text & Image Support**: Automatically tracks copied text and images from anywhere in the OS.
- **Search History**: Instantly search through your copied history with a sleek search bar.
- **Pin Items**: Pin frequently used snippets or images (★) so they are never deleted.
- **Auto-Paste**: Clicking an item automatically copies it to your active clipboard and simulates a `Ctrl+V` paste action.
- **Draggable UI**: Frameless, elegant dark theme that can be dragged around the screen freely by clicking and holding the mouse.
- **Persistent Storage**: Uses a local SQLite database to retain history even across system reboots.
- **Global Shortcut**: Opens instantly with `Windows + V` (Super + V) from anywhere.

## 🚀 Installation

1. Clone the repository:
```bash
git clone https://github.com/ali786-c/clipboardlinux.git
cd clipboardlinux
```

2. Set up the virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate
```

3. Install the system and python dependencies:
```bash
sudo apt update && sudo apt install -y python3-venv python3-pip libxcb-cursor0
pip install -r requirements.txt
```

4. Run the application:
```bash
./start.sh
```

## ⌨️ Usage

- Once running in the background, press **`Windows + V`** to open the clipboard manager.
- Click any item in the list to automatically paste it into your active window.
- Click the **★** icon to pin an item permanently so it isn't cleared when you exceed the 30-item history limit.
- Simply start typing when the window opens to search your history.

## 🛠️ Tech Stack

- **Python 3**
- **PyQt6** (GUI framework)
- **pynput** (Global keyboard listener)
- **SQLite** (Persistent database)
