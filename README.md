# 🎮 Layover — Mac Arcade Overlay App

A floating game overlay for Mac. Press **⌘+G** anywhere to show/hide it.  
Games pause when hidden and resume when you come back.

---

## Games Included
- 🐍 **Snake** — arrow keys to move
- 🧱 **Tetris** — arrows + space to hard drop
- 🏓 **Breakout** — move mouse to control paddle

## Setup (one-time)

```bash
# 1. Install dependencies
pip3 install pynput

# 2. Run the app
python3 layover.py
```

> **Note:** On macOS, you'll need to grant **Accessibility** permissions the first time  
> so the global hotkey (⌘+G) can work system-wide.  
> Go to: **System Settings → Privacy & Security → Accessibility** → add Terminal (or your Python).

---

## Controls
| Key | Action |
|-----|--------|
| **⌘+G** | Show / Hide the overlay |
| **Arrow keys** | Move (Snake, Tetris) |
| **Space** | Hard drop (Tetris) |
| **R** | Restart current game |
| **Mouse** | Control paddle (Breakout) |

---

## Progress
High scores are saved automatically to `~/.layover_progress.json`.

---

## Auto-launch on Login (optional)

To have Layover start automatically when you log in:

```bash
# Create a launch agent plist
mkdir -p ~/Library/LaunchAgents
cat > ~/Library/LaunchAgents/com.layover.app.plist << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>com.layover.app</string>
  <key>ProgramArguments</key>
  <array>
    <string>/usr/bin/python3</string>
    <string>PATH_TO/layover.py</string>
  </array>
  <key>RunAtLoad</key>
  <true/>
</dict>
</plist>
EOF

# Replace PATH_TO with the actual path, then load it:
launchctl load ~/Library/LaunchAgents/com.layover.app.plist
```
