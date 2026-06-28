#!/usr/bin/env python3
"""
Photo Share Uploader - Blackwater Police Edition
Carica immagini su GitHub e pubblica album con GitHub Pages.
GUI in stile RDR2 Blackwater Police Department.
"""

import os
import sys
import json
import uuid
import shutil
import subprocess
import webbrowser
import threading
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from datetime import datetime
from io import BytesIO

try:
    from PIL import Image, ImageDraw, ImageFont, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

try:
    import qrcode
    HAS_QR = True
except ImportError:
    HAS_QR = False

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"
TEMPLATES_DIR = BASE_DIR / "templates"
ALBUMS_DIR = BASE_DIR / "albums"

EXTENSIONI_IMMAGINE = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".tiff"}

# ---- TEMA BLACKWATER POLICE ----
COLORI = {
    "bg": "#1a0f0a",
    "frame": "#2c1810",
    "frame_light": "#3c2418",
    "gold": "#c9a96e",
    "gold_bright": "#d4af37",
    "text": "#e8d5b0",
    "text_dim": "#a08060",
    "red": "#5c1010",
    "red_bright": "#8b1a1a",
    "border": "#6b5335",
    "input_bg": "#1a0f0a",
    "success": "#4a7a3a",
    "crema": "#f5e6c8",
}

# ---- FUNZIONI BACKEND (uguali al CLI) ----

def carica_config():
    if not CONFIG_PATH.exists():
        raise FileNotFoundError(f"{CONFIG_PATH} non trovato.")
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        config = json.load(f)
    required = ["username", "repository", "token"]
    for key in required:
        if config["github"].get(key, "").startswith("IL_TUO_"):
            raise ValueError(f"Devi impostare 'github.{key}' in config.json")
    return config

def _git(args):
    try:
        result = subprocess.run(
            ["git"] + args,
            cwd=BASE_DIR,
            capture_output=True,
            text=True,
            check=False
        )
        if result.returncode != 0:
            return False, result.stderr.strip()
        return True, result.stdout.strip()
    except FileNotFoundError:
        raise RuntimeError("Git non trovato. Installa Git da https://git-scm.com/")

def processa_immagini(percorsi_immagini, config, callback_log):
    album_id = uuid.uuid4().hex[:8]
    album_dir = ALBUMS_DIR / album_id
    album_dir.mkdir(parents=True, exist_ok=True)

    compress = config["album"].get("compress_images", True)
    max_w = config["album"].get("max_width", 1920)
    max_h = config["album"].get("max_height", 1080)
    quality = config["album"].get("quality", 85)

    immagini_elaborate = []

    for idx, src_path in enumerate(percorsi_immagini, 1):
        src_path = Path(src_path)
        ext = src_path.suffix.lower()
        dest_name = f"{idx:04d}{ext}"
        dest_path = album_dir / dest_name

        if compress and HAS_PIL:
            try:
                img = Image.open(src_path)
                img = img.convert("RGB") if ext in (".jpg", ".jpeg") else img
                img.thumbnail((max_w, max_h), Image.LANCZOS)
                save_kwargs = {"quality": quality}
                if ext.lower() in (".jpg", ".jpeg"):
                    save_kwargs["optimize"] = True
                img.save(dest_path, **save_kwargs)
                callback_log(f"  Compressa: {src_path.name} -> {dest_name}")
            except Exception as e:
                callback_log(f"  ERRORE compressione {src_path.name}: {e}")
                shutil.copy2(src_path, dest_path)
        else:
            shutil.copy2(src_path, dest_path)
            callback_log(f"  Copiata: {src_path.name} -> {dest_name}")

        immagini_elaborate.append(dest_name)

    return album_id, album_dir, immagini_elaborate

