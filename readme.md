# Bi-Directional File Sync

A dependency-free Python command-line tool that synchronizes files between two directories. It runs on Windows, Linux, and macOS and can be used with local folders, mounted drives, and network shares.

## Requirements

- Python 3.6 or newer
- No third-party packages

## Usage

Run the script from a terminal. Quote paths that contain spaces.

Linux and macOS:

```bash
python3 synch_files.py --src "$HOME/Documents/source" --dst "/Volumes/backup/destination"
```

Windows PowerShell:

```powershell
py synch_files.py --src "C:\Users\me\Documents\source" --dst "\\server\shared\destination"
```

By default, the script copies new or newer files in both directions. It does not propagate deletions in this mode.

### One-way sync

Choose which directory is authoritative with `--reference`:

```bash
python3 synch_files.py --src "/path/to/source" --dst "/path/to/destination" --reference source
python3 synch_files.py --src "/path/to/source" --dst "/path/to/destination" --reference destination
```

Files are copied from the reference directory to the other directory if they are missing or have an older modification time.

### Mirror mode

Mirror mode additionally deletes files and directories from the target when they are absent from the reference. It requires `--reference`; the source is never treated as the target when `--reference destination` is selected.

```bash
python3 synch_files.py --src "/path/to/source" --dst "/path/to/destination" --reference source --mirror
```

**Warning:** mirror deletions are permanent. Preview them first with `--dry-run`:

```bash
python3 synch_files.py --src "/path/to/source" --dst "/path/to/destination" --reference source --mirror --dry-run
```

The same options work with `py synch_files.py` in PowerShell.

## Options

| Option | Description |
| --- | --- |
| `--src` | First directory to sync; required |
| `--dst` | Second directory to sync; required |
| `-r`, `--reference` | Optional one-way direction: `source` or `destination` |
| `--mirror` | Delete target entries absent from the reference; requires `--reference` |
| `--dry-run` | Log planned copies and deletions without changing files |

## File handling and logging

- Files ending in `.Rhistory`, `.tmp`, or `.lock` are skipped during copying.
- Newer modification times determine which copy is used; equal timestamps do not trigger a copy.
- The log file `sync_log.txt` is written beside the script and replaced on each run.
- Missing or invalid source/destination directories and invalid option combinations are reported as command-line errors.

## Scheduling

The script can be run by any platform's scheduler. Use the full path to the Python interpreter, script, and directories in scheduled tasks:

- **Linux:** schedule a command with `cron` or a `systemd` timer.
- **macOS:** use a `launchd` LaunchAgent.
- **Windows:** use Task Scheduler with `py` (or the full path to `python.exe`) and the script arguments.

Ensure the scheduled process runs as a user with access to both directories. For network shares, make sure they are mounted or otherwise accessible in that user's session before starting the sync.

## Tests

Run the standard-library test suite from the repository root:

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT; see [LICENSE](LICENSE).
