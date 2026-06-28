# Guida Completa - Photo Share

## Architettura del Sistema

```
 +-----------+     +-----------+     +----------+     +--------------+
 | Selezioni | --> | Elabora   | --> | Genera   | --> | Carica su    |
 | Immagini  |     | Immagini  |     | HTML     |     | GitHub       |
 +-----------+     +-----------+     +----------+     +--------------+
                                                           |
                                                    +------v-------+
                                                    | GitHub Pages |
                                                    | Pubblica     |
                                                    +--------------+
                                                           |
                                                    +------v-------+
                                                    | Link         |
                                                    | Condivisibile|
                                                    +--------------+
```

## Struttura del Progetto

```
C:\Users\marco\Desktop\IMGCOMP\
│
├── uploader.py          # Script principale
├── requirements.txt     # Dipendenze Python
├── config.json          # Configurazione GitHub
│
├── templates/
│   └── album.html       # Template galleria
│
├── albums/              # Album generati
│   └── (ID casuale)/
│       ├── index.html   # Pagina galleria
│       ├── 0001.jpg     # Immagine 1
│       ├── 0002.jpg     # Immagine 2
│       └── ...
│
└── docs/
    └── guida.md         # Questa guida
```

---

## PARTE 1: Configurazione GitHub

### 1.1 Creare un account GitHub
1. Vai su https://github.com
2. Clicca "Sign up"
3. Inserisci email, password, username
4. Verifica l'email

### 1.2 Creare un repository
1. Clicca sull'icona "+" in alto a destra > "New repository"
2. Nome: `photo-share`
3. Lascia "Public"
4. NON spuntare "Add a README"
5. Clicca "Create repository"

### 1.3 Generare un Personal Access Token
1. Vai su GitHub > Settings > Developer settings > Personal access tokens > Tokens (classic)
2. Clicca "Generate new token" > "Generate new token (classic)"
3. Nome: `photo-share-uploader`
4. Scadenza: "No expiration" (o 90 giorni per sicurezza)
5. Permessi (spunta):
   - `repo` (Full control of private repositories)
   - `workflow` (se necessario)
6. Clicca "Generate token"
7. **COPIA SUBITO IL TOKEN** (es. `ghp_xxxxxxxxxxxxxxxxxxxx`)

### 1.4 Configurare GitHub Pages
1. Vai su Settings > Pages
2. Source: "Deploy from a branch"
3. Branch: `main` > `/ (root)`
4. Clicca "Save"
5. URL sarà: `https://username.github.io/photo-share/`

---

## PARTE 2: Configurazione Locale

### 2.1 Installare Python 3.12+
1. Scarica da https://www.python.org/downloads/
2. Installa spuntando "Add Python to PATH"
3. Verifica: `python --version`

### 2.2 Installare Git
1. Scarica da https://git-scm.com/download/win
2. Installa con impostazioni predefinite
3. Verifica: `git --version`

### 2.3 Configurare Git (prima volta)
```
git config --global user.name "IlTuoNome"
git config --global user.email "tua@email.com"
```

### 2.4 Installare dipendenze Python
```
cd C:\Users\marco\Desktop\IMGCOMP
pip install -r requirements.txt
```

### 2.5 Configurare config.json
Apri `config.json` e sostituisci:
- `IL_TUO_USERNAME` con il tuo username GitHub
- `IL_TUO_PERSONAL_ACCESS_TOKEN` con il token generato
- `photo-share` con il nome del tuo repository (se diverso)

---

## PARTE 3: Utilizzo

### 3.1 Primo Deploy
1. Crea una cartella `C:\Users\marco\Desktop\IMGCOMP\da_caricare`
2. Metti alcune immagini nella cartella
3. Esegui:
```
cd C:\Users\marco\Desktop\IMGCOMP
python uploader.py
```
4. Segui le istruzioni a schermo
5. Alla fine riceverai il link dell'album

### 3.2 Aggiornare un Album
Per sicurezza, gli album sono **immutabili** (read-only dopo la pubblicazione).
Per aggiungere immagini, crea un nuovo album.

### 3.3 Eliminare un Album
1. Elimina la cartella `albums/NOME_ALBUM/`
2. Fai commit e push manualmente:
```
git rm -r albums/NOME_ALBUM/
git commit -m "Rimosso album NOME_ALBUM"
git push
```

---

## PARTE 4: Spiegazione dei File

### uploader.py
Lo script principale che:
1. **carica_config()** - Legge config.json con i dati GitHub
2. **seleziona_immagini()** - Chiede all'utente la cartella con le immagini
3. **processa_immagini()** - Comprime e copia le immagini con Pillow
4. **genera_html()** - Crea index.html dal template con i dati dell'album
5. **git_*()** - Gestisce il repository Git locale
6. **crea_repository_se_non_esiste()** - Usa GitHub API per creare il repo
7. **abilita_github_pages()** - Attiva GitHub Pages via API
8. **genera_qr()** - Crea QR code del link

