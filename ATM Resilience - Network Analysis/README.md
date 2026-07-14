Cognome: Pelusi - Nome: Davide - Matricola: 866082

# Analisi della Rete Tramviaria ATM di Milano

Progetto di **Network Analysis** applicata alla rete tramviaria dell'Azienda Trasporti Milanesi (ATM). Il progetto comprende un notebook Jupyter con l'analisi completa e una dashboard interattiva per esplorare e simulare la resilienza della rete.

**Autore:** Davide Pelusi — Matricola 866082

---

## Struttura del Progetto

```
Consegna Progetto - Pelusi Davide 866082/
│
├── ATM/                              # Dati GTFS sorgente
│   ├── routes.txt                    # Definizione delle linee
│   ├── trips.txt                     # Corse programmate
│   ├── stops.txt                     # Fermate con coordinate GPS
│   ├── stop_times.txt                # Orari di arrivo per ogni corsa
│   ├── shapes.txt                    # Geometrie dei percorsi
│   ├── calendar.txt                  # Calendario del servizio
│   ├── calendar_dates.txt            # Eccezioni al calendario
│   ├── transfers.txt                 # Trasferimenti tra fermate
│   ├── feed_info.txt                 # Metadati del feed GTFS
│   └── agency.txt                    # Informazioni sull'agenzia
│
├── ATM-TramSystemAnalysis.ipynb  # Notebook di analisi (versione consegna)
│
├── Relazione-Pelusi Davide 866082.pdf
│
├── Presentazione-Pelusi Davide 866082.pdf
│
└── Dimostratore/                     # Dashboard interattiva
    ├── index.html                    # Pagina principale
    ├── styles.css                    # Design system
    ├── app.js                        # Logica applicativa
    ├── line-colors.js                # Palette colori per linea
    ├── preprocess_data.py            # Script di pre-processing
    └── data/                         # JSON generati dallo script
        ├── nodes.json                # 334 fermate con metriche
        ├── edges.json                # 387 archi con attributi
        ├── walking_edges.json        # 42 archi pedonali
        ├── lines.json                # 17 linee tram
        ├── resilience.json           # Curve di resilienza
        ├── network_stats.json        # Proprietà globali
        └── communities.json          # 20 comunità Louvain
```

---

## 1. Notebook di Analisi

### Requisiti

- **Python 3.10+**
- Librerie: `igraph`, `pandas`, `numpy`, `matplotlib`, `seaborn`, `scipy`

```bash
pip install python-igraph pandas numpy matplotlib seaborn scipy
```

### Come Eseguire

1. Aprire `Consegna Progetto - Pelusi Davide 866082/ATM-TramSystemAnalysis.ipynb` con Jupyter Notebook o JupyterLab
2. Assicurarsi che la cartella `ATM/` con i dati GTFS sia presente nella directory padre del notebook
3. Eseguire tutte le celle in ordine (**Run All**)

> **Nota:** Il file `stop_times.txt` è ~327 MB. Il notebook lo carica in chunk da 200.000 righe per ottimizzare la memoria.

### Contenuto del Notebook

Il notebook è strutturato in 8 sezioni principali:

| Sezione | Contenuto | Output Principali |
|---------|-----------|-------------------|
| **1. Data Loading & Graph Construction** | Costruzione del grafo da dati GTFS. Filtro linee tram (`route_type == 0`), selezione trip rappresentativi, costruzione nodi e archi pesati per tempo di percorrenza | Grafo: 334 nodi, 387 archi, 17 linee, 145 interscambi |
| **2. Network Visualization** | Visualizzazione geografica (coordinate GPS) e force-directed (Kamada-Kawai) | Mappe con fermate colorate per linea, interscambi evidenziati |
| **3. Network Properties** | Proprietà globali, distribuzione dei gradi, test small-world con ensemble di 100 grafi Erdős-Rényi | Densità: 0.007, Clustering: 0.1513, Diametro: 64, σ = 7.42 (small-world ✓) |
| **4. Centrality Analysis** | Betweenness, Closeness, Eigenvector, PageRank per nodi. Edge betweenness e matrice di rischio per archi | Top hub: Cordusio M1 (betweenness = 1.0), 54 archi ad alto rischio |
| **5. Community Detection** | Metodo Louvain per rilevamento comunità | 20 comunità, modularità Q = 0.87 |
| **6. Resilience Assessment** | Simulazione di attacchi random, per betweenness e per degree. Identificazione punti di articolazione e bridge | 143 punti di articolazione (42.8%), 133 bridge (34.4%) |
| **7. Shared Corridor & Hub Analysis** | Analisi dei corridoi condivisi da più linee e classificazione hub per numero di linee servite | 145 archi con 2+ linee (37.5%), max 4 linee condivise |
| **8. Walkability Buffer Analysis** | Grafo augmentato con archi pedonali (< 350m tra linee diverse), simulazione hub destruction con e senza walkability, mappa delle dead zone | 42 archi pedonali, rebound fino a +132%, 273 dead zones (81.7%) |

---

## 2. Dashboard Interattiva (Dimostratore)

### Requisiti

