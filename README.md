# Moteur de recherche et comparaison de corpus

## Description

Projet Python visant à développer un moteur de recherche textuel et un outil d'analyse comparative de deux corpus : **Hacker News** et **Arxiv**.

Le projet repose sur la programmation orientée objet et le traitement automatique du texte. Il permet de rechercher des documents, d'analyser leur contenu et de comparer les caractéristiques des différents corpus.

## Fonctionnalités

- Gestion des documents et des auteurs avec une architecture orientée objet.
- Gestion des corpus avec les patrons Singleton et Factory.
- Nettoyage et prétraitement des données textuelles.
- Recherche d'information basée sur TF-IDF et la similarité cosinus.
- Recherche de passages et génération de concordanciers.
- Filtrage par auteur, date et source.
- Analyse comparative : mots fréquents, communs et spécifiques aux corpus.
- Interface interactive avec filtres et visualisations graphiques.

## Technologies utilisées

- Python 3.10+
- NumPy et Pandas
- SciPy et Scikit-learn
- Matplotlib
- Jupyter Notebook et ipywidgets
- tqdm
- unittest

## Structure du projet

| Fichier | Description |
|---|---|
| `Author.py` | Gestion des auteurs |
| `Document.py` | Modélisation des documents et Factory |
| `Corpus.py` | Gestion et analyse des corpus |
| `SearchEngine.py` | Moteur de recherche TF-IDF |
| `CorpusComparator.py` | Comparaison des corpus |
| `main.py` | Programme principal (CLI) |
| `TD8.ipynb` | Exploration interactive |
| `TD9.ipynb` | Comparaison interactive des corpus |
| `test_projet.py` | Tests unitaires et d'intégration |

## Installation et exécution

**Prérequis :** Python 3.10 ou supérieur.

### Installation des dépendances

```bash
pip install -r requirements.txt
```

### Exécution

- **Tests unitaires :**
  ```bash
  python -m unittest discover -p "test_*.py" -v
  ```

- **Programme principal (CLI) :**
  ```bash
  python main.py
  ```

- **Interfaces interactives Jupyter :**
  ```bash
  jupyter notebook TD8.ipynb
  jupyter notebook TD9.ipynb
  ```

## Jeux de données

Le projet inclut deux jeux de données pour faciliter son utilisation sans nécessiter de nouvelles requêtes aux API :

- `corpus.csv` : données issues de Hacker News et Arxiv.
- `discours_US.csv` : corpus de discours américains utilisé pour l'exploration textuelle.

## Tests

Une suite de tests unitaires et d'intégration est disponible dans `test_projet.py`. Elle permet de vérifier le bon fonctionnement des principales fonctionnalités du projet.
