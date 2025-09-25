import os
import subprocess
import string
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

# --- Helpers ---
def list_taken_letters():
    """Return set of drive letters already used."""
    result = subprocess.run("wmic logicaldisk get name", capture_output=True, text=True)
    taken = set()
    for line in result.stdout.splitlines():
        line = line.strip()
        if line and line.endswith(":"):
            taken.add(line[0].upper())
    return taken

def create_hidden_folder(path):
    """Create folder and set hidden attribute."""
    os.makedirs(path, exist_ok=True)
    subprocess.run(["attrib", "+h", path])

def create_subst(letter, path):
    """Assign a drive letter to a folder using subst."""
    subprocess.run(["subst", f"{letter}:", path], check=True)

def remove_subst(letter):
    """Remove a subst mapping."""
    subprocess.run(["subst", f"{letter}:", "/D"], check=True)

def create_startup_batch(letter, folder):
    """Create a .bat in Startup to remap drive on reboot."""
    startup_path = os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\map_virtual_drive.bat")
    with open(startup_path, "w") as f:
        f.write(f'subst {letter}: "{folder}"\n')

# --- GUI ---
class PersistentVirtualDriveApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Persistent Hidden Virtual Drive")
        self.geometry("480x250")

        self.path_var = tk.StringVar()
        self.letter_var = tk.StringVar()

        self.create_widgets()
        self.refresh_letters()

    def create_widgets(self):
        pad = {"padx":10, "pady":6}

        ttk.Label(self, text="Folder Path:").grid(row=0, column=0, sticky="w", **pad)
        path_entry = ttk.Entry(self, textvariable=self.path_var, width=40)
        path_entry.grid(row=0, column=1, **pad)
        ttk.Button(self, text="Browse", command=self.browse_folder).grid(row=0, column=2, **pad)

        ttk.Label(self, text="Drive Letter:").grid(row=1, column=0, sticky="w", **pad)
        self.letter_combo = ttk.Combobox(self, textvariable=self.letter_var, state="readonly")
        self.letter_combo.grid(row=1, column=1, **pad)

        ttk.Button(self, text="Create Virtual Drive", command=self.create_drive).grid(row=2, column=1, pady=20)
        ttk.Button(self, text="Remove Virtual Drive", command=self.remove_drive).grid(row=2, column=2, pady=20)

    def browse_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.path_var.set(folder)

    def refresh_letters(self):
        taken = list_taken_letters()
        avail = [l for l in string.ascii_uppercase if l not in taken]
        self.letter_combo["values"] = avail
        if avail:
            self.letter_var.set(avail[0])
        else:
            self.letter_var.set("")

    def create_drive(self):
        folder = self.path_var.get().strip()
        letter = self.letter_var.get().upper().strip()
        if not folder or not letter:
            messagebox.showerror("Error", "Folder and drive letter required.")
            return
        create_hidden_folder(folder)
        try:
            create_subst(letter, folder)
            create_startup_batch(letter, folder)
            messagebox.showinfo("Success", f"{letter}: mapped to {folder} (hidden). Drive will persist after reboot.")
            self.refresh_letters()
        except subprocess.CalledProcessError as e:
            messagebox.showerror("Error", f"Failed to create virtual drive: {e}")

    def remove_drive(self):
        letter = self.letter_var.get().upper().strip()
        if not letter:
            messagebox.showerror("Error", "Choose a drive letter to remove.")
            return
        try:
            remove_subst(letter)
            # Remove batch file so it doesn't remap after reboot
            startup_path = os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\map_virtual_drive.bat")
            if os.path.exists(startup_path):
                os.remove(startup_path)
            messagebox.showinfo("Removed", f"{letter}: mapping removed. It will no longer persist after reboot.")
            self.refresh_letters()
        except subprocess.CalledProcessError as e:
            messagebox.showerror("Error", f"Failed to remove virtual drive: {e}")

if __name__ == "__main__":
    app = PersistentVirtualDriveApp()
    app.mainloop()
