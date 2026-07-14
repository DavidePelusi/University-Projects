import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla
from scipy.io import mmread
import time
from scipy.sparse.linalg import svds
import sys
import os
from pathlib import Path
BASE_DIR = Path(__file__).parent 

""""
La libreria permette l'esecuzione dei seguenti metodi iterativi di risoluzione di sistemi lineari:
    - Metodo Jacobi 
    - Metodo Gauss-Seidel
    - Metodo gradiente
    - Metodo gradiente coniugato
"""""

# ---------- Lettura matrice da file ----------
def lettura_Matrice(filename):
    # Legge una matrice sparsa dal file .mtx 
    matrice = mmread(filename).tocsr()
    return matrice

# ---------- Valutazione condizionamento ----------
def condizionamento(A, norma=None, k=10):
    """
    Calcola il numero di condizionamento della matrice A nella norma 2 (spettrale).
    Funziona sia per matrici dense che sparse.

    Parametri:
    - A: matrice (densa)

    Ritorna:
    - Numero di condizionamento reale (σ_max / σ_min)
    """

    # Calcola i k valori singolari
    u, s, vt = svds(A, k=min(k, min(A.shape)-1))
            
    # Il numero di condizione è il rapporto tra il max e min valore singolare (che coincidono con gli autovalori nel caso di matrice SPD)
    cond_num = s.max() / s.min()
    return cond_num

def interpreta_condizionamento(cond_num):
    """
    Fornisce un'interpretazione qualitativa del numero di condizione
    """
    if np.isinf(cond_num):
        return "Matrice singolare (non invertibile)"
    elif np.isnan(cond_num):
        return "Valore non valido"
    elif cond_num < 1e2:
        return "Ben condizionata"
    elif cond_num < 1e4:
        return "Moderatamente condizionata"
    elif cond_num < 1e12:
        return "Mal condizionata"
    else:
        return "Estremamente mal condizionata (quasi singolare)"

# ---------- Controlli Matrice ----------
def controlli_Matrice(A):
    print("-----------------------Info-------------------------")
    # Controllo se è simmetrica, .nnz è un attributo delle matrici sparse che rappresenta il numero di elementi non-zero
    if (A != A.T).nnz == 0:
        print(" La matrice è simmetrica.")
    else:
        print(" Attenzione! La matrice non è simmetrica.")

    # Controllo se è definita positiva
    eigvals = np.linalg.eigvalsh(A.toarray())  # Converti in array denso per il calcolo
    # Controllo se tutti gli autovalori sono positivi, eigvalsh calcola gli autovalori di una matrice simmetrica 
    # (numeri tali per cui Av = autovalorev con v!=0)
    if np.all(eigvals > 0):
        print(" La matrice è definita positiva.")
    else:
        print(" Attenzione! La matrice non è definita positiva.")

    # Controllo dominanza diagonale
    diagonal = np.abs(A.diagonal())
    off_diagonal_sum = np.sum(np.abs(A), axis=1) - diagonal
    if np.all(diagonal >= off_diagonal_sum):
        print(" La matrice è a dominanza diagonale.")
    else:
        print(" Attenzione! La matrice non è a dominanza diagonale.")
    
    # Controllo condizionamento
    cond = condizionamento(A)
    print(f" Numero di condizione: {cond}")
    print(f" Interpretazione condizionamento: {interpreta_condizionamento(cond)}")
    print("----------------------------------------------------\n")

def info_matrice_mtx(file_path):
    """
    Legge un file .mtx e restituisce dimensione, numero di elementi non nulli
    e percentuale di sparsità della matrice.
    """
    # Leggi la matrice dal file .mtx
    matrice = lettura_Matrice(file_path)
    
    # Assicurati che sia una matrice sparsa
    matrice = matrice.tocsr() if not hasattr(matrice, "nnz") else matrice

    # Dimensioni
    righe, colonne = matrice.shape
    
    # Numero di elementi non nulli
    nnz = matrice.nnz
    
    # Percentuale di sparsità
    totale_elementi = righe * colonne
    percentuale_sparsa = 100 * (1 - nnz / totale_elementi)
    
    print(f"righe: {righe}, colonne: {colonne}, nnz: {nnz}, sparsità: {percentuale_sparsa:.2f}%")