def genera_html(album_id, album_dir, immagini_elaborate, config):
    template_path = TEMPLATES_DIR / "album.html"
    if not template_path.exists():
        raise FileNotFoundError(f"Template {template_path} non trovato.")

    with open(template_path, "r", encoding="utf-8") as f:
        html = f.read()

    count = len(immagini_elaborate)
    label = "immagine" if count == 1 else "immagini"

    items_html = "\n".join(
        f'            <div class="gallery-item">'
        f'<img class="loading" src="{name}" alt="Immagine {i+1}" loading="lazy"></div>'
        for i, name in enumerate(immagini_elaborate)
    )

    images_json = json.dumps([str(name) for name in immagini_elaborate])

    html = html.replace("{{ALBUM_TITLE}}", f"Album {album_id}")
    html = html.replace("{{IMAGE_COUNT}}", str(count))
    html = html.replace("{{IMAGE_COUNT_LABEL}}", label)
    html = html.replace("{{GALLERY_ITEMS}}", items_html)
    html = html.replace("{{IMAGES_JSON}}", images_json)

    index_path = album_dir / "index.html"
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(html)

    return index_path

def crea_repository_se_non_esiste(config, callback_log):
    if not HAS_REQUESTS:
        callback_log("NOTA: requests non installato. Salto verifica repository.")
        return True

    username = config["github"]["username"]
    repo_name = config["github"]["repository"]
    token = config["github"]["token"]

    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json"
    }

    resp = requests.get(
        f"https://api.github.com/repos/{username}/{repo_name}",
        headers=headers
    )

    if resp.status_code == 200:
        callback_log(f"Repository {username}/{repo_name} già esistente.")
        return True

    if resp.status_code == 404:
        callback_log(f"Repository {repo_name} non trovato. Creazione in corso...")
        data = {
            "name": repo_name,
            "description": "Photo Share - Album di immagini condivise",
            "private": False,
            "auto_init": False
        }
        resp = requests.post(
            "https://api.github.com/user/repos",
            headers=headers,
            json=data
        )
        if resp.status_code in (200, 201):
            callback_log(f"Repository {repo_name} creato con successo!")
            return True
        else:
            callback_log(f"ERRORE creazione repository: {resp.status_code} - {resp.json().get('message', '')}")
            return False

    callback_log(f"ERRORE: {resp.status_code} - {resp.json().get('message', '')}")
    return False

def _assicura_git_config(config, callback_log):
    ok, out = _git(["config", "user.name"])
    if not ok or not out.strip():
        _git(["config", "user.name", config["github"]["username"]])
        callback_log(f"  Impostato git user.name = {config['github']['username']}")
    ok, out = _git(["config", "user.email"])
    if not ok or not out.strip():
        email = f"{config['github']['username']}@users.noreply.github.com"
        _git(["config", "user.email", email])
        callback_log(f"  Impostato git user.email = {email}")

def esegui_git_flow(album_id, config, callback_log):
    repo_name = config["github"]["repository"]
    username = config["github"]["username"]
    token = config["github"]["token"]
    branch = config["github"].get("branch", "main")
    remote_url = f"https://{username}:{token}@github.com/{username}/{repo_name}.git"

    git_dir = BASE_DIR / ".git"
    if not git_dir.exists():
        callback_log("Inizializzazione repository Git...")
        _git(["init"])
        _git(["checkout", "-b", "main"])

    _assicura_git_config(config, callback_log)

    callback_log("Aggiunta file all'indice Git...")
    _git(["add", "-A"])

    commit_msg = f"Aggiunto album {album_id} - {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    callback_log(f"Commit: {commit_msg}")
    ok, err = _git(["commit", "-m", commit_msg])
    if not ok and "nothing to commit" not in err.lower():
        callback_log(f"  Commit: {err}")
    elif ok:
        callback_log("  Commit eseguito.")

    ok, _ = _git(["remote", "get-url", "origin"])
    if not ok:
        _git(["remote", "add", "origin", remote_url])
    else:
        _git(["remote", "set-url", "origin", remote_url])

    callback_log(f"Push su {username}/{repo_name} ({branch})...")
    push_result = subprocess.run(
        ["git", "push", "-u", "origin", branch],
        cwd=BASE_DIR,
        capture_output=True,
        text=True
    )
    if push_result.returncode != 0:
        raise RuntimeError(f"Push fallito: {push_result.stderr.strip()}")

    callback_log("Push completato con successo.")

