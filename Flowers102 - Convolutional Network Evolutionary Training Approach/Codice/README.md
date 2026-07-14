# Oxford Flowers 102 - Classificazione con ResNet

Questo progetto implementa un sistema di classificazione delle immagini per il dataset **Oxford Flowers 102** utilizzando una rete **ResNet18** con varie tecniche di regolarizzazione e data augmentation.

## Struttura dei Notebook

Il progetto è organizzato in 5 notebook Jupyter, ciascuno focalizzato su una specifica configurazione sperimentale:

| Notebook                              | Descrizione                           | Modalità                             |
|---------------------------------------|---------------------------------------|--------------------------------------|
| **Baseline.ipynb**                    | Training senza augmentation           | `baseline`                           |
| **Basic Augmentation.ipynb**          | Training con augmentation di base     | `basic_augmentation`                 |
| **Advanced Augmentation+Mixup.ipynb** | Augmentation avanzata + MixUp         | `advanced_augmentation_mixup`        |
| **Dropath+Label Smoothing.ipynb**     | Drop Path + Label Smoothing           | `advanced_augmentation_mixup`        |
| **Train+Validation.ipynb**            | Training finale con train+val uniti   | `advanced_augmentation_mixup_merged` |

---

## Configurazioni degli Esperimenti

Ogni notebook contiene una funzione `config_experiments()` che definisce i parametri:

### Baseline
```python
CONFIG = {
    "batch_size": 64,
    "epochs": 100,
    "augmentation": 'none',
    "use_mixup": False,
    "image_size": 224,
    "initial_lr": 1e-3,
    "weight_decay": 0.01,
    "warmup_epochs": 5,
    "early_stopping_patience": 20,
    "merge_train_val": False
}
```

### Basic Augmentation
- **Augmentation**: `basic`
- Tecniche: flip orizzontale, brightness/contrast, random crop

### Advanced Augmentation + MixUp
- **Augmentation**: `advanced`
- **MixUp**: Attivato (alpha=0.2)
- Tecniche aggiuntive: RandAugment, CutOut, color jitter

### Dropath+Label Smoothing
- **Augmentation**: `advanced`
- **MixUp**: Attivato (alpha=1)
- **Label Smoothing**: Attivato (alpha=0.1)
- **Drop Path**: Attivato (alpha=0.1)
- Tecniche aggiuntive: RandAugment, CutOut, color jitter

### Train+Validation Merged
- Unisce i set di training e validation
- **Epochs**: 200-300
- Usa una porzione del test set per il monitoring

---

## Architettura del Modello

Il progetto utilizza una **ResNet18** implementata da zero con:

- **BasicBlock** con supporto per **Drop Path**
- **Dropout classico** (rate configurabile)
- **Global Average Pooling**
- **Dense layer** finale per 102 classi

### Funzione Factory
```python
create_resnet(num_classes=102, dropout_rate=0.0, drop_path_rate=0.0)
create_resnet_regularized(num_classes=102, dropout_rate=0.3, drop_path_rate=0.1)
```

---

## Tecniche di Data Augmentation

### Basic Augmentation
- Random horizontal flip
- Random brightness (±20%)
- Random contrast (0.8-1.2)
- Random crop (80-100%) e resize

### Advanced Augmentation
Tutto il basic + :
- **RandAugment** (n=2, m=5)
- **CutOut** (patch 32x32)
- Random saturation/hue

### Batch-Level Augmentation
- **MixUp**: Interpolazione tra coppie di immagini e label

---

## Training

### Ottimizzatore
- **AdamW** con weight decay
- **Warmup**: 5 epoche
- **Learning Rate**: 1e-3 o 5e-4

### Loss Function
- **CategoricalCrossentropy** con **Label Smoothing** (0.1) nei notebook avanzati

### Callbacks
- **EarlyStopping** con patience 20
- **ModelCheckpoint** per salvare il miglior modello
- **LearningRateScheduler** (cosine decay)

---

## Esecuzione su Google Colab

### Setup
1. **Caricare il notebook** su Google Colab
2. **Selezionare Runtime** → GPU (T4 o superiore consigliato)
3. Le dipendenze (TensorFlow, tensorflow_datasets) sono già disponibili su Colab

### Download Dataset
Il dataset viene scaricato automaticamente tramite `tensorflow_datasets`:
```python
train_ds, val_ds, test_ds, info = load_oxford_flowers102(merge_train_val=False)
```

### Esecuzione
1. **Run All** (`Ctrl+F9` o `Runtime → Run all`)
2. Il training mostra progress con metriche per ogni epoca
3. Grafici finali mostrano loss e accuracy

### Salvataggio Modello
I modelli vengono salvati automaticamente durante il training nella directory Colab.
Per scaricarli:
```python
from google.colab import files
files.download('best_model.keras')
```

---

## Dataset

**Oxford Flowers 102**
- 102 categorie di fiori
- ~8,189 immagini totali
- Split: train (1,020), validation (1,020), test (6,149)
Il dataset viene scaricato automaticamente da: https://www.tensorflow.org/datasets/catalog/oxford_flowers102 tramite l'API di tensorflow_datasets.

---

## Risultati Attesi

| Configurazione                | Inference Accuracy   |
|-------------------------------|----------------------|
| Baseline                      | 45.17%               |
| Basic Aug                     | 49.22%               |
| Advanced Aug + MixUp          | 50.31%               |
| Label Smoothing + Drop Path   | 55.46%               |
| Train+Validation Merged       | 76.30%               |

---

## Note

- Tutti i notebook condividono lo stesso codice base (data loading, model definition)
- La differenza principale è nella variabile `experiment_mode`
- Per replicare un esperimento: modificare `experiment_mode` all'inizio del notebook