# ---------- Scelta file di matrice specifico ----------
def inserimento_File_Matrice():
    #Opzione per l'inserimento della matrice da file qualora non si volessero utilizzare le matrici date
    file_name = input("Inserisci il nome del file di riferimento: ")

    # Costruisce il percorso relativo alla directory del progetto
    progetto_dir = os.path.dirname(os.path.abspath(__file__))  # directory del file python corrente
    file_path = os.path.join(progetto_dir, file_name)

    try:
        with open(file_path, 'r') as file:
            contenuto = file.read()
    except FileNotFoundError:
        print("File non trovato.")
    return file_path

# ---------- Inserimento matrice da terminale ----------
def inserimento_Matrice_Terminale():
    righe = int(input("Inserisci il numero di righe: "))
    matrice = []

    print("Inserisci i valori riga per riga, separati da spazi:")
    for _ in range(righe):
        riga = list(map(float, input().split()))
        matrice.append(riga)

    print("Inserisci i valori, del vettore x esatto, separati da spazi:") 
    values = np.array(list(map(float, input().split())))

    print("Inserisci i valori, del vettore b, separati da spazi:") 
    values2 = np.array(list(map(float, input().split())))

    print("Inserisci il numero massimo di iterazioni: ")
    max_iter = input()

    #print("Matrice inserita:")
    #for riga in matrice:
    #    print(riga)
    return values2, values, sp.csr_matrix(np.array(matrice), max_iter)

def inserimento_Matrice_Terminale_Con_Parametri():
    righe = int(input("Inserisci il numero di righe: "))
    matrice = []

    print("Inserisci i valori riga per riga, separati da spazi:")
    for _ in range(righe):
        riga = list(map(float, input().split()))
        matrice.append(riga)

    print("Inserisci i valori, del vettore x esatto, separati da spazi:") 
    x_esatto = np.array(list(map(float, input().split())))

    print("Inserisci i valori, del vettore b, separati da spazi:") 
    b = np.array(list(map(float, input().split())))

    print("Inserisci il numero massimo di iterazioni: ")
    max_iter = input()

    print("Inserisci la tolleranza voluta nella forma 1e-*: ")
    tol = input()

    #print("Matrice inserita:")
    #for riga in matrice:
    #    print(riga)
    return tol, max_iter, b, x_esatto, sp.csr_matrix(np.array(matrice))

# ---------- Implementazione dei metodi iterativi ----------
def jacobi(A, b, tol, max_iter):
    
    """
    Il metodo di Jacobi è un metodo iterativo per la risoluzione di sistemi lineari.
    Si basa sulla decomposizione della matrice A nella somma di una matrice diagonale D e una matrice residua R.
    Ogni nuova iterazione usa solo i valori dell'iterazione precedente.

    Nel metodo di Jacobi per l'appunto, la matrice A è vista come A = D + R dove:
        - R è la matrice triangolare inferiore e superiore di A.
        - D è la matrice diagonale di A.

    L'aggiornamento della soluzione approssimata k+1 può essere espresso come:
        x(k+1) = (b - R @ x(k)) / D
    """

    # Dimensione della matrice A
    n = A.shape[0]
    # Inizializzazione del vettore x nullo
    x = np.zeros(n)

    # Estrazione della matrice diagonale D e della matrice R
    D = A.diagonal()
    R = A - sp.diags(D)
   

    # Iterazioni del metodo di Jacobi
    for k in range(max_iter):
        # R@x calcola il prodotto matrice-vettore
        x_new = (b - R @ x) / D
    
        #Controllo delle convergenza 
        if np.linalg.norm(A @ x_new - b) / np.linalg.norm(b) < tol:
            return x_new, k + 1
        # Aggiornamento del vettore x nel caso di non convergenza e iterazione rimanenti maggiore di zero
        x = x_new
    
    print("Il metodo di Jacobi non converge entro il numero massimo di iterazioni.")
    # Se non converge, restituisce la soluzione migliore trovata
    return x, max_iter

