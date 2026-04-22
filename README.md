<div align="center">

# 👻 VSCode Ghost

**Completely erase VSCode extension tracking — even after uninstallation**

[![Python 3.6+](https://img.shields.io/badge/python-3.6%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg)](#)
[![Tests](https://img.shields.io/badge/tests-9%20passing-brightgreen.svg)](#)

[Features](#-features) · [Quick Start](#-quick-start) · [CLI Usage](#-cli-usage) · [GUI](#-graphical-interface) · [How It Works](#-how-it-works) · [Contributing](#-contributing)

</div>

---

## 🎯 Why This Tool?

VSCode extensions leave behind **hidden tracking data** even after you uninstall them — machine IDs, license tokens, activation records, and telemetry keys buried in SQLite databases, JSON files, and platform-specific storage. This tool finds and **wipes all of it**.

| Without `vscode-ext-wipe`                      | With `vscode-ext-wipe`                          |
| ---------------------------------------------- | ----------------------------------------------- |
| Extensions track you via persistent machine ID | Machine ID regenerated — you're a "new" machine |
| Trial/license data survives reinstall          | All license/activation data destroyed           |
| Storage DB keeps extension keys                | SQLite entries wiped clean                      |
| Registry/plist/dconf residue lingers           | Platform-specific traces removed                |

---

## ✨ Features

- 🔄 **Machine ID Reset** — Generate a fresh UUID so VSCode looks like a new install
- 🧼 **Extension Data Wiping** — Remove all storage, state, and tracking data per-extension
- 🔍 **Trial Detection** — Heuristic scanner finds trial/subscription extensions by file patterns
- 💥 **Enhanced Trial Cleaning** — Deep-clean license keys, auth tokens, and cached credentials
- 💾 **Backup & Restore** — Automatic backups before any destructive operation
- 🖥️ **Dual Interface** — Full-featured CLI (Click) and GUI (tkinter)
- 🌍 **Cross-Platform** — Windows, macOS, and Linux with platform-specific cleaners
- 🛡️ **Safe by Default** — Backups enabled by default; confirmation prompts for bulk operations

---

## 🚀 Quick Start

```bash
# Clone the repository
git clone https://github.com/rahulmasal/vscode-ghost.git
cd vscode-ghost

# Install dependencies
pip install -r requirements.txt

# Run the GUI
python run_gui.py

# Or use the CLI
python run_cli.py info
```

---

## ⌨️ CLI Usage

```bash
# Show VSCode installation info
python run_cli.py info

# Reset machine ID
python run_cli.py reset-machine-id

# List installed extensions
python run_cli.py list-extensions

# List extensions with stored data
python run_cli.py list-extension-data

# Reset a specific extension's data
python run_cli.py reset-extension <extension-id>

# Reset all extension data
python run_cli.py reset-all-extensions

# Detect trial/subscription extensions
python run_cli.py list-trial-extensions

# Deep-clean trial extensions (license keys, auth tokens, etc.)
python run_cli.py reset-trial-extensions

# Create a backup
python run_cli.py backup

# Restore from a backup
python run_cli.py restore <backup-id>

# Nuclear option — wipe ALL tracking data
python run_cli.py clean-all
```

### CLI Options

| Flag          | Description                                         |
| ------------- | --------------------------------------------------- |
| `--no-backup` | Skip automatic backup before destructive operations |
| `--force`     | Skip confirmation prompts                           |

---

## 🖼️ Graphical Interface

```bash
python run_gui.py
```

The GUI provides a tabbed interface with:

| Tab                  | Purpose                                                      |
| -------------------- | ------------------------------------------------------------ |
| **Info**             | Overview of VSCode installation, machine ID, extension count |
| **Machine ID**       | View and reset the machine ID                                |
| **Extensions**       | Select and reset individual or all extension data            |
| **Trial Extensions** | Scan, detect, and deep-clean trial extensions                |
| **Backup/Restore**   | Create backups and restore from them                         |
| **Clean All**        | One-click wipe of all tracking data                          |

---

## 🔬 How It Works

### Data Locations Cleaned

```
VSCode User Data/
├── machineId                          ← Reset to new UUID
├── User/
│   ├── globalStorage/
│   │   ├── state.vscdb                ← SQLite DB: extension keys wiped
│   │   ├── storage.json               ← Tracking entries removed
│   │   └── <extension-id>/            ← Entire directory removed
│   └── workspaceStorage/
│       └── */globalStorage/           ← Extension workspace data removed
└── extensions/                        ← Scanned for package.json metadata
```

### Platform-Specific Cleaning

| Platform    | Additional Cleaning                                                      |
| ----------- | ------------------------------------------------------------------------ |
| **Windows** | Registry entries (`HKCU\...\Uninstall`), `AppData\Local` machineId files |
| **macOS**   | Plist files (`com.microsoft.VSCode.plist`), Application Support cache    |
| **Linux**   | `~/.config/Code` machineId files, dconf settings (`/org/gnome/vscode/`)  |

### Trial Detection Heuristics

The scanner looks for:

- `package.json` with `"pricing": "Trial"`
- Files with names containing: `license`, `trial`, `subscription`, `auth`, `token`, `activation`, `key`, `premium`, `pro`
- JSON file content matching trial-related keywords
- State database keys containing extension ID + trial indicators

---

## 📁 Project Structure

```
vscode-ext-wipe/
├── run_cli.py              # CLI entry point
├── run_gui.py              # GUI entry point
├── icon.py                 # Icon generator
├── setup.py                # Package setup
├── requirements.txt        # Dependencies
├── src/
│   ├── __init__.py         # Package version
│   ├── __main__.py         # python -m src entry
│   ├── core/
│   │   ├── utils.py        # Path resolution, backups, extension listing
│   │   ├── machine_id.py   # Machine ID read/reset/restore
│   │   ├── extension_data.py # Extension data reset, trial detection
│   │   └── storage_cleaner.py # Global storage & state DB cleaning
│   ├── platforms/
│   │   ├── windows.py      # Registry & AppData cleaning
│   │   ├── macos.py        # Plist & Application Support cleaning
│   │   └── linux.py        # Config & dconf cleaning
│   └── ui/
│       ├── cli.py          # Click-based CLI
│       └── gui.py          # tkinter-based GUI
└── tests/
    └── test_utils.py       # Unit tests
```

---

## 🧪 Running Tests

```bash
python -m pytest tests/ -v
```

---

## ⚠️ Disclaimer

This tool is intended for **legitimate purposes** only — resetting your own VSCode configuration, resolving extension issues, or removing unwanted tracking data. Using it to circumvent software licenses or subscriptions may violate the terms of service of extension publishers. Use responsibly.

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

---

<div align="center">

**If this tool helped you, consider giving it a ⭐!**

</div>
