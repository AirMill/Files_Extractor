# Folder Flattening Tool

A lightweight Windows desktop application written in Python that recursively extracts files from nested folders into a single destination folder.

Instead of manually navigating through a complicated folder structure, Folder Flattening Tool scans all subdirectories and copies individual files into one flat folder.

## Features

- **Recursive folder scanning** – Finds files in all nested subdirectories.
- **Folder flattening** – Copies all discovered files into a single destination folder.
- **Duplicate detection** – Detects existing filenames before copying.
- **Flexible duplicate handling** – Choose between:
  - Replace – Overwrite the existing destination file.
  - Keep Both – Preserve both files by automatically renaming the incoming file.
  - Skip – Ignore the incoming file.
- **Apply to all** – Apply a duplicate-handling decision to all remaining conflicts.
- **Progress indicator** – Displays copying progress and statistics.
- **Operation summary** – Reports copied, replaced, skipped and failed files.
- **Source protection** – Original files are copied, never moved or deleted.
- **Lightweight GUI** – Built with Python's built-in Tkinter library.

## Example

### Source folder

```text
My_Files/
├── Cars/
│   ├── BMW/
│   │   ├── photo1.jpg
│   │   └── specifications.pdf
│   └── Audi/
│       └── photo2.jpg
├── Documents/
│   └── Reports/
│       └── report.docx
└── Random/
    └── notes.txt
```

### Destination folder

```text
All_Files/
├── photo1.jpg
├── specifications.pdf
├── photo2.jpg
├── report.docx
└── notes.txt
```

All files are collected into one folder, regardless of their original directory depth.

## Requirements

- Windows 10 or Windows 11
- Python 3.x (if running from source)
- Tkinter (included with most standard Python installations)

No additional Python packages are required to run the application from source.

## Installation and Usage

### Option 1: Run from Python

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/folder-flattening-tool.git
```

Navigate to the project folder:

```bash
cd folder-flattening-tool
```

Run the application:

```bash
python folder_flattening_tool.py
```

### Option 2: Run the Windows executable

Download the latest `.exe` from the GitHub Releases section and run it.

No Python installation is required when using the packaged executable.

## Building the Executable

The application can be packaged using [Auto PY to EXE](https://github.com/brentvollebregt/auto-py-to-exe).

Recommended settings:

- Onefile: One File
- Console Window: Window Based (hide the console)
- Additional Files: None

Click **Convert .py to .exe** to generate the executable.

## Safety

- Source files are never moved or deleted.
- The destination folder cannot be inside the source folder.
- Existing destination files are not silently overwritten.
- Duplicate conflicts require an explicit choice or a previously selected bulk action.

Always test the application with sample folders before processing important data.

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

## Contributions

Suggestions, bug reports and improvements are welcome. Feel free to open an issue or submit a pull request.