def gauss_seidel(A, b, tol, max_iter):
    """
    Nel metodo di Gauss-Seidel, la matrice A è decomposta e dunque vista come A = L + D + U dove:
        - L è la matrice triangolare inferiore di A.
        - U è la matrice triangolare superiore di A.
        - D è la matrice diagonale di A.

    L'aggiornamento della soluzione approssimata k+1 può essere espresso come:
        x(k+1) = (b - (sum1 - sum2)x(k)) / A[i, i] 
        dove:
        sum1 = Somma dei termini inferiori (L + D)
        sum2 = Somma dei termini superiori (U)
    
    A differenza di Jacobi, dove nuova iterazione usa solo i valori dell'iterazione precedente, Gauss Siedel 
    usa i valori nuovi già aggiornati (x(k+1)) per gli indici j<i, e i valori vecchi (x(k)) per quelli j>i .
    """

    # Dimensione del sistema 
    n = len(b)
    # Inizializzazione del vettore x nullo
    x = np.zeros(n)

    # Norma del termine noto
    b_norm = np.linalg.norm(b)

    # Gestisco il caso in cui b sia il vettore nullo
    if b_norm == 0:
        return x, 0
    
    # Estraggo la diagonale di A
    diag = np.array(A.diagonal())
    
    # Ciclo principale
    iterazioni = 0
    
    # Converto A in un formato array per efficienza
    if not isinstance(A, np.ndarray):
        A_array = A.toarray()
    else:
        A_array = A
    
    for k in range(max_iter):
        iterazioni = k + 1
        
        # Iterazioni del metodo di Gauss-Seidel
        for i in range(n):
            # Calcolo il prodotto (scalare) riga-vettore: A[i,:] * x -> sommatoria j=1..n (aij*xj)
            row_dot = A_array[i, :].dot(x) 
            # Sottraggo il contributo dell'elemento diagonale di modo da considerare solo le somme aij*xj con j!=i, 
            # escludendo A[i,i]*x[i] -> sommatoria j=1..n con j!=i (aij*xj) 
            row_dot -= diag[i] * x[i] 
            # Aggiorno x[i] (diag[i] è A[i,i]) -> 1/A[i,i] * (bi - sommatoria j=1..n con j!=i (aij*xj))
            x[i] = (b[i] - row_dot) / diag[i]
        
        # Calcolo il residuo: r = b - Ax per verificare la condizione di arresto
        r = b - A.dot(x)
        
        # Calcolo la norma relativa del residuo
        error_norm = np.linalg.norm(r) / b_norm
        
        # Verifico la condizione di arresto
        if error_norm < tol:
            return x, iterazioni

    print("Il metodo di Gauss-Seidel non converge entro il numero massimo di iterazioni.")
    # Se non converge, restituisce la soluzione migliore trovata
    return x, iterazioni

def gradiente(A, b, tol, max_iter):
    """"
    Il metodo del gradiente è basato sull'ottimizzazione del gradiente, dove ad ogni iterazione 
    aggiorniamo la soluzione nella direzione opposta al gradiente della funzione obiettivo (ossià la direzione di massima crescita).
    Questo è l'aggiornamento della soluzione approssimata k+1

        x(k+1) = x(k) + alpha(k) *r(k)

    In particolar abbiamo che:
        - alpha(k) è il passo ottimale, scelto in modo da minimizzare l'errore in ogni iterazione.
        - r(k) è il residuo (direzione di massima discesa), valutiamo quanto la soluzione ottenuta si disconta da quella ottimale.
        - x(k) rappresenta la soluzione approssimata corrente.
    
    L'idea alla base è di calcolare il passo ottimale alpha(k) che indica quanto muoversi nella direzione di discesa r(k).
    """

    # Inizializzazione del vettore soluzione
    x = np.zeros(len(b))
    # Calcolo del residuo iniziale
    r = b - A @ x

    for k in range(max_iter):
        # Calcolo del passo ottimale
        alpha = (r @ r) / (r @ (A @ r))
        # Nuova soluzione approssimata
        x_new = x + alpha * r
        # Aggiornamento del residuo sulla base della soluzione approssimata appena trovata
        r_new = b - A @ x_new

        #Controllo delle convergenza 
        if np.linalg.norm(r_new) / np.linalg.norm(b) < tol:
            return x_new, k + 1
        # Aggiornamento del vettore x e del residuio nel caso di non convergenza e iterazione rimanenti maggiori di zero
        x, r = x_new, r_new
    print("Il metodo del gradiente non converge entro il numero massimo di iterazioni.")
    # Se non converge, restituisce la soluzione migliore trovata
    return x, max_iter

