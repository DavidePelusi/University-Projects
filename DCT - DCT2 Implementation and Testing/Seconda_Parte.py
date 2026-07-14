import numpy as np
from scipy.fftpack import dct, idct
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk

# ---------- DCT2 e IDCT2 ----------
def dct2_fast(A):
    return dct(dct(A.T, norm='ortho').T, norm='ortho')

def idct2_fast(A):
    return idct(idct(A.T, norm='ortho').T, norm='ortho')

# ---------- Maschera ----------
def mascheraBooleana(F, d):
    """
    SPIEGAZIONE METODO:
    Questo metodo permette di creare una maschera FxF che mantiene, ponendoli ad 1,
    i coefficienti con k+l < d, dove k è l'indice di riga e l è 
    l'indice di colonna. 
    Questo perchè la DCT pone le informazioni più importanti che strutturano l'immagine, 
    ossia le basse frequenze, in alto a sinistra, mentre le informazioni più di dettaglio, ossia 
    le alte frequenze, che possono essere considerate rumore (superflue), in basso a destra.
    L'idea è quella di porre a zero i coefficienti che non soddisfano questa condizione, 
    assegnando a quelli che la soddisfano il valore 1.
    Questa maschera verrà poi utilizzata, dal metodo processing_immagine, 
    per azzerare i coefficienti ad alta frequenza, moltiplicando questa con la matrice delle 
    frequenze ottenuta dall'applicazione della DCT2, blocco per blocco.
    Restituisce un array float composto da 1 o 0.
    """

    """
    RIGHE DI CODICE:
    - np.arange(F) crea l'array [0, 1, ..., F-1].
    - np.add.outer crea una matrice 2D con somme di indici dati. 

    Ad esempio se F=3 avremo la matrice:
               l  
       [[0+0, 0+1, 0+2],
    k   [1+0, 1+1, 1+2],
        [2+0, 2+1, 2+2]]   

    - (somme_indici < d).astype(float) permette di creare la maschera booleana 
      dove, in base al valore true o false della condizione, viene assegnato il valore 
      1 o 0.
      
    Riprendendo l'esempio precedente, se d=2, la maschera sarà:
    [[1, 1, 0], 
     [1, 0, 0],
     [0, 0, 0]]
    """
    somme_indici = np.add.outer(np.arange(F), np.arange(F))
    return (somme_indici < d).astype(float)