def abilita_github_pages(config, callback_log):
    if not HAS_REQUESTS:
        return None

    username = config["github"]["username"]
    repo_name = config["github"]["repository"]
    token = config["github"]["token"]
    branch = config["github"].get("branch", "main")

    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json"
    }

    data = {
        "source": {
            "branch": branch,
            "path": "/"
        }
    }
    resp = requests.post(
        f"https://api.github.com/repos/{username}/{repo_name}/pages",
        headers=headers,
        json=data
    )

    if resp.status_code in (200, 201, 204):
        callback_log("GitHub Pages abilitato.")
    elif resp.status_code == 409:
        callback_log("GitHub Pages già configurato.")
    else:
        callback_log(f"NOTA: Impossibile abilitare Pages ({resp.status_code}). Abilita manualmente.")

    return f"https://{username}.github.io/{repo_name}"

# ---- CLASSE PANNELLO IMMAGINE ----

class PhotoPanel(ttk.Frame):
    def __init__(self, parent, panel_id, on_remove_request, on_drop):
        super().__init__(parent, style="Wood.TFrame")
        self.panel_id = panel_id
        self.on_remove_request = on_remove_request
        self.on_drop = on_drop
        self.image_path = None
        self.thumb_tk = None
        self._build()

    def _build(self):
        inner = tk.Frame(self, bg=COLORI["frame"], highlightbackground=COLORI["gold"],
                         highlightthickness=2, relief="solid", bd=0)
        inner.pack(fill="both", expand=True, padx=4, pady=4)
        inner.grid_rowconfigure(0, weight=1)
        inner.grid_columnconfigure(0, weight=1)

        self.drop_area = tk.Label(inner,
            text="+",
            font=("Georgia", 40, "bold"),
            fg=COLORI["gold"],
            bg=COLORI["frame"],
            cursor="hand2")
        self.drop_area.grid(row=0, column=0, sticky="nsew", padx=2, pady=2)

        self.info_label = tk.Label(inner,
            text="CLICK PER AGGIUNGERE FOTO",
            font=("Georgia", 8),
            fg=COLORI["text_dim"],
            bg=COLORI["frame"])
        self.info_label.grid(row=1, column=0, sticky="ew", padx=2, pady=(0,4))

        self.drop_area.bind("<Button-1>", lambda e: self._cattura_schermo())
        self.drop_area.bind("<Control-v>", lambda e: self._incolla())

        header = tk.Frame(self, bg=COLORI["bg"])
        header.pack(fill="x", padx=2, pady=(0,0))
        lbl = tk.Label(header,
            text=f"  ☩ EVIDENZA #{self.panel_id+1}",
            font=("Georgia", 9, "bold"),
            fg=COLORI["gold"],
            bg=COLORI["bg"],
            anchor="w")
        lbl.pack(side="left", fill="x", expand=True)

    def _cattura_schermo(self):
        self.info_label.config(text="Avvio Strumento di cattura...", fg=COLORI["gold"])
        self.update_idletasks()
        self.winfo_toplevel().iconify()
        self.after(300, self._lancia_snipping)

    def _lancia_snipping(self):
        try:
            subprocess.Popen(["SnippingTool.exe"], shell=True)
        except FileNotFoundError:
            subprocess.Popen(["start", "ms-screenclip:"], shell=True)
        self.info_label.config(text="Cattura in corso... premi Ctrl+C per salvare", fg=COLORI["gold_bright"])
        self.after(500, self._poll_clipboard, 0)

    def _poll_clipboard(self, tentativo):
        if tentativo > 60:
            self.info_label.config(text="Tempo scaduto. Clicca per riprovare.", fg=COLORI["red_bright"])
            self.winfo_toplevel().deiconify()
            return
        try:
            from PIL import ImageGrab
            img = ImageGrab.grabclipboard()
            if img is not None:
                temp_dir = BASE_DIR / "temp_capture"
                temp_dir.mkdir(parents=True, exist_ok=True)
                temp_path = temp_dir / f"capture_{int(time.time())}.png"
                if isinstance(img, Image.Image):
                    img.save(temp_path)
                elif isinstance(img, list) and len(img) > 0:
                    temp_path = Path(img[0])
                else:
                    self.after(300, self._poll_clipboard, tentativo + 1)
                    return
                self._imposta_immagine(str(temp_path))
                self.info_label.config(text="Cattura completata!", fg=COLORI["success"])
                self.winfo_toplevel().deiconify()
                return
        except Exception:
            pass
        self.after(300, self._poll_clipboard, tentativo + 1)

    def _incolla(self):
        try:
            from PIL import ImageGrab
            img = ImageGrab.grabclipboard()
            if isinstance(img, Image.Image):
                temp_dir = BASE_DIR / "temp_capture"
                temp_dir.mkdir(parents=True, exist_ok=True)
                temp_path = temp_dir / f"paste_{int(time.time())}.png"
                img.save(temp_path)
                self._imposta_immagine(str(temp_path))
                return
        except Exception:
            pass
        try:
            import pyperclip
            raw = pyperclip.paste()
            if raw and Path(raw).is_file() and Path(raw).suffix.lower() in EXTENSIONI_IMMAGINE:
                self._imposta_immagine(raw)
        except Exception:
            pass

    def _imposta_immagine(self, path):
        self.image_path = path
        if HAS_PIL:
            try:
                img = Image.open(path)
                img.thumbnail((280, 220), Image.LANCZOS)
                self.thumb_tk = ImageTk.PhotoImage(img)
                self.drop_area.config(image=self.thumb_tk, text="", bg=COLORI["frame"])
            except Exception:
                self.drop_area.config(text="ERRORE", fg=COLORI["red_bright"],
                                      image="", font=("Georgia", 14, "bold"))
        else:
            self.drop_area.config(text=Path(path).name, font=("Georgia", 9),
                                  fg=COLORI["text"], image="")
        self.info_label.config(text=Path(path).name, fg=COLORI["text"])
        self.on_drop()

    def svuota(self):
        self.image_path = None
        self.thumb_tk = None
        self.drop_area.config(image="", text="+",
                              font=("Georgia", 40, "bold"),
                              fg=COLORI["gold"])
        self.info_label.config(text="CLICK PER AGGIUNGERE FOTO", fg=COLORI["text_dim"])

    def has_image(self):
        return self.image_path is not None