def gradiente_coniugato(A, b, tol, max_iter):
    
    """
    Il Metodo del Gradiente Coniugato è un miglioramento del Metodo del Gradiente.

    Si basa sull'idea che, invece di muoversi lungo la direzione del gradiente, 
    possiamo aggiornare la soluzione lungo una serie di direzioni coniugate, in modo da minimizzare l'errore più velocemente.
    Costruisce una sequenza di direzioni coniugate tra loro (che tengono conto delle precedenti), garantendo una convergenza più veloce.
    Utilizza il residuo passato, quello attuale e la direazione precedente per calcolare la nuova direzione che tenga conto di quanto già esplorato.

    L'aggiornamento della soluzione approssimata k+1 è il seguente:
        x(k+1) = x(k) + alpha(k)*p(k)

    In particolar modo abbbiamo che:
        - p(k) rappresenta la direzione della discesa coniugata 
        - alpha(k) è il passo ottimale, scelto in modo da minimizzare l'errore in ogni iterazione.
          alpha(k) = (r(k)^T * r(k)) / (p(k)^T * A * p(k))

    Grazie a questo approccio, il metodo del gradiente coniugato converge più rapidamente rispetto al metodo del gradiente standard.
    """

    # Inizializzazione della soluzione
    x = np.zeros(len(b))  
    # Calcolo del residuo iniziale
    r = b - A @ x  
    # La prima direzione è il residuo
    p = r.copy()  
    # Prodotto scalare del residuo con sé stesso per il calcolo di beta. 
    rs_old = np.dot(r, r)  

    for k in range(max_iter):
        # Prodotto matrice-vettore
        Ap = A @ p  
        # Calcolo del passo ottimale
        alpha = rs_old / np.dot(p, Ap)  
        # Aggiornamento della soluzione
        x = x + alpha * p  
        # Nuovo residuo
        r = r - alpha * Ap  
        # Nuovo valore di r*r per il calcolo di beta
        rs_new = np.dot(r, r)  

        # Controllo della convergenza
        if np.sqrt(rs_new) / np.linalg.norm(b) < tol:  
            return x, k + 1

        # Aggiornamento della direzione coniugata. rs_new / rs_old è il coefficiente beta
        p = r + (rs_new / rs_old) * p  

        # Aggiornamento della variabile per il ciclo successivo
        rs_old = rs_new  
    print("Il metodo del gradiente-congiunto non converge entro il numero massimo di iterazioni.")
    # Se non converge, restituisce la soluzione migliore trovata
    return x, max_iter  

# ---------- Test dei Metodi ----------
def test_dei_metodi(matrici, valori_tolleranza, max_iter):
    for matrice in matrici:
        # Lettura della matrice A dal file .mtx tramite la funzione lettura_matrice
        A = lettura_Matrice(matrice)
        # Definizione della soluzione esatta
        x_esatta = np.ones(A.shape[0])
    
        # Moltiplicazione matrice A vettore x_esatta per il calcolo del vettore b
        b = A @ x_esatta

        print(f"-----------------Matrice: {os.path.basename(matrice)}------------------")
        controlli_Matrice(A)

        for metodo in [jacobi, gauss_seidel, gradiente, gradiente_coniugato]: #gauss_seidel
            if metodo == jacobi:
                etichetta_Metodo = "-----------------Metodo di Jacobi-------------------"
            elif metodo == gauss_seidel:
                etichetta_Metodo = "---------------Metodo di Gauss-Seidel---------------"
            elif metodo == gradiente:
                etichetta_Metodo = "---------------Metodo del Gradiente-----------------"
            else:
                etichetta_Metodo = "----------Metodo del Gradiente Coniugato------------"
            print(f"{etichetta_Metodo}")

            for tol in valori_tolleranza:
                
                # Inizio del timer
                start_time = time.time()

                # Definiamo il numero massimo di iterazioni
                #max_iter = 20000

                # Risoluzione del sistema Ax = b con il metodo scelto
                x_approssimato, k = metodo(A, b, tol, max_iter)

                # Fine del timer
                end_time = time.time() - start_time

                # Calcolo dell'errore
                errore = np.linalg.norm(x_approssimato - x_esatta)

                #Stampa iterazioni, tempo ed errore dei diversi metodi
                if tol == 1e-10:
                    print(f"Tolleranza: {tol}\n|Errore: {errore}\n|Iterazioni: {k}\n|Tempo di esecuzione: {end_time}" )
                    print("----------------------------------------------------\n")
                else:
                    print(f"Tolleranza: {tol}\n|Errore: {errore}\n|Iterazioni: {k}\n|Tempo di esecuzione: {end_time}\n" )

