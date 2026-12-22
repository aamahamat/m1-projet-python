# Projet Python M1 : Moteur de recherche et exploration comparative de corpus

> **TD 9 : Piste choisie : Piste 1 (Comparer deux corpus : Hacker News vs Arxiv)**  
> *(avec partie Bonus : interface interactive `ipywidgets`, filtres source / auteur / période et graphiques `matplotlib` dans `TD9.ipynb`).*

## Structure du projet

- `Author.py` : classe `Author` (TD 4).
- `Document.py` : classe mère `Document`, classes filles `HackerNewsDocument` et `ArxivDocument`, et patron usine `DocumentFactory` (TD 4 & TD 5).
- `Corpus.py` : classe `Corpus` (Singleton), sauvegarde/chargement CSV avec conservation des sous-classes, recherche de passages, concordancier, nettoyage HTML/texte et statistiques (TD 4 à TD 6).
- `SearchEngine.py` : moteur de recherche maison basé sur les matrices creuses `mat_TF` et `mat_TFxIDF` (`scipy.sparse.csr_matrix`), similarité cosinus, barre de progression `tqdm`, et filtres optionnels par auteur, date et source (TD 7 à TD 9).
- `CorpusComparator.py` : analyse comparative de deux corpus séparés via `getType()` (top fréquents, mots communs, mots spécifiques et comparaison de mots-clés) (TD 9 : Piste 1).
- `main.py` : programme principal CLI couvrant les TD 3 à 7.
- `TD8.ipynb` : interface Jupyter (`ipywidgets`) sur `discours_US.csv` (TD 8).
- `TD9.ipynb` : exploration comparative Hacker News vs Arxiv et interface interactive sur `corpus.csv` (TD 9 : Piste 1 + Bonus).
- `test_projet.py` : suite de tests unitaires et d'intégration (`unittest`).
- `corpus.csv` et `discours_US.csv` : jeux de données inclus pour éviter de réinterroger les APIs.

## Versions (tags Git)

- `v1` : TD 3 à TD 5 (socle de base : acquisition, classes `Document`, `Author`, `Corpus`, héritage, Singleton et Factory).
- `v2` : TD 3 à TD 7 (analyse textuelle, moteur de recherche TF-IDF et tests unitaires).
- `v3` : TD 3 à TD 9 (interface Jupyter `TD8.ipynb`, exploration comparative `TD9.ipynb` Piste 1 + Bonus).

## Installation et exécution (Python 3.10+)

```bash
pip install -r requirements.txt
```

- **Exécuter les tests unitaires :**
  ```bash
  python -m unittest discover -p "test_*.py" -v
  ```
- **Lancer le programme principal (CLI) :**
  ```bash
  python main.py
  ```
- **Lancer les interfaces Jupyter (TD 8 et TD 9) :**
  ```bash
  jupyter notebook TD8.ipynb
  jupyter notebook TD9.ipynb
  ```