# ---- CLASSE RISULTATO (frame output) ----

class ResultFrame(ttk.Frame):
    def __init__(self, parent, thumb_path, link):
        super().__init__(parent, style="Wood.TFrame")
        self.link = link
        self._build(thumb_path)

    def _build(self, thumb_path):
        inner = tk.Frame(self, bg=COLORI["frame"], highlightbackground=COLORI["gold"],
                         highlightthickness=1, relief="solid", bd=0)
        inner.pack(fill="both", expand=True, padx=6, pady=6)

        if HAS_PIL and thumb_path:
            try:
                img = Image.open(thumb_path)
                img.thumbnail((120, 90), Image.LANCZOS)
                tk_img = ImageTk.PhotoImage(img)
                lbl_img = tk.Label(inner, image=tk_img, bg=COLORI["frame"])
                lbl_img.image = tk_img
                lbl_img.pack(pady=(6,2))
            except Exception:
                tk.Label(inner, text="[img]", font=("Georgia", 10),
                         fg=COLORI["text"], bg=COLORI["frame"]).pack(pady=(6,2))

        link_frame = tk.Frame(inner, bg=COLORI["frame"])
        link_frame.pack(fill="x", padx=6, pady=(2,6))

        entry = tk.Entry(link_frame, font=("Consolas", 8),
                         fg=COLORI["gold"], bg=COLORI["input_bg"],
                         relief="flat", bd=2,
                         highlightbackground=COLORI["border"],
                         highlightcolor=COLORI["gold"])
        entry.insert(0, self.link)
        entry.config(state="readonly")
        entry.pack(side="left", fill="x", expand=True, ipady=2)

        btn_copy = tk.Button(link_frame, text="★ COPIA",
            font=("Georgia", 8, "bold"),
            fg=COLORI["bg"], bg=COLORI["gold"],
            activeforeground=COLORI["bg"], activebackground=COLORI["gold_bright"],
            relief="raised", bd=2, cursor="hand2",
            padx=8, command=lambda: self._copia())
        btn_copy.pack(side="right", padx=(4,0))

    def _copia(self):
        try:
            import pyperclip
            pyperclip.copy(self.link)
        except ImportError:
            self.master.clipboard_clear()
            self.master.clipboard_append(self.link)
        print("Link copiato!")