def test_dei_metodi_manuale(matrice, valori_tolleranza, b, x_esatta, max_iter):
    controlli_Matrice(matrice)
    for metodo in [jacobi, gauss_seidel, gradiente, gradiente_coniugato]:
        if metodo == jacobi:
            etichetta_Metodo = "-----------------Metodo di Jacobi-------------------"
        elif metodo == gauss_seidel:
            etichetta_Metodo = "---------------Metodo di Gauss-Seidel---------------"
        elif metodo == gradiente:
            etichetta_Metodo = "---------------Metodo del Gradiente-----------------"
        else:
            etichetta_Metodo = "----------Metodo del Gradiente Coniugato------------"
        print(f"{etichetta_Metodo}")

        for tol in valori_tolleranza:
                
            # Inizio del timer
            start_time = time.time()

            # Definiamo il numero massimo di iterazioni
            #max_iter = 20000

            # Risoluzione del sistema Ax = b con il metodo scelto
            x_approssimato, k = metodo(matrice, b, tol, max_iter)

            # Fine del timer
            end_time = time.time() - start_time

            # Calcolo dell'errore
            errore = np.linalg.norm(x_approssimato - x_esatta)

            #Stampa iterazioni, tempo ed errore dei diversi metodi
            if tol == 1e-10:
                print(f"Tolleranza: {tol}\n|Errore: {errore}\n|Iterazioni: {k}\n|Tempo di esecuzione: {end_time}" )
                print("----------------------------------------------------\n")
            else:
                print(f"Tolleranza: {tol}\n|Errore: {errore}\n|Iterazioni: {k}\n|Tempo di esecuzione: {end_time}\n" )

def test_dei_metodi_manuale2(matrice, b, x_esatta, max_iter, tol):
    controlli_Matrice(matrice)
    for metodo in [jacobi, gauss_seidel, gradiente, gradiente_coniugato]:#, "gauss_seidel", "gradiente", "gradiente_coniugato"]:
        if metodo == jacobi:
            etichetta_Metodo = "-------------------Metodo di Jacobi-------------------"
        elif metodo == gauss_seidel:
            etichetta_Metodo = "-----------------Metodo di Gauss-Seidel---------------"
        elif metodo == gradiente:
            etichetta_Metodo = "-----------------Metodo del Gradiente-----------------"
        else:
            etichetta_Metodo = "------------Metodo del Gradiente Coniugato------------"
        print(f"{etichetta_Metodo}")

        # Inizio del timer
        start_time = time.time()

        # Risoluzione del sistema Ax = b con il metodo scelto
        x_approssimato, k = metodo(matrice, b, float(tol), int(max_iter))

        # Fine del timer
        end_time = time.time() - start_time

        # Calcolo dell'errore
        errore = np.linalg.norm(x_approssimato - x_esatta)

        #Stampa iterazioni, tempo ed errore dei diversi metodi
        print(f"Tolleranza: {tol}\n|Errore: {errore}\n|Iterazioni: {k}\n|Tempo di esecuzione: {end_time}" )
        print("------------------------------------------------\n")