- **Python 3.10+** (solo per il pre-processing)
- Librerie Python: `igraph`, `pandas`, `numpy`
- Un **browser web** moderno (Chrome, Firefox, Safari, Edge)
- **Nessun framework** necessario — è una single-page application statica

### Pre-processing dei Dati

I dati JSON necessari sono presenti nella cartella `Dimostratore/data/`. Se si vogliono rigenerare i dati:

```bash
cd Dimostratore/
pip install python-igraph pandas numpy
python preprocess_data.py
```

Lo script legge i dati GTFS dalla cartella `ATM/`, replica l'intera pipeline del notebook e genera 7 file JSON con tutte le metriche.

### Come Avviare la Dashboard

```bash
cd Dimostratore/
python -m http.server 8080
```

Poi aprire nel browser: **http://localhost:8080**

> **Nota:** È necessario un server HTTP locale perché i browser non caricano file JSON tramite `file://` per ragioni di sicurezza (CORS).

### Guida ai Tre Tab

#### Tab 1 — Esplora la Rete

Mappa interattiva della rete tramviaria con pannello laterale di controllo.

**Filtri per Linea:**
- Selezionare/deselezionare le linee tram (T1–T33) tramite le checkbox nel pannello sinistro
- I bottoni "Tutte" e "Nessuna" permettono la selezione rapida

**Layer di Visualizzazione** (selezionabili dal pannello sinistro):

| Layer | Cosa Mostra |
|-------|-------------|
| **Standard** | Colore per linea, interscambi evidenziati in rosso |
| **Centralità Betweenness** | Dimensione nodo proporzionale alla betweenness, colore gradient rosso–giallo–blu |
| **Comunità Louvain** | Nodi colorati per comunità di appartenenza (20 comunità) |
| **Corridoi Condivisi** | Spessore arco proporzionale al numero di linee che lo percorrono |
| **Vulnerabilità Strutturale** | Punti di articolazione e bridge evidenziati in rosso |
| **Walkability Buffer** | Archi pedonali tratteggiati in verde, dead zones in rosso |

**Interazione con la Mappa:**
- **Click su una fermata:** popup con nome, linee servite, metriche di centralità, comunità, walkability score, e tag (punto di articolazione / dead zone)
- **Click su un arco:** popup con fermate connesse, tempo di percorrenza, edge betweenness, flag bridge
- **Hover:** tooltip con il nome della fermata

#### Tab 2 — Simulazione Resilienza

Simulazione interattiva della frammentazione della rete sotto diversi scenari di attacco.

**Controlli:**
- **Strategia di attacco:** Random (ordine casuale), Betweenness (hub più centrali prima), Degree (nodi con più connessioni prima)
- **Slider "Rimossi":** trascina per rimuovere progressivamente le fermate
- **Bottone ▶:** avvia un'animazione automatica (rimuove una fermata ogni 600ms)
- **Toggle "Walkability Buffer":** attiva/disattiva la rete augmentata con archi pedonali

**Cosa Mostra:**
- La **mappa a sinistra** mostra la rete che si frammenta in tempo reale (fermate rimosse segnate con ❌, archi disconnessi scompaiono)
- I **grafici a destra** mostrano le curve di Efficienza Globale Normalizzata e dimensione della Componente Principale (LCC) vs percentuale di nodi rimossi
- Le **stat cards** mostrano efficienza residua, numero di componenti, LCC, e rebound walkability
- Con il toggle walkability attivo, i grafici sovrappongono le curve tram+walk (in verde) per ogni strategia

#### Tab 3 — Statistiche di Rete

Panoramica quantitativa delle proprietà della rete.

**Sezioni:**
1. **Proprietà Globali:** 14 cards con nodi, archi, densità, grado medio, diametro, clustering, efficienza globale, comunità, punti di articolazione, bridge, ecc.
2. **Test Small-World:** 7 cards con C reale/random, L reale/random, γ, λ, σ
3. **Distribuzione dei Gradi:** bar chart interattivo
4. **Top 15 Fermate per Centralità:** tabella ordinabile per colonna. Click su una fermata per evidenziarla sulla mappa (tab 1)
5. **Top 20 Corridoi Critici:** tabella con edge betweenness e flag bridge

---

## Dati GTFS

I dati sorgente provengono dal feed GTFS ufficiale di ATM Milano, disponibile su [MobilityDatabase](https://mobilitydatabase.org/feeds/gtfs/mdb-2666). Il notebook filtra automaticamente le sole linee tramviarie (`route_type == 0`) dalle 17 linee attive.

---

## Risultati Principali

| Metrica | Valore |
|---------|--------|
| Fermate (nodi) | 334 |
| Connessioni (archi) | 387 |
| Linee tram | 17 |
| Interscambi (2+ linee) | 145 |
| Densità | 0.007 |
| Clustering Coefficient | 0.1513 |
| Diametro | 64 hops |
| Small-World σ | 7.42 |
| Comunità Louvain | 20 (Q = 0.87) |
| Punti di articolazione | 143 (42.8%) |
| Bridge | 133 (34.4%) |
| Archi pedonali (< 350m) | 42 |
| Dead zones | 273 (81.7%) |
| Max rebound walkability | +132% (Cordusio M1) |