### templates/album.html
Template HTML con stile moderno:
- **CSS Variables** per dark mode automatica
- **CSS Grid** per layout responsive
- **Fullscreen viewer** con navigazione
- **Touch support** (swipe su mobile)
- **Keyboard shortcuts** (ESC, frecce)

### config.json
Configurazione centralizzata:
- `github.username` - Nome utente GitHub
- `github.repository` - Nome del repository
- `github.token` - Personal Access Token
- `github.branch` - Branch per GitHub Pages
- `album.compress_images` - Comprimere le immagini?
- `album.max_width` - Larghezza massima pixel
- `album.max_height` - Altezza massima pixel
- `album.quality` - Qualità JPEG (1-100)

---

## PARTE 5: Sicurezza

### Token GitHub
- Il token permette accesso completo ai repository
- NON condividere il token
- NON committare config.json con il token
- Per sicurezza: usa token con scadenza

### Config.json
Aggiungi `config.json` a `.gitignore` per non caricare il token su GitHub:
```
echo "config.json" >> .gitignore
```

### Permessi minimi token
Solo `repo` è necessario. Non servono `admin:org` o `delete_repo`.

---

## PARTE 6: Debug e Errori Comuni

### "Git non trovato"
Installa Git da https://git-scm.com/

### "Il token non è valido"
1. Rigenera il token su GitHub
2. Aggiorna config.json

### "Push rejected"
1. Il repository esiste su GitHub?
2. Il token ha i permessi `repo`?
3. Hai già fatto `git init`?

### "Nessuna immagine trovata"
I formati supportati sono: .jpg, .jpeg, .png, .gif, .webp, .bmp, .tiff

### GitHub Pages non funziona
1. Vai su Settings > Pages del repository
2. Verifica che sia impostato su `main` branch, root `/`
3. Potrebbero volerci 1-2 minuti per la pubblicazione

---

## PARTE 7: Funzionalità Avanzate

### Password per Album
Puoi aggiungere una semplice protezione con password modificando il template HTML:
```javascript
var password = prompt("Inserisci password:");
if (password !== "miapassword") {
    document.body.innerHTML = "<h1>Accesso negato</h1>";
}
```

### Data di Scadenza
Aggiungi in uploader.py:
```python
scadenza = "2026-12-31"
html = html.replace("{{SCADENZA}}", scadenza)
```
E nel template controlla la data via JavaScript.

### Compressione Immagini
Già implementata via Pillow. Configura in config.json:
- `max_width` / `max_height` per ridimensionare
- `quality` per qualità JPEG
- `thumbnail_size` per miniature

### Watermark Automatico
In `processa_immagini()`, aggiungi:
```python
if HAS_PIL:
    watermark = Image.new("RGBA", img.size, (0,0,0,0))
    draw = ImageDraw.Draw(watermark)
    draw.text((10, 10), "© TuoNome", fill=(255,255,255,128))
    img = Image.alpha_composite(img.convert("RGBA"), watermark)
```

### Drag & Drop Upload
Aggiungi in uploader.py la possibilità di trascinare immagini:
- Usa `tkinterdnd2` per drag & drop su Windows
- Oppure una semplice interfaccia web locale

### Interfaccia Grafica Tkinter
```python
import tkinter as tk
from tkinter import filedialog

root = tk.Tk()
root.withdraw()
cartella = filedialog.askdirectory(title="Seleziona cartella immagini")
```

### QR Code
Già implementato! Il QR code viene salvato come `qrcode.png` nella cartella dell'album.

---

## PARTE 8: API GitHub Utilizzate

| API | Endpoint | Scopo |
|-----|----------|-------|
| GET /repos/{owner}/{repo} | Verifica esistenza repository |
| POST /user/repos | Crea nuovo repository |
| POST /repos/{owner}/{repo}/pages | Abilita GitHub Pages |

Tutte le API richiedono header `Authorization: token {token}`.

---

## PARTE 9: Testing

### Test Manuale
1. Esegui `python uploader.py`
2. Verifica che l'album venga creato in `albums/`
3. Controlla che HTML e immagini siano presenti
4. Verifica il push su GitHub
5. Apri il link nel browser
6. Testa fullscreen, navigazione, touch

### Verifica Pubblicazione
```
curl -I https://username.github.io/photo-share/albums/IDALBUM/
```
Dovresti ricevere `200 OK`.

### Test Automatico (futuro)
```python
def test_generazione_html():
    immagini = ["test.jpg"]
    result = genera_html("test123", Path("."), immagini, config)
    assert result.exists()
    assert "test.jpg" in result.read_text()
```

---
