# dotfile-sync

Keep your dotfiles in sync across multiple machines. Simple, no-frills backup and restore for your `~/.bashrc`, `~/.vimrc`, and all those other config files you've spent hours tweaking.

## Why?

Because I keep setting up new machines and always forget to copy over my carefully crafted shell aliases. Also, git-based solutions feel like overkill when I just want to backup and restore.

## Installation

```bash
# Clone or copy the script somewhere
git clone <repo> ~/bin/dotfile-sync

# Make it executable
chmod +x ~/bin/dotfile-sync/dotfile-sync.py

# Add to PATH (optional)
ln -s ~/bin/dotfile-sync/dotfile-sync.py ~/bin/dotfile-sync
```

## Usage

### First time setup

```bash
# Initialize the backup directory
dotfile-sync init

# This creates ~/.dotfile-sync/ as the backup location
```

### Backup your dotfiles

```bash
# Sync all dotfiles to backup
dotfile-sync sync

# Verbose mode to see what's happening
dotfile-sync sync --verbose
```

### Restore on a new machine

```bash
# Copy the backup directory from your old machine
# Then restore
dotfile-sync restore

# This will restore all backed-up files to your home directory
# Existing files get renamed to .old just in case

# Interactive mode - resolve conflicts one by one
dotfile-sync restore --interactive

# Shows diff between local and backup, lets you choose:
# - Keep local file
# - Restore from backup
# - Merge manually
# - Skip/restore all remaining
```

### Check status

```bash
# See what's changed since last sync
dotfile-sync status

# List all files in the backup manifest
dotfile-sync list
```

## Custom backup location

Don't want to use `~/.dotfile-sync/`? No problem:

```bash
dotfile-sync sync --backup-dir /mnt/backup/dotfiles
dotfile-sync restore --backup-dir /mnt/backup/dotfiles
```

## What gets synced?

Everything starting with a dot in your home directory, except:
- `.dotfile-sync` (the tool's own directory)
- `.cache`
- `.local`
- `.ssh` (you probably don't want to sync SSH keys)

Both files and directories are supported.

## How it works

1. Scans your home directory for dotfiles
2. Computes SHA256 hashes to detect changes
3. Copies changed files to the backup directory
4. Stores a manifest with hashes and timestamps
5. Restore reverses the process, keeping `.old` backups of overwritten files

## Files

```
dotfile-sync/
├── dotfile-sync.py    # Main script
├── README.md          # This file
└── requirements.txt   # Dependencies (none, actually)
```

## Notes

- No external dependencies, just Python 3 standard library
- Manifest is JSON so you can inspect it if needed
- Old files get `.old` suffix during restore (manual cleanup required)
- Use `--interactive` mode to resolve conflicts manually

## Todo

Maybe someday:
- Sync to remote storage (S3, etc.)
- Selective file sync

But for now, it does what I need.
