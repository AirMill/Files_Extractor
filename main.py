import os
import shutil
import threading
import queue
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path


APP_TITLE = "Folder Flattening Tool"


class FlattenApp:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("720x520")
        self.root.minsize(620, 460)

        self.source_var = tk.StringVar()
        self.destination_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Choose a source and destination folder.")
        self.progress_var = tk.DoubleVar(value=0)

        self.events = queue.Queue()
        self.worker = None
        self.running = False
        self.duplicate_policy = None
        self.apply_policy_to_all = False
        self.duplicate_reply = None
        self.duplicate_condition = threading.Condition()

        self._build_ui()
        self.root.after(100, self._process_events)

    def _build_ui(self):
        outer = ttk.Frame(self.root, padding=18)
        outer.pack(fill="both", expand=True)

        title = ttk.Label(outer, text="Folder Flattening Tool", font=("Segoe UI", 18, "bold"))
        title.pack(anchor="w")
        subtitle = ttk.Label(
            outer,
            text="Copy every file from a folder tree into one destination folder.",
            foreground="#555"
        )
        subtitle.pack(anchor="w", pady=(2, 18))

        self._folder_row(outer, "Source folder", self.source_var, self.choose_source)
        self._folder_row(outer, "Destination folder", self.destination_var, self.choose_destination)

        options = ttk.LabelFrame(outer, text="Options", padding=12)
        options.pack(fill="x", pady=(12, 14))

        ttk.Label(
            options,
            text="All subfolders are searched recursively. Original files are never moved or deleted."
        ).pack(anchor="w")
        ttk.Label(
            options,
            text="Duplicate names: choose Replace, Keep Both, or Skip when a conflict is found."
        ).pack(anchor="w", pady=(5, 0))

        self.start_button = ttk.Button(
            outer, text="Extract all files", command=self.start
        )
        self.start_button.pack(anchor="w", pady=(0, 12))

        progress_frame = ttk.Frame(outer)
        progress_frame.pack(fill="x")
        self.progress = ttk.Progressbar(
            progress_frame, variable=self.progress_var, maximum=100, mode="determinate"
        )
        self.progress.pack(fill="x")
        self.status_label = ttk.Label(outer, textvariable=self.status_var, wraplength=670)
        self.status_label.pack(anchor="w", pady=(8, 8))

        self.log = tk.Text(outer, height=9, wrap="word", state="disabled", font=("Consolas", 9))
        self.log.pack(fill="both", expand=True)
        self._log("Ready.")

    def _folder_row(self, parent, label, variable, command):
        frame = ttk.Frame(parent)
        frame.pack(fill="x", pady=5)
        ttk.Label(frame, text=label, width=17).pack(side="left")
        entry = ttk.Entry(frame, textvariable=variable)
        entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(frame, text="Browse…", command=command).pack(side="right")

    def choose_source(self):
        path = filedialog.askdirectory(title="Select source folder")
        if path:
            self.source_var.set(path)

    def choose_destination(self):
        path = filedialog.askdirectory(title="Select destination folder")
        if path:
            self.destination_var.set(path)

    def _log(self, message):
        self.log.configure(state="normal")
        self.log.insert("end", message + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def start(self):
        if self.running:
            return

        source = Path(self.source_var.get()).expanduser()
        destination = Path(self.destination_var.get()).expanduser()

        if not source.is_dir():
            messagebox.showerror("Source folder required", "Please select an existing source folder.")
            return
        if not destination.is_dir():
            messagebox.showerror("Destination folder required", "Please select an existing destination folder.")
            return

        source = source.resolve()
        destination = destination.resolve()

        # Prevent the destination from being scanned as part of the source tree.
        try:
            destination.relative_to(source)
            messagebox.showerror(
                "Invalid destination",
                "The destination folder cannot be inside the source folder.\n\n"
                "Choose a separate destination to avoid copying files into the scan."
            )
            return
        except ValueError:
            pass

        if source == destination:
            messagebox.showerror("Invalid folders", "Source and destination must be different folders.")
            return

        self.running = True
        self.start_button.configure(state="disabled")
        self.progress_var.set(0)
        self.status_var.set("Scanning folders…")
        self._log(f"Starting: {source}  →  {destination}")

        self.worker = threading.Thread(
            target=self._copy_worker, args=(source, destination), daemon=True
        )
        self.worker.start()

    def _copy_worker(self, source, destination):
        files = []
        errors = []

        for current_root, dirs, filenames in os.walk(source):
            # Do not follow directory symlinks, which can create loops.
            dirs[:] = [d for d in dirs if not (Path(current_root) / d).is_symlink()]
            for filename in filenames:
                path = Path(current_root) / filename
                if path.is_file():
                    files.append(path)

        total = len(files)
        self.events.put(("scan_done", total))

        copied = skipped = replaced = failed = 0

        for index, src in enumerate(files, start=1):
            target = destination / src.name

            if target.exists():
                choice = self._ask_duplicate(src, target)
                if choice == "skip":
                    skipped += 1
                    self.events.put(("log", f"Skipped: {src}"))
                    self.events.put(("progress", index, total, copied, skipped, replaced, failed))
                    continue
                if choice == "replace":
                    try:
                        if target.is_dir():
                            raise IsADirectoryError(f"Destination is a folder: {target}")
                        shutil.copy2(src, target)
                        copied += 1
                        replaced += 1
                        self.events.put(("log", f"Replaced: {target.name}"))
                    except Exception as exc:
                        failed += 1
                        self.events.put(("log", f"ERROR copying {src}: {exc}"))
                else:  # keep both
                    target = self._unique_path(destination, src.name)
                    try:
                        shutil.copy2(src, target)
                        copied += 1
                        self.events.put(("log", f"Kept both: {src.name} → {target.name}"))
                    except Exception as exc:
                        failed += 1
                        self.events.put(("log", f"ERROR copying {src}: {exc}"))
            else:
                try:
                    shutil.copy2(src, target)
                    copied += 1
                    self.events.put(("log", f"Copied: {src.name}"))
                except Exception as exc:
                    failed += 1
                    self.events.put(("log", f"ERROR copying {src}: {exc}"))

            self.events.put(("progress", index, total, copied, skipped, replaced, failed))

        self.events.put(("finished", total, copied, skipped, replaced, failed))

    def _unique_path(self, folder, filename):
        original = Path(filename)
        stem, suffix = original.stem, original.suffix
        counter = 2
        while True:
            candidate = folder / f"{stem}_{counter}{suffix}"
            if not candidate.exists():
                return candidate
            counter += 1

    def _ask_duplicate(self, source, target):
        if self.apply_policy_to_all and self.duplicate_policy:
            return self.duplicate_policy

        with self.duplicate_condition:
            self.duplicate_reply = None
            self.events.put(("duplicate", str(source), str(target)))
            while self.duplicate_reply is None:
                self.duplicate_condition.wait()
            choice, apply_all = self.duplicate_reply

        if apply_all:
            self.duplicate_policy = choice
            self.apply_policy_to_all = True
        return choice

    def _show_duplicate_dialog(self, source, target):
        dialog = tk.Toplevel(self.root)
        dialog.title("Duplicate filename detected")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)

        frame = ttk.Frame(dialog, padding=16)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="A file with this name already exists:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        ttk.Label(frame, text=f"Incoming file:\n{source}", wraplength=520).pack(anchor="w", pady=(8, 6))
        ttk.Label(frame, text=f"Destination file:\n{target}", wraplength=520).pack(anchor="w", pady=(0, 12))

        apply_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            frame, text="Apply this choice to all remaining duplicates", variable=apply_var
        ).pack(anchor="w", pady=(0, 12))

        buttons = ttk.Frame(frame)
        buttons.pack(fill="x")

        def choose(value):
            with self.duplicate_condition:
                self.duplicate_reply = (value, apply_var.get())
                self.duplicate_condition.notify()
            dialog.destroy()

        ttk.Button(buttons, text="Replace", command=lambda: choose("replace")).pack(side="left", padx=(0, 6))
        ttk.Button(buttons, text="Keep Both", command=lambda: choose("keep")).pack(side="left", padx=6)
        ttk.Button(buttons, text="Skip", command=lambda: choose("skip")).pack(side="left", padx=6)
        dialog.protocol("WM_DELETE_WINDOW", lambda: choose("skip"))
        dialog.update_idletasks()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - dialog.winfo_width()) // 2
        y = self.root.winfo_rooty() + (self.root.winfo_height() - dialog.winfo_height()) // 2
        dialog.geometry(f"+{x}+{y}")

    def _process_events(self):
        try:
            while True:
                event = self.events.get_nowait()
                kind = event[0]

                if kind == "scan_done":
                    total = event[1]
                    self.status_var.set(f"Found {total} files. Copying…")
                    self._log(f"Found {total} files.")

                elif kind == "log":
                    self._log(event[1])

                elif kind == "progress":
                    _, index, total, copied, skipped, replaced, failed = event
                    percent = (index / total * 100) if total else 100
                    self.progress_var.set(percent)
                    self.status_var.set(
                        f"Processed {index}/{total} | Copied: {copied} | "
                        f"Replaced: {replaced} | Skipped: {skipped} | Errors: {failed}"
                    )

                elif kind == "duplicate":
                    self._show_duplicate_dialog(event[1], event[2])

                elif kind == "finished":
                    _, total, copied, skipped, replaced, failed = event
                    self.running = False
                    self.start_button.configure(state="normal")
                    self.progress_var.set(100)
                    summary = (
                        f"Finished. Found: {total} | Copied: {copied} | "
                        f"Replaced: {replaced} | Skipped: {skipped} | Errors: {failed}"
                    )
                    self.status_var.set(summary)
                    self._log(summary)
                    messagebox.showinfo("Completed", summary)

        except queue.Empty:
            pass

        self.root.after(100, self._process_events)


def main():
    root = tk.Tk()
    try:
        style = ttk.Style()
        if "vista" in style.theme_names():
            style.theme_use("vista")
    except tk.TclError:
        pass
    FlattenApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
