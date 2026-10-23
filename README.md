# DataInTheWild-Group-GlobalData

This is a private repository of Group GlobalData for our project in the Data in the Wild course at ITU.

## Data
Data is shared in the data/ folder on the [drive](https://drive.google.com/drive/folders/1d2T2BTw8uGvmJZvqEHwoZiIE6eDzkXXO?usp=drive_link). To use it, download a copy of the folder into your local clone of this repository.

## Setting up packages
Let's use Python version 3.11, to make sure code runs the same for everyone.

### Windows

Install the Windows requirements file:

```bash
python -m pip install -r requirements.txt
```

### Intel macOS

On Intel macOS, install the platform lock file:

```bash
python -m pip install -r requirements/macos-intel.txt
```

See [`docs/dependency-management.md`](docs/dependency-management.md) for the
platform compatibility notes and dependency update workflow.

## Documentation

- [`docs/codebase-guide.md`](docs/codebase-guide.md) explains the current data
  pipeline, scripts, notebooks, metrics, file formats, and limitations.
- [`docs/dependency-management.md`](docs/dependency-management.md) explains the
  platform-specific Python environments and lock files.

