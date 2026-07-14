import numpy as np
import matplotlib.pyplot as plt
from scipy.fftpack import dct, idct
import time

# ---------- DCT e DCT2 Manuale ----------
def dct_manuale(x):
    # Otteniamo la lunghezza del vettore 
    N = len(x)
    # Inizializziamo il vettore per l'output della DCT 
    risultati = np.zeros(N)
    # Scorriamo le frequenze
    for k in range(N):
        # Inizializziamo la variabile per la sommatoria
        sum_val = 0
        # Scorriamo tutte le componenti per calcolare il contributo alla frequenza k-esima 
        for n in range(N):
            # Formula della DCT
            sum_val += x[n] * np.cos(np.pi * k * (2 * n + 1) / (2 * N))
        # Introduzione ed applicazione del coefficiente di normalizzazione (denominatore w^k*w^k della formula)
        """
        Introduciamo il coefficiente di normalizzazione 
        per evitare che i valori diventino troppo grandi o troppo piccoli rispetto all'input.
        """
        risultati[k] = sum_val * (np.sqrt(2 / N) if k != 0 else np.sqrt(1 / N))
    return risultati

def dct2_manuale(A):
    """
    Per implementare la DCT2, come visto in classe, è necessario applicare la DCT operando prima sulle righe e poi sulle colonne della matrice.
    """
    N = A.shape[0]
    B = np.zeros_like(A, dtype=float)
    # Applica DCT alle righe
    for i in range(N):
        B[i, :] = dct_manuale(A[i, :])
    # Applica DCT alle colonne
    for j in range(N):
        B[:, j] = dct_manuale(B[:, j])
    return B

# ---------- DCT2 libreria SciPy ---------
def dct2_fast(A):
    """
    SciPy applica solo la DCT, dunque per applicare la DCT2, 
    similmente alla versione manuale, dct(A.T, norm='ortho') permette di applicare la DCT sulle colonne, 
    successivamente dct(A.T, norm='ortho').T, riporta alla matrice originaleconsentendo il calcolo della DCT sulle righe.
    
    Trasposizione → DCT sulle colonne → Trasposizione → DCT sulle righe

    norm='ortho' permette di rendere la trasfromazione ortogonale ed equivale all'uso coefficiente di normalizzazione visto 
    nella versione manuale. 
    """
    return dct(dct(A.T, norm='ortho').T, norm='ortho')

# ---------- Valutazione correttezza implementazione DCT e DCT2 Manuale e Scipy ----------
def dct_correttezza():
        """
        Testiamo la correttezza della DCT2 e della DCT come richiesto sul blocco 8x8 e sulla sua prima riga.
        """
        # Test blocco 8×8 
        blocco = np.array([
            [231, 32, 233, 161, 24, 71, 140, 245],
            [247, 40, 248, 245, 124, 204, 36, 107],
            [234, 202, 245, 167, 9, 217, 239, 173],
            [193, 190, 100, 167, 43, 180, 8, 70],
            [11, 24, 210, 177, 81, 243, 8, 112],
            [97, 195, 203, 47, 125, 114, 165, 181],
            [193, 70, 174, 167, 41, 30, 127, 245],
            [87, 149, 57, 192, 65, 129, 178, 228]
        ], dtype=float)
        
        # Risultato atteso dalla DCT2
        dct2_aspettato = np.array([
            [1.11e+03, 4.40e+01, 7.59e+01, -1.38e+02, 3.50e+00, 1.22e+02, 1.95e+02, -1.01e+02],
            [7.71e+01, 1.14e+02, -2.18e+01, 4.13e+01, 8.77e+00, 9.90e+01, 1.38e+02, 1.09e+01],
            [4.48e+01, -6.27e+01, 1.11e+02, -7.63e+01, 1.24e+02, 9.55e+01, -3.98e+01, 5.85e+01],
            [-6.99e+01, -4.02e+01, -2.34e+01, -7.67e+01, 2.66e+01, -3.68e+01, 6.61e+01, 1.25e+02],
            [-1.09e+02, -4.33e+01, -5.55e+01, 8.17e+00, 3.02e+01, -2.86e+01, 2.44e+00, -9.41e+01],
            [-5.38e+00, 5.66e+01, 1.73e+02, -3.54e+01, 3.23e+01, 3.34e+01, -5.81e+01, 1.90e+01],
            [7.88e+01, -6.45e+01, 1.18e+02, -1.50e+01, -1.37e+02, -3.06e+01, -1.05e+02, 3.98e+01],
            [1.97e+01, -7.81e+01, 9.72e-01, -7.23e+01, -2.15e+01, 8.13e+01, 6.37e+01, 5.90e+00]
        ])
        
        # Test DCT2 custom
        risultato_manuale = dct2_manuale(blocco)
        risultato_libreria = dct2_fast(blocco)
        
        print("Test DCT2:")
        print(f"DCT2 manuale:\n{risultato_manuale}")
        print(f"DCT2 fast (scipy):\n{risultato_libreria}")
        print(f"Risultato aspettato:\n{dct2_aspettato}")
        
        # Test DCT 1D sulla prima riga
        primaRiga = blocco[0, :]
        dct1_aspettato = np.array([4.01e+02, 6.60e+00, 1.09e+02, -1.12e+02, 6.54e+01, 1.21e+02, 1.16e+02, 2.88e+01])
        
        risultato_manuale_DCT = dct_manuale(primaRiga)
        
        print(f"\nTest DCT:")
        print(f"Input: {primaRiga}")
        print(f"DCT manuale: {risultato_manuale_DCT}")
        print(f"Risultato aspettato: {dct1_aspettato}")

