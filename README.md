# Master's Degree Projects Portfolio

This repository contains a collection of academic projects developed during the Master's Degree (*Laurea Magistrale*) in Computer Science/Engineering. The projects cover a wide range of fields, including Network Analysis, Bioinformatics, Numerical Analysis, Deep Learning, and Software Engineering.

---

## 📋 Table of Contents & Overview

| Project / Folder | Core Topics | Technologies | Key Deliverables |
| :--- | :--- | :--- | :--- |
| [ATM Resilience - Network Analysis](file:///Users/davidepelusi/Desktop/MAGISTRALE/Full%20Projects/ATM%20Resilience%20-%20Network%20Analysis) | Graph Theory, Network Resilience, Community Detection | Python (`igraph`), JavaScript, HTML/CSS | Jupyter Notebook, Interactive Dashboard, Reports |
| [Bioinformatics](file:///Users/davidepelusi/Desktop/MAGISTRALE/Full%20Projects/Bioinformatics) | Genomics, Phylogeny, Sequence Analysis | Galaxy Platform, Algorithm Design | Exercise & Lab Reports (PDF) |
| [DCT - DCT2 Implementation and Testing](file:///Users/davidepelusi/Desktop/MAGISTRALE/Full%20Projects/DCT%20-%20DCT2%20Implementation%20and%20Testing) *(Linear Systems)* | Numerical Linear Algebra, Iterative Solvers | Python (`numpy`, `scipy.sparse`) | Sparse Matrix Solver, Project Report |
| [Stationary iterative methods for solving linear systems](file:///Users/davidepelusi/Desktop/MAGISTRALE/Full%20Projects/Stationary%20iterative%20methods%20for%20solving%20linear%20systems) *(Image Compression)* | Image Processing, Discrete Cosine Transform (DCT) | Python (`tkinter`, `scipy`, `Pillow`) | Manual DCT/DCT2, Tkinter Compression GUI |
| [Oxford Flowers102 - Convolutional Network Evolutionary Training](file:///Users/davidepelusi/Desktop/MAGISTRALE/Full%20Projects/Oxford%20Flowers102%20-%20Convolutional%20Network%20Evolutionary%20Training%20Approach) | Computer Vision, CNN Regularization, Deep Learning | PyTorch, Jupyter Notebooks | ResNet-18 Pipeline, Training Reports |
| [FlowFinder Report](file:///Users/davidepelusi/Desktop/MAGISTRALE/Full%20Projects/FlowFinder%20Report) | Traffic & Flow Analysis | Report Analysis | Project Report (PDF) |
| [Risk Analysis - Software Process and Development](file:///Users/davidepelusi/Desktop/MAGISTRALE/Full%20Projects/Risk%20Analyis%20-%20Software%20Process%20and%20Development) | Software Engineering, Risk Management | Software Process Planning | Risk Management & Contingency Plan (PDF) |


---

## 🔍 Project Details

### 1. ATM Resilience - Network Analysis
*Located in:* `[ATM Resilience - Network Analysis](file:///Users/davidepelusi/Desktop/MAGISTRALE/Full%20Projects/ATM%20Resilience%20-%20Network%20Analysis)`

An in-depth study of Milan's tramway network (ATM) from a graph theory perspective.
- **Analysis Notebook:** Models 334 stops and 387 connections. Performs centrality analysis (betweenness, degree, pagerank), community detection (Louvain algorithm), and simulates network attacks (random vs. targeted) under standard conditions and with walkability buffers.
- **Interactive Dashboard:** A pure HTML/CSS/Vanilla JS single-page application allowing real-time visualization of the network, community structures, and resilience curves.
- **How to run the dashboard:**
  1. Open [index.html](file:///Users/davidepelusi/Desktop/MAGISTRALE/Full%20Projects/ATM%20Resilience%20-%20Network%20Analysis/Dimostratore/index.html) in any modern web browser.

---

### 2. Bioinformatics
*Located in:* `[Bioinformatics](file:///Users/davidepelusi/Desktop/MAGISTRALE/Full%20Projects/Bioinformatics)`

A series of reports detailing computational solutions to bioinformatics problems:
- **Galaxy Platform Exercise:** Practical pipeline executions on the Galaxy framework.
- **Mutated Sequence and Subsequence Research:** Algorithms and methodologies for finding and mapping mutations.
- **Perfect Phylogeny:** Implementation concepts for phylogenetic tree reconstruction.
- **Supermaximal Repeats Extraction:** Extracting maximal repeat patterns in biological sequences.

---

### 3. Iterative Linear Systems Solvers

This project focuses on the implementation and testing of stationary and Krylov subspace iterative solvers for large, sparse linear systems.
- **Implemented Solvers:** Jacobi, Gauss-Seidel, Gradient Method, and Conjugate Gradient.
- **Input Data:** Tested using `.mtx` (Matrix Market) sparse matrices (e.g., `spa1.mtx`, `vem1.mtx`).
- **Analyses:** Evaluates conditioning, convergence rates, and relative error analysis.

---

### 4. Discrete Cosine Transform (DCT2) Image Compression

An exploration of the Discrete Cosine Transform (DCT) and its applications in lossy image compression.
- **Manual vs. Fast DCT:** Implementation of manual 1D/2D DCT algorithms alongside highly optimized fast DCT algorithms using SciPy.
- **Tkinter GUI:** An interactive application that lets the user upload bitmap images (`.bmp`), apply block-wise DCT2 compression, change the frequency cutoff parameter `d`, and visualize the compressed output along with the calculated Mean Squared Error (MSE).

---

### 5. Oxford Flowers102 - Convolutional Network Training
*Located in:* `[Oxford Flowers102 - Convolutional Network Evolutionary Training Approach](file:///Users/davidepelusi/Desktop/MAGISTRALE/Full%20Projects/Oxford%20Flowers102%20-%20Convolutional%20Network%20Evolutionary%20Training%20Approach)`


An experimental evaluation of a custom ResNet-18 architecture on the Oxford Flowers 102 dataset.
- **Experimental Setup:** Divided into 5 distinct Jupyter Notebooks to isolate the effect of different optimization techniques:
  - *Baseline:* No augmentation.
  - *Basic Augmentation:* Horizontal flips, brightness/contrast shifts, random cropping.
  - *Advanced Augmentation & MixUp:* Adds RandAugment, CutOut, and batch-level MixUp interpolation.
  - *Drop Path & Label Smoothing:* Explores advanced regularization techniques.
  - *Train/Val Merging:* Final training using the merged dataset for maximum accuracy.

---

### 6. FlowFinder Report

Contains the technical report evaluating FlowFinder, focusing on traffic/flow monitoring and network analytics.

---

### 7. Risk Analysis

An academic project focused on project management and software engineering processes, describing risk identification, risk evaluation, monitoring, and detailed contingency plan formulations.