# ---------- Interfaccia ----------
def benvenuto():
    print("""
    =================================================================================================================
               Benvenuto nel programma di test dei metodi iterativi per la risoluzione di sistemi lineari!                                   
    =================================================================================================================

        Questa libreria permette di risolvere sistemi lineari, di matrici simmetriche e definite 
        positive, attraverso quattro metodi iterativi:
          
            - Metodo di Jacobi
            - Metodo di Gauss-Siedel
            - Metodo del Gradiente
            - Metodo del Gradiente Coniugato
        
        Sarà possibile l'esecuzione in una della tre modalità:
          
            1) Permette di eseguire i quattro metodi su quattro matrici specifiche 
               (spa1.mtx, spa2.mtx, vem1.mtx, vem2.mtx), testando diverse tolleranze (1e-4, 1e-6, 1e-8, 1e-10), 
               riportando tempo di calcolo, numero di iterazioni richieste e l'errore relativo tra risposta 
               esatta e risposta approssimata.
          
            2) Permette di testare nello specifico una della quattro matrici oppure altre (tramite il nome del file 
               .mtx, devono essere nello stesso path), riportando tempo di calcolo, numero di iterazioni 
               richieste e l'errore relativo tra risposta esatta e risposta approssimata.
          
            3) Permette di inserire a terminale una matrice A, un vettore esatto x e un vettore di termini noti b
               ed eseguire i quattro metodi sfruttando o le specifiche sopra oppure una tolleranza e un numero massimo
               di iterazioni a scelta dell'utente. Il risultato riporta tempo di calcolo, numero di iterazioni 
               richieste e l'errore relativo tra risposta esatta e risposta approssimata.
        
        Buon divertimento!
    """)
    
# ---------- Main ----------
def main():
    benvenuto()
    print("Desideri testare tutte le matrici già presenti (spa1.mtx, spa2.mtx, vem1.mtx, vem2.mtx) o testarne una nello specifico o una differente?\n- Digita con P per 'presenti'.\n- Digita D per 'differente'.")       
    risposta = input("Risposta: ").upper()
    tolleranze = [1e-4, 1e-6, 1e-8, 1e-10]
    max_iter = 20000
    if risposta == "D":
        print("Desideri inserirla a mano oppure tramite file?\n- Digita 1 per file.\n- Digita 2 per inserirla a mano.")
        risposta4 = input("Risposta: ")
        if risposta4 == "1":
            matrice = inserimento_File_Matrice()
            start_time = time.time()
            test_dei_metodi([matrice], tolleranze, max_iter)
            end_time = time.time() - start_time
            print(f"Tempo di esecuzione dell'intero processo (in secondi): {end_time}")
        elif risposta4 == "2":
            print("Desideri usare le tolleranze e il numero massimo di iterazioni standard oppure no?\n- Digita Y per mantenere lo standard.\n- Digita N per inserire le tue preferenze.")
            risposta5 = input("Risposta: ").upper()
            if risposta5 == "Y":
                vettoreb, vettorex, matrice, max_iter = inserimento_Matrice_Terminale()
                start_time = time.time()
                test_dei_metodi_manuale(matrice, tolleranze, vettoreb, vettorex, max_iter)
                end_time = time.time() - start_time
                print(f"Tempo di esecuzione dell'intero processo (in secondi): {end_time}")
            elif risposta5 == "N": 
                tol, max_iter, vettoreb, vettorex, matrice = inserimento_Matrice_Terminale_Con_Parametri()
                start_time = time.time()
                test_dei_metodi_manuale2(matrice, vettoreb, vettorex, max_iter, tol)   
                end_time = time.time() - start_time
                print(f"Tempo di esecuzione dell'intero processo (in secondi): {end_time}")
        else: 
            print("È necessario inserire un input valido. Desideri ritentare? Y/N")
            risposta3 = input("Risposta: ").upper()
            if (risposta3 == "Y"):
                main()
            else: 
                sys.exit()


    elif(risposta == "P"):
        print("\n")
        matrici = [BASE_DIR / "spa1.mtx",
                    BASE_DIR / "spa2.mtx",
                    BASE_DIR / "vem1.mtx",
                    BASE_DIR / "vem2.mtx"]
        start_time = time.time()
        test_dei_metodi(matrici, tolleranze, max_iter)
        end_time = time.time() - start_time
        print(f"Tempo di esecuzione dell'intero processo (in secondi): {end_time}")
    else: 
        print("\n")
        print("È necessario inserire un input valido. Desideri ritentare? Y/N")
        risposta3 = input("Risposta: ").upper()
        if (risposta3 == "Y"):
            main()
        else: 
            sys.exit()

if __name__ == "__main__":
    main()