# ---------- Processing ----------
def processing_immagine(array_immagine, F, d):
    """
    SPIEGAZIONE METODO:
    Questo metodo considera l'immagine in scala di grigi 
    (array_immagine, sottoforma di array) e divide in blocchi FxF.  
    Successivamente viene applicata la DCT2 a ciascun blocco, moltiplicando poi quest'ultimo 
    con il medesimo blocco della maschera, ottenuto con la funzione mascheraBooleana(F, d), consentendo così
    di azzerare i coefficienti ad alta frequenza (ossia quelli al di sotto della diagonale stabilita da d).  
    Infine viene applicata la IDCT2, arrotondando ogni valore all'intero più vicino, 
    mettendo a zero i valori negativi e a 255 quelli maggiori di 255, ricomponendo così l'immagine processata. 
    """
    
    """
    RIGHE DI CODICE:
    - A, L = array_immagine.shape permette di ottenere le dimensioni dell'immagine.
    - A_output e L_output rappresentano le dimensioni dell'immagine tagliata sulla base del valore F scelto dall'utente.
    - matrice_output = np.zeros((A_output, L_output), dtype=np.uint8) è l'array che conterrà tutti i blocchi processati.
    - maschera = mascheraBooleana(F, d) crea la maschera booleana che verrà utilizzata per 
      azzerare i coefficienti ad alta frequenza.
    """ 
    A, L = array_immagine.shape
    A_output = (A // F) * F
    L_output = (L // F) * F
    if A_output == 0 or L_output == 0:
        raise ValueError("F è troppo grande rispetto alle dimensioni dell'immagine.")
    matrice_output = np.zeros((A_output, L_output), dtype=np.uint8)
    maschera = mascheraBooleana(F, d)
    
    """
    RIGHE DI CODICE:
    I due for che seguono permettono di scorrere tutti i blocchi e: 
    - blocco = array_immagine[i:i+F, j:j+F].astype(float) permette di estrarre il blocco FxF. 
    - coeff = dct2_fast(blocco) e coeff *= maschera, calcolano la DCT2 sul blocco azzerando le 
      componenti ad alta frequenza.
    - ricostruzione = idct2_fast(coeff) applica la IDCT2 al fine di ricostruire il blocco processato.
    - ricostruzione = np.rint(ricostruzione) arrotonda i valori del blocco all'intero più vicino.
    - ricostruzione = np.clip(ricostruzione, 0, 255).astype(np.uint8) pone i valori negativi a 0 e 
      taglia quelli maggiori di 255 a 255.  
    - matrice_output[i:i+F, j:j+F] = ricostruzione copia il blocco processato nella mattrice che 
      conterrà l'immagine compressa.
    """
    for i in range(0, A_output, F):
        for j in range(0, L_output, F):
            blocco = array_immagine[i:i+F, j:j+F].astype(float)
            coeff = dct2_fast(blocco)
            coeff *= maschera
            ricostruzione = idct2_fast(coeff)
            ricostruzione = np.rint(ricostruzione)  
            ricostruzione = np.clip(ricostruzione, 0, 255).astype(np.uint8)
            matrice_output[i:i+F, j:j+F] = ricostruzione
    return matrice_output, A_output, L_output

# ---------- Interfaccia Grafica ----------
class App:
    """
    La classe App rappresenta l'interfaccia grafica dell'applicazione, in particolare implementa tre funzioni:
    - init è il costruttore che inizializza l'interfaccia, creando i bottoni e le etichette, dunque le componenti fisiche e visibili.
    - load_image permette di caricare un'immagine .bmp in scala di grigio dal filesystem.  
    - process_and_show permette di processare l'immagine caricata richiamando il metodo processing_immagine,
      mostrando poi il risultato in una nuova finestra di confronto tra l'immagine originale e quella processata.
    """

    def __init__(self, master):
        self.master = master
        master.title("Elaboratore DCT2")

        frm = tk.Frame(master)
        frm.pack(padx=8, pady=8)

        btn_load = tk.Button(frm, text="Scegli immagine .bmp", command=self.caricamento_immagine)
        btn_load.grid(row=0, column=0, sticky="w")

        tk.Label(frm, text="F (dimensione blocco):").grid(row=1, column=0, sticky="w", pady=(8,0))
        self.entry_F = tk.Entry(frm, width=6)
        self.entry_F.insert(0, "8")
        self.entry_F.grid(row=1, column=1, sticky="w", padx=(4,0), pady=(8,0))

        tk.Label(frm, text="d (soglia, 0..2F-2):").grid(row=2, column=0, sticky="w")
        self.entry_d = tk.Entry(frm, width=6)
        self.entry_d.insert(0, "6")
        self.entry_d.grid(row=2, column=1, sticky="w", padx=(4,0))

        btn_proc = tk.Button(frm, text="Processa e mostra", command=self.adattamentoImmagine_e_stampa)
        btn_proc.grid(row=3, column=0, columnspan=2, pady=(8,0))

        # area per immagini
        self.img_frame = tk.Frame(master)
        self.img_frame.pack(padx=8, pady=8)

        self.left_label = tk.Label(self.img_frame)
        self.left_label.pack(side="left", padx=4)
        self.right_label = tk.Label(self.img_frame)
        self.right_label.pack(side="left", padx=4)

        self.loaded_image = None
        self.loaded_path = None
        self.result_image = None

    def caricamento_immagine(self):
        path = filedialog.askopenfilename(filetypes=[("Bitmap", "*.bmp"), ("All files", "*.*")])
        if not path:
            return
        try:
            img = Image.open(path)
            # forziamo scala di grigio
            img = img.convert("L")  
            self.loaded_image = img
            self.loaded_path = path
            # mostra preview dell'immagine
            preview = img.copy()
            preview.thumbnail((400,400))
            self.tk_orig = ImageTk.PhotoImage(preview)
            self.left_label.config(image=self.tk_orig)
            self.right_label.config(image='')
        except Exception as e:
            messagebox.showerror("Errore", f"Impossibile aprire l'immagine:\n{e}")

    def adattamentoImmagine_e_stampa(self):
        if self.loaded_image is None:
            messagebox.showwarning("Nessuna immagine", "Scegli prima un'immagine .bmp in scala di grigio.")
            return
        try:
            F = int(self.entry_F.get())
            d = int(self.entry_d.get())
        except ValueError:
            messagebox.showerror("Parametri non validi", "F e d devono essere interi.")
            return
        if F <= 0:
            messagebox.showerror("F non valido", "F deve essere > 0.")
            return
        if not (0 <= d <= (2*F - 2)):
            messagebox.showerror("d non valido", f"d deve essere compreso tra 0 e {2*F-2}.")
            return

        arr = np.array(self.loaded_image)
        try:
            result_arr, H2, W2 = processing_immagine(arr, F, d)
        except Exception as e:
            messagebox.showerror("Errore di processamento", str(e))
            return

        # Ritaglia porzione processata
        orig_crop = Image.fromarray(arr[:H2, :W2])
        result_img = Image.fromarray(result_arr)

        #Image.fromarray(arr).save("debug_originale.bmp")
        #Image.fromarray(result_arr).save("debug_processata.bmp")

        # Apri nuova finestra per il confronto
        win = tk.Toplevel(self.master)
        win.title("Confronto Originale vs Processata")

        # Eventuale ridimensionamento
        max_width = 800
        max_height = 600
        scale = min(max_width / (orig_crop.width * 2), max_height / orig_crop.height, 1.0)
        if scale < 1.0:
            new_w = int(orig_crop.width * scale)
            new_h = int(orig_crop.height * scale)
            orig_crop = orig_crop.resize((new_w, new_h), Image.NEAREST)
            result_img = result_img.resize((new_w, new_h), Image.NEAREST)

        # Converti per Tkinter
        tk_orig = ImageTk.PhotoImage(orig_crop)
        tk_res = ImageTk.PhotoImage(result_img)

        # Frame per le due immagini con label sopra
        frame_orig = tk.Frame(win)
        frame_orig.pack(side="left", padx=10, pady=10)
        tk.Label(frame_orig, text="Originale", font=("Arial", 14, "bold")).pack()
        lbl_orig = tk.Label(frame_orig, image=tk_orig)
        lbl_orig.image = tk_orig
        lbl_orig.pack()

        frame_res = tk.Frame(win)
        frame_res.pack(side="left", padx=10, pady=10)
        tk.Label(frame_res, text=f"Processata", font=("Arial", 14, "bold")).pack()
        lbl_res = tk.Label(frame_res, image=tk_res)
        lbl_res.image = tk_res
        lbl_res.pack()

        # Pulsante per salvare l'immagine processata
        def salva_immagine():
            save_path = filedialog.asksaveasfilename(
                defaultextension=".bmp",
                filetypes=[("Bitmap", "*.bmp"), ("PNG", "*.png"), ("JPEG", "*.jpg"), ("Tutti i file", "*.*")]
            )
            if save_path:
                try:
                    # Salva l'immagine processata con la dimensione originale processata
                    Image.fromarray(result_arr).save(save_path)
                    messagebox.showinfo("Salvataggio riuscito", f"Immagine salvata in:\n{save_path}")
                except Exception as e:
                    messagebox.showerror("Errore salvataggio", str(e))

        btn_salva = tk.Button(win, text="Salva immagine processata", command=salva_immagine)
        btn_salva.pack(side="bottom", pady=10)


# ---------- Main ----------
if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()
