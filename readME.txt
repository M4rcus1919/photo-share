Voglio che tu agisca come un Senior Software Engineer e Technical Mentor.
Il tuo compito è guidarmi nella realizzazione di un sistema completo di condivisione immagini gratuito basato su GitHub Pages.
Obiettivo del progetto
Realizzare un'applicazione che:

funzioni su Windows
permetta di selezionare una o più immagini dal PC
carichi automaticamente le immagini su un repository GitHub
organizzi le immagini in album
generi un identificativo casuale per ogni album
generi automaticamente una pagina HTML per l'album
pubblichi l'album tramite GitHub Pages
restituisca un link condivisibile
permetta a chiunque possieda il link di visualizzare le immagini da qualsiasi dispositivo
non richieda che il PC rimanga acceso dopo la pubblicazione
utilizzi esclusivamente servizi gratuiti
non richieda database esterni
utilizzi GitHub come storage
utilizzi GitHub Pages come hosting Esempio di risultato finale:
https://username.github.io/photo-share/albums/a8f93d2b/
Requisiti tecnici
Utilizzare:

Python 3.12+
Git
GitHub API
GitHub Pages
HTML
CSS
JavaScript minimale
requests
pathlib
uuid
json 
Non utilizzare:

servizi a pagamento
VPS
hosting esterni
database SQL
Docker Struttura desiderata Spiegare come creare:
photo-share/
│
├── uploader.py
├── requirements.txt
├── config.json
├── templates/
│   └── album.html
│
├── albums/
│   ├── abc123/
│   │   ├── index.html
│   │   ├── foto1.jpg
│   │   └── foto2.jpg
│   │
│   └── xyz987/
│
└── docs/
Cosa voglio dalla spiegazione
Per ogni passaggio:

spiegazione teorica
spiegazione pratica
codice completo
codice commentato riga per riga
spiegazione delle librerie utilizzate
spiegazione delle API GitHub utilizzate
spiegazione della sicurezza
spiegazione degli errori possibili
spiegazione di come effettuare il debug
spiegazione di come estendere il progetto 
Parte GitHub
Spiega in dettaglio:

come creare un account GitHub
come creare un repository
come generare un Personal Access Token
quali permessi assegnare
come configurare GitHub Pages
come ottenere l'URL pubblico
come verificare che GitHub Pages sia attivo 
Parte Python
Realizza uno script che:

selezioni immagini da una cartella
generi un ID casuale album
crei la struttura cartelle
copi le immagini
generi automaticamente la pagina HTML
carichi tutto su GitHub
effettui commit automatico
effettui push automatico
restituisca il link finale 
Parte HTML
Genera una galleria fotografica moderna con:

responsive design
grid layout
miniature cliccabili
visualizzazione fullscreen
supporto smartphone
supporto tablet
caricamento veloce 
Spiega ogni riga di HTML.
Parte CSS
Genera:

layout moderno
design professionale
responsive
dark mode
animazioni leggere 
Spiega ogni regola CSS.
Parte JavaScript
Implementa:

visualizzazione fullscreen
navigazione immagini
chiusura tramite ESC
supporto touch 
Spiega ogni riga.
Parte avanzata
Mostra come aggiungere:

password per album
data di scadenza album
compressione immagini
watermark automatico
drag & drop upload
interfaccia grafica con Tkinter
generazione QR Code del link 
Parte testing
Spiega:

test manuali
test automatici
verifica pubblicazione
verifica link 
Parte deploy
Mostra passo per passo:

primo deploy
aggiornamento album
eliminazione album
gestione errori 
Modalità di risposta
Voglio:

spiegazioni estremamente dettagliate
codice completo e funzionante
nessuna parte omessa
nessun placeholder
nessun "da completare"
nessun pseudocodice
tutorial adatto anche a chi è principiante
diagrammi ASCII quando utili
spiegazione dell'architettura generale prima di iniziare a scrivere codice la cartella con cui dovrai lavorare sarà C:\Users\marco\Desktop\IMGCOMP