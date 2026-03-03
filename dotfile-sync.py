#!/usr/bin/env python3
"""
dotfile-sync: Sync your dotfiles across machines
"""

import os
import sys
import shutil
import hashlib
import json
from pathlib import Path
from datetime import datetime


DEFAULT_CONFIG_FILE = Path.home() / ".dotfile-sync" / "config.json"
DEFAULT_BACKUP_DIR = Path.home() / ".dotfile-sync" / "backup"


def get_dotfiles():
    """Find all dotfiles in the home directory."""
    home = Path.home()
    dotfiles = []
    
    for item in home.iterdir():
        if item.name.startswith(".") and item.is_file():
            dotfiles.append(item)
        elif item.name.startswith(".") and item.is_dir():
            if item.name not in [".dotfile-sync", ".cache", ".local", ".ssh"]:
                dotfiles.append(item)
    
    return dotfiles


def compute_file_hash(filepath):
    """Compute SHA256 hash of a file."""
    hasher = hashlib.sha256()
    try:
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                hasher.update(chunk)
        return hasher.hexdigest()
    except (IOError, OSError):
        return None


def load_config():
    """Load configuration from config file."""
    if not DEFAULT_CONFIG_FILE.exists():
        return {"backup_dir": str(DEFAULT_BACKUP_DIR), "files": []}
    
    try:
        with open(DEFAULT_CONFIG_FILE, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {"backup_dir": str(DEFAULT_BACKUP_DIR), "files": []}


def save_config(config):
    """Save configuration to config file."""
    DEFAULT_CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(DEFAULT_CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)


def init_backup_dir(backup_dir):
    """Initialize the backup directory structure."""
    backup_path = Path(backup_dir)
    backup_path.mkdir(parents=True, exist_ok=True)
    
    manifest_file = backup_path / "manifest.json"
    if not manifest_file.exists():
        manifest = {
            "created": datetime.now().isoformat(),
            "files": {}
        }
        with open(manifest_file, "w") as f:
            json.dump(manifest, f, indent=2)
    
    return manifest_file


def load_manifest(backup_dir):
    """Load the backup manifest."""
    manifest_file = Path(backup_dir) / "manifest.json"
    if not manifest_file.exists():
        return {"created": datetime.now().isoformat(), "files": {}}
    
    try:
        with open(manifest_file, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {"created": datetime.now().isoformat(), "files": {}}


def save_manifest(backup_dir, manifest):
    """Save the backup manifest."""
    manifest_file = Path(backup_dir) / "manifest.json"
    with open(manifest_file, "w") as f:
        json.dump(manifest, f, indent=2)


def sync_to_backup(backup_dir, verbose=False):
    """Sync all dotfiles to the backup directory."""
    init_backup_dir(backup_dir)
    manifest = load_manifest(backup_dir)
    dotfiles = get_dotfiles()
    
    backed_up = 0
    skipped = 0
    
    for dotfile in dotfiles:
        rel_path = dotfile.relative_to(Path.home())
        backup_path = Path(backup_dir) / rel_path
        current_hash = compute_file_hash(dotfile)
        
        if current_hash is None:
            if verbose:
                print(f"  [SKIP] {dotfile.name} (cannot read)")
            skipped += 1
            continue
        
        existing_hash = manifest["files"].get(str(rel_path), {}).get("hash")
        
        if existing_hash == current_hash:
            if verbose:
                print(f"  [UNCHANGED] {dotfile.name}")
            skipped += 1
            continue
        
        backup_path.parent.mkdir(parents=True, exist_ok=True)
        
        if dotfile.is_file():
            shutil.copy2(dotfile, backup_path)
        elif dotfile.is_dir():
            if backup_path.exists():
                shutil.rmtree(backup_path)
            shutil.copytree(dotfile, backup_path)
        
        manifest["files"][str(rel_path)] = {
            "hash": current_hash,
            "backed_up": datetime.now().isoformat(),
            "type": "file" if dotfile.is_file() else "directory"
        }
        
        if verbose:
            print(f"  [BACKUP] {dotfile.name}")
        backed_up += 1
    
    manifest["last_sync"] = datetime.now().isoformat()
    save_manifest(backup_dir, manifest)
    
    return backed_up, skipped


def restore_from_backup(backup_dir, verbose=False):
    """Restore dotfiles from the backup directory."""
    backup_path = Path(backup_dir)
    
    if not backup_path.exists():
        print(f"Error: Backup directory does not exist: {backup_dir}")
        return 0, 0
    
    manifest = load_manifest(backup_dir)
    restored = 0
    skipped = 0
    
    for rel_path, info in manifest["files"].items():
        source = backup_path / rel_path
        dest = Path.home() / rel_path
        
        if not source.exists():
            if verbose:
                print(f"  [MISSING] {rel_path}")
            skipped += 1
            continue
        
        current_hash = compute_file_hash(dest) if dest.exists() else None
        backup_hash = info.get("hash")
        
        if current_hash == backup_hash:
            if verbose:
                print(f"  [UNCHANGED] {rel_path}")
            skipped += 1
            continue
        
        if dest.exists():
            backup_old = dest.with_suffix(dest.suffix + ".old")
            if dest.is_file():
                shutil.copy2(dest, backup_old)
            elif dest.is_dir():
                if backup_old.exists():
                    shutil.rmtree(backup_old)
                shutil.copytree(dest, backup_old)
            if verbose:
                print(f"  [RESTORED] {rel_path} (old saved as {backup_old.name})")
        else:
            if verbose:
                print(f"  [RESTORED] {rel_path}")
        
        dest.parent.mkdir(parents=True, exist_ok=True)
        
        if source.is_file():
            shutil.copy2(source, dest)
        elif source.is_dir():
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(source, dest)
        
        restored += 1
    
    return restored, skipped


def show_status(backup_dir, verbose=False):
    """Show sync status."""
    backup_path = Path(backup_dir)
    
    if not backup_path.exists():
        print("No backup directory found. Run 'init' first.")
        return
    
    manifest = load_manifest(backup_dir)
    dotfiles = get_dotfiles()
    
    print(f"Backup directory: {backup_dir}")
    print(f"Last sync: {manifest.get('last_sync', 'Never')}")
    print(f"Files in manifest: {len(manifest.get('files', {}))}")
    print()
    
    changes = 0
    for dotfile in dotfiles:
        rel_path = dotfile.relative_to(Path.home())
        current_hash = compute_file_hash(dotfile)
        manifest_hash = manifest["files"].get(str(rel_path), {}).get("hash")
        
        if current_hash != manifest_hash:
            status = "MODIFIED" if manifest_hash else "NEW"
            print(f"  [{status}] {dotfile.name}")
            changes += 1
        elif verbose:
            print(f"  [OK] {dotfile.name}")
    
    if changes == 0:
        print("All files are in sync.")
    else:
        print(f"\n{changes} file(s) have changes.")


def list_files(backup_dir):
    """List all files in the backup manifest."""
    manifest = load_manifest(backup_dir)
    
    if not manifest.get("files"):
        print("No files in backup manifest.")
        return
    
    print(f"Files in backup ({len(manifest['files'])} total):")
    for rel_path, info in sorted(manifest["files"].items()):
        file_type = info.get("type", "file")
        backed_up = info.get("backed_up", "Unknown")
        print(f"  {rel_path} ({file_type}) - {backed_up}")


def main():
    if len(sys.argv) < 2:
        print("Usage: dotfile-sync <command> [options]")
        print()
        print("Commands:")
        print("  init              Initialize backup directory")
        print("  sync              Sync dotfiles to backup")
        print("  restore           Restore dotfiles from backup")
        print("  status            Show sync status")
        print("  list              List files in backup")
        print()
        print("Options:")
        print("  --backup-dir DIR  Use custom backup directory")
        print("  --verbose, -v     Show verbose output")
        sys.exit(1)
    
    command = sys.argv[1]
    backup_dir = DEFAULT_BACKUP_DIR
    verbose = False
    
    args = sys.argv[2:]
    i = 0
    while i < len(args):
        if args[i] == "--backup-dir" and i + 1 < len(args):
            backup_dir = args[i + 1]
            i += 2
        elif args[i] in ("--verbose", "-v"):
            verbose = True
            i += 1
        else:
            i += 1
    
    if command == "init":
        init_backup_dir(backup_dir)
        print(f"Initialized backup directory: {backup_dir}")
    
    elif command == "sync":
        print("Syncing dotfiles to backup...")
        backed_up, skipped = sync_to_backup(backup_dir, verbose)
        print(f"Done. {backed_up} backed up, {skipped} unchanged.")
    
    elif command == "restore":
        print("Restoring dotfiles from backup...")
        restored, skipped = restore_from_backup(backup_dir, verbose)
        print(f"Done. {restored} restored, {skipped} unchanged.")
    
    elif command == "status":
        show_status(backup_dir, verbose)
    
    elif command == "list":
        list_files(backup_dir)
    
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