# ---- APPLICAZIONE PRINCIPALE ----

class BlackwaterApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("☩ BLACKWATER POLICE - PHOTO SHARES ☩")
        self.configure(bg=COLORI["bg"])
        self._setup_stili()
        self._setup_geometria()
        self.panels = []
        self.selected_panel_index = None
        self._crea_widgets()
        self._aggiungi_pannello()
        self._aggiungi_pannello()

    def _setup_stili(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Wood.TFrame", background=COLORI["frame"])
        style.configure("Bg.TFrame", background=COLORI["bg"])
        style.configure("Gold.TLabel", background=COLORI["bg"],
                        foreground=COLORI["gold"], font=("Georgia", 9))
        style.configure("GoldBold.TLabel", background=COLORI["bg"],
                        foreground=COLORI["gold_bright"], font=("Georgia", 11, "bold"))

        style.configure("Gold.TButton",
            font=("Georgia", 9, "bold"),
            foreground=COLORI["bg"],
            background=COLORI["gold"],
            borderwidth=2,
            relief="raised",
            focusthickness=0)
        style.map("Gold.TButton",
            background=[("active", COLORI["gold_bright"]), ("disabled", "#555")],
            foreground=[("disabled", "#888")])

        style.configure("Red.TButton",
            font=("Georgia", 9, "bold"),
            foreground=COLORI["crema"],
            background=COLORI["red"],
            borderwidth=2,
            relief="raised",
            focusthickness=0)
        style.map("Red.TButton",
            background=[("active", COLORI["red_bright"]), ("disabled", "#555")],
            foreground=[("disabled", "#888")])

    def _setup_geometria(self):
        self.geometry("920x780")
        self.minsize(640, 600)
        self.resizable(True, True)
        if os.name == "nt":
            try:
                self.iconbitmap(default="")
            except Exception:
                pass

    def _crea_widgets(self):
        main = tk.Frame(self, bg=COLORI["bg"])
        main.pack(fill="both", expand=True, padx=16, pady=(8,16))

        # ---- HEADER ----
        header = tk.Frame(main, bg=COLORI["bg"])
        header.pack(fill="x", pady=(4,8))

        title_line = tk.Frame(header, bg=COLORI["bg"])
        title_line.pack(fill="x")
        tk.Label(title_line, text="☩  BLACKWATER POLICE  ☩",
            font=("Georgia", 20, "bold"),
            fg=COLORI["gold_bright"], bg=COLORI["bg"]).pack()
        tk.Label(title_line, text="D E P A R T M E N T   o f   I M A G E   S H A R I N G",
            font=("Georgia", 9, "italic"),
            fg=COLORI["text_dim"], bg=COLORI["bg"]).pack()

        # ---- DECORATIVE DIVIDER ----
        div = tk.Frame(header, height=2, bg=COLORI["gold"])
        div.pack(fill="x", pady=6)

        sub = tk.Frame(header, bg=COLORI["bg"])
        sub.pack(fill="x")
        tk.Label(sub,
            text="Carica le foto nei riquadri sottostanti. Clicca su [+] per aggiungere foto, "
                 "usa il pulsante [−] per rimuovere.",
            font=("Georgia", 8), fg=COLORI["text_dim"], bg=COLORI["bg"],
            wraplength=700, justify="center").pack()

        # ---- PANNELLI IMMAGINI ----
        self.panels_container = tk.Frame(main, bg=COLORI["bg"])
        self.panels_container.pack(fill="both", expand=True, pady=4)

        # ---- CONTROLLI ----
        controls = tk.Frame(main, bg=COLORI["bg"])
        controls.pack(fill="x", pady=(4,8))

        self.btn_remove = tk.Button(controls,
            text="  [ − ]  RIMUOVI SELEZIONATO  ",
            font=("Georgia", 9, "bold"),
            fg=COLORI["crema"], bg=COLORI["red"],
            activeforeground=COLORI["crema"], activebackground=COLORI["red_bright"],
            relief="raised", bd=3, cursor="hand2",
            command=self._rimuovi_pannello)
        self.btn_remove.pack(side="left", padx=4, pady=2)

        self.btn_add = tk.Button(controls,
            text="  [ + ]  AGGIUNGI FRAME  ",
            font=("Georgia", 9, "bold"),
            fg=COLORI["bg"], bg=COLORI["gold"],
            activeforeground=COLORI["bg"], activebackground=COLORI["gold_bright"],
            relief="raised", bd=3, cursor="hand2",
            command=self._aggiungi_pannello)
        self.btn_add.pack(side="right", padx=4, pady=2)

        # ---- GENERA LINK ----
        btn_gen = tk.Button(main,
            text="  ═══ GENERA EVIDENCE LINK ═══  ",
            font=("Georgia", 13, "bold"),
            fg=COLORI["bg"], bg=COLORI["gold_bright"],
            activeforeground=COLORI["bg"], activebackground="#e6c200",
            relief="raised", bd=4, cursor="hand2",
            padx=20, pady=6,
            command=self._genera_link)
        btn_gen.pack(fill="x", pady=(6,4))

        self.log_text = tk.Text(main,
            height=4,
            font=("Consolas", 8),
            fg=COLORI["text"], bg=COLORI["input_bg"],
            relief="flat", bd=2,
            highlightbackground=COLORI["border"],
            highlightcolor=COLORI["gold"])
        self.log_text.pack(fill="x", pady=(0,4))
        self.log_text.insert("end", ">>> In attesa di comando...\n")
        self.log_text.config(state="disabled")

        # ---- RISULTATI ----
        results_header = tk.Frame(main, bg=COLORI["bg"])
        results_header.pack(fill="x", pady=(2,2))
        tk.Label(results_header,
            text="═  RISULTATI  ═",
            font=("Georgia", 11, "bold"),
            fg=COLORI["gold"], bg=COLORI["bg"]).pack()

        self.results_canvas = tk.Canvas(main, bg=COLORI["bg"],
                                         highlightthickness=0)
        self.results_canvas.pack(fill="x", pady=(0,4))

        self.results_frame = tk.Frame(self.results_canvas, bg=COLORI["bg"])
        self.results_canvas.create_window((0,0), window=self.results_frame,
                                           anchor="nw")

        # ---- FOOTER ----
        footer = tk.Frame(main, bg=COLORI["bg"])
        footer.pack(fill="x", pady=(2,0))
        tk.Label(footer,
            text="★ Blackwater Police Department — Photo Evidence Division ★",
            font=("Georgia", 7, "italic"),
            fg=COLORI["text_dim"], bg=COLORI["bg"]).pack()

        self._update_results_width()

    def _aggiungi_pannello(self):
        idx = len(self.panels)
        panel = PhotoPanel(
            self.panels_container,
            panel_id=idx,
            on_remove_request=lambda p=None: self._rimuovi_pannello(),
            on_drop=self._on_panel_change
        )
        panel.pack(side="left", fill="both", expand=True, padx=3, pady=2)
        panel.bind("<Button-1>", lambda e, p=panel: self._seleziona_pannello(p))
        self.panels.append(panel)
        self.selected_panel_index = idx
        self._aggiorna_bordi()

    def _rimuovi_pannello(self):
        if self.selected_panel_index is None:
            messagebox.showwarning("Attenzione",
                "Clicca su un pannello per selezionarlo, poi premi [−]")
            return
        if len(self.panels) <= 1:
            messagebox.showwarning("Attenzione",
                "Deve rimanere almeno un pannello.")
            return
        panel = self.panels[self.selected_panel_index]
        panel.destroy()
        self.panels.pop(self.selected_panel_index)
        for i, p in enumerate(self.panels):
            p.panel_id = i
        self.selected_panel_index = len(self.panels) - 1 if self.panels else None
        self._aggiorna_bordi()
        self._on_panel_change()

    def _seleziona_pannello(self, panel):
        self.selected_panel_index = panel.panel_id
        self._aggiorna_bordi()

    def _aggiorna_bordi(self):
        for i, p in enumerate(self.panels):
            highlight = COLORI["gold"] if i == self.selected_panel_index else COLORI["frame"]
            for child in p.winfo_children():
                if isinstance(child, tk.Frame) and child != p.winfo_children()[0]:
                    continue
                for sub in child.winfo_children():
                    if isinstance(sub, tk.Frame):
                        pass
                break

    def _on_panel_change(self):
        pass

    def _update_results_width(self):
        try:
            w = self.results_canvas.winfo_width()
            self.results_canvas.itemconfig(1, width=max(w, 200))
        except Exception:
            pass
        self.after(200, self._update_results_width)

    # ---- LOG ----

    def _log(self, msg):
        self.log_text.config(state="normal")
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")
        self.update_idletasks()

    # ---- GENERA LINK ----

    def _genera_link(self):
        immagini = [p.image_path for p in self.panels if p.has_image()]
        if not immagini:
            messagebox.showwarning("Nessuna foto",
                "Carica almeno una foto in un pannello.")
            return

        for child in self.results_frame.winfo_children():
            child.destroy()

        self._log(">>> Avvio procedura di upload...")
        threading.Thread(target=self._upload_thread, args=(immagini,), daemon=True).start()

    def _upload_thread(self, immagini):
        try:
            config = carica_config()

            self._log("Caricamento configurazione OK.")
            self._log(f"Immagini da elaborare: {len(immagini)}")

            album_id, album_dir, imm_elab = processa_immagini(immagini, config, self._log)

            genera_html(album_id, album_dir, imm_elab, config)
            self._log("Pagina HTML generata.")

            crea_repository_se_non_esiste(config, self._log)

            esegui_git_flow(album_id, config, self._log)

            base_url = abilita_github_pages(config, self._log)

            username = config["github"]["username"]
            repo = config["github"]["repository"]
            album_url = f"https://{username}.github.io/{repo}/albums/{album_id}/"

            self._log(f"Album pubblicato: {album_url}")

            self.after(0, self._mostra_risultati, immagini, album_url, album_id)

        except Exception as e:
            self._log(f"ERRORE: {str(e)}")
            self.after(0, lambda: messagebox.showerror("Errore", str(e)))

    def _mostra_risultati(self, percorsi_immagini, album_url, album_id):
        for child in self.results_frame.winfo_children():
            child.destroy()

        row = tk.Frame(self.results_frame, bg=COLORI["bg"])
        row.pack(fill="x", pady=4)
        tk.Label(row,
            text=f"☩ Album #{album_id} pubblicato con {len(percorsi_immagini)} evidenze ☩",
            font=("Georgia", 10, "bold"),
            fg=COLORI["success"], bg=COLORI["bg"]).pack()

        cards_frame = tk.Frame(self.results_frame, bg=COLORI["bg"])
        cards_frame.pack(fill="x", pady=4)

        for i, path in enumerate(percorsi_immagini):
            rf = ResultFrame(cards_frame, path, album_url)
            rf.pack(side="left", fill="both", expand=True, padx=4, pady=2)

        self._log("Operazione completata con successo!")

# ---- ENTRY POINT ----

def main():
    app = BlackwaterApp()
    app.mainloop()

if __name__ == "__main__":
    main()