# ---------- Grafici complessità ----------
def grafico():
    # Dimensioni delle matrici NxN
    sizes = [8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192]  
    sizes2 = [8, 16, 32, 64, 128, 256]  

    manual_times = []
    fast_times = []

    # Misurazione tempi
    for N in sizes:
        A = np.random.rand(N, N)
        start = time.time()
        dct2_fast(A)
        fast_times.append(time.time() - start)
    
    for N in sizes2:
        A = np.random.rand(N, N)
        start = time.time()
        dct2_manuale(A)
        manual_times.append(time.time() - start)
        

    # Calcolo logaritmo per regressione lineare
    log_sizes = np.log(sizes)
    log_sizes2 = np.log(sizes2)
    log_manual = np.log(manual_times)
    log_fast = np.log(fast_times)

    # Fit lineare in scala log-log 
    coeffs_manual = np.polyfit(log_sizes2, log_manual, deg=1)
    coeffs_fast = np.polyfit(log_sizes, log_fast, deg=1)

    # Estrai gli esponenti stimati, coefficiente angolare della retta
    exp_manual = coeffs_manual[0]
    exp_fast = coeffs_fast[0]

    # Stampa in console
    print(f"Esponente stimato per DCT2 manuale: ~ N^{exp_manual:.2f}")
    print(f"Esponente stimato per DCT2 fast: ~ N^{exp_fast:.2f}")

    # Grafico DCT2 manuale vs DCT2 fast
    plt.figure(figsize=(10, 6))
    plt.plot(sizes, manual_times, label=f'DCT2 manuale (~N^{exp_manual:.2f})', marker='o')
    plt.plot(sizes, fast_times, label=f'DCT2 fast (scipy) (~N^{exp_fast:.2f})', marker='s')
    plt.yscale('log')
    plt.xlabel('Dimensione matrice N×N')
    plt.ylabel('Tempo di esecuzione (s)')
    plt.title('Tempi DCT2 manuale + Stima esponente di crescita')
    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    plt.show()

    """
    # Grafico DCT2 manuale
    plt.figure(figsize=(10, 6))
    plt.plot(sizes2, manual_times, label=f'DCT2 manuale (~N^{exp_manual:.2f})', marker='o')
    plt.plot(sizes, fast_times, label=f'DCT2 fast (scipy) (~N^{exp_fast:.2f})', marker='s')
    plt.yscale('log')
    plt.xlabel('Dimensione matrice N×N')
    plt.ylabel('Tempo di esecuzione (s)')
    plt.title('Tempi DCT2 manuale + Stima esponente di crescita')
    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    plt.show()

    
    # Grafico DCT2 fast
    plt.figure(figsize=(10, 6))
    plt.plot(sizes, fast_times, label=f'DCT2 fast (scipy) (~N^{exp_fast:.2f})', marker='s', color='orange')
    plt.yscale('log')
    plt.xlabel('Dimensione matrice N×N')
    plt.ylabel('Tempo di esecuzione (s)')
    plt.title('Tempi DCT2 fast (scipy) + Stima esponente di crescita')
    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    plt.show()
    """

# ---------- Main ----------
def main():
    dct_correttezza()
    grafico()

if __name__ == "__main__":
    main()