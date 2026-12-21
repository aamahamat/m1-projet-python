# Corpus.py
from collections import Counter
from datetime import datetime
import re
import pandas as pd
from Author import Author
from Document import Document, HackerNewsDocument, ArxivDocument, DocumentFactory


# 2.1 Suppression des balises HTML
def supprimer_balises(texte):
    """Remplace toutes les balises HTML par des espaces."""
    return re.sub(r"<[^>]+>", " ", str(texte))


# 2.2 Nettoyage du texte
def nettoyer_texte(texte):
    """Nettoie un texte brut (HTML, casse, sauts de ligne, chiffres, ponctuation)."""
    texte = supprimer_balises(texte)
    texte = texte.lower()
    texte = re.sub(r"[\r\n]+", " ", texte)
    texte = re.sub(r"[^a-z\s]", " ", texte)
    texte = re.sub(r"\s+", " ", texte).strip()
    return texte


class Corpus:
    instance = None

    # 3.1 Constructeur avec les attributs demandés
    def __init__(self, nom):
        self.nom = nom
        self.authors = {}
        self.id2doc = {}
        self.ndoc = 0
        self.naut = 0
        self._texte_global = None
        self.vocab = {}
        self.freq = pd.DataFrame(columns=["mot", "id", "occurrences", "nb_docs"])

    @classmethod
    def get_instance(cls, nom="corpus"):
        if cls.instance is None:
            cls.instance = Corpus(nom)
        return cls.instance

    # 3.1 Méthode d'ajout d'un document qui met à jour id2doc et authors
    def add_doc(self, doc):
        self.id2doc[self.ndoc] = doc
        self.ndoc += 1
        self._texte_global = None  # Invalide le cache si un document est ajouté

        if doc.auteur not in self.authors:
            self.authors[doc.auteur] = Author(doc.auteur)
            self.naut += 1
        self.authors[doc.auteur].add(doc)

    # 3.2 Affichage des documents avec leur source via getType()
    def afficher_avec_source(self, n=None):
        docs = list(self.id2doc.values())
        if n is not None:
            docs = docs[:n]
        for doc in docs:
            print(doc.getType(), ":", doc.titre)

    # 3.2 Affichage des documents triés par date
    def trier_par_date(self, n):
        docs_tries = sorted(self.id2doc.values(), key=lambda doc: doc.date)
        for doc in docs_tries[:n]:
            print(doc)

    # 3.2 Affichage des documents triés par titre
    def trier_par_titre(self, n):
        docs_tries = sorted(self.id2doc.values(), key=lambda doc: doc.titre)
        for doc in docs_tries[:n]:
            print(doc)

    # 3.2 Méthode __repr__ pour un affichage digeste du corpus
    def __repr__(self):
        return (
            "Corpus '" + self.nom + "' : "
            + str(self.ndoc) + " documents, "
            + str(self.naut) + " auteurs."
        )

    # 3.3 Sauvegarde du corpus sur le disque via un DataFrame pandas
    def save(self, nom_fichier):
        lignes = []
        for id_doc, doc in self.id2doc.items():
            date_str = (
                doc.date.strftime("%Y-%m-%d")
                if isinstance(doc.date, datetime)
                else str(doc.date)
            )
            nbr_commentaires = (
                doc.get_nbr_commentaires() if isinstance(doc, HackerNewsDocument) else 0
            )
            coauteurs = (
                "; ".join(doc.get_coauteurs()) if isinstance(doc, ArxivDocument) else ""
            )
            lignes.append({
                "id": id_doc,
                "type": doc.getType(),
                "titre": doc.titre,
                "auteur": doc.auteur,
                "date": date_str,
                "url": doc.url,
                "texte": doc.texte,
                "nbr_commentaires": nbr_commentaires,
                "coauteurs": coauteurs,
            })
        df = pd.DataFrame(lignes)
        df.to_csv(nom_fichier, sep="\t", index=False)

    # 3.3 Chargement du corpus depuis le disque via un DataFrame pandas
    def load(self, nom_fichier):
        df = pd.read_csv(nom_fichier, sep="\t")
        self.authors = {}
        self.id2doc = {}
        self.ndoc = 0
        self.naut = 0
        self._texte_global = None

        for _, row in df.iterrows():
            titre = str(row["titre"]) if pd.notna(row["titre"]) else ""
            auteur = str(row["auteur"]) if pd.notna(row["auteur"]) else "Inconnu"
            date_str = str(row["date"])[:10]
            date = datetime.strptime(date_str, "%Y-%m-%d")
            url = str(row["url"]) if pd.notna(row["url"]) else ""
            texte = str(row["texte"]) if pd.notna(row["texte"]) else ""

            source = (
                str(row["type"]).strip()
                if "type" in df.columns and pd.notna(row["type"])
                else "Document"
            )
            nbr_commentaires = (
                int(row["nbr_commentaires"])
                if "nbr_commentaires" in df.columns and pd.notna(row["nbr_commentaires"])
                else 0
            )
            if (
                "coauteurs" in df.columns
                and pd.notna(row["coauteurs"])
                and str(row["coauteurs"]).strip()
            ):
                coauteurs = [c.strip() for c in str(row["coauteurs"]).split(";") if c.strip()]
            else:
                coauteurs = []

            doc = DocumentFactory.creer(
                source,
                titre,
                auteur,
                date,
                url,
                texte,
                nb_commentaires=nbr_commentaires,
                co_auteurs=coauteurs,
            )
            self.add_doc(doc)

    # TD 6 - Recherche et concordance
    def _get_texte_global(self):
        if self._texte_global is None:
            self._texte_global = " ".join(
                str(doc.texte)
                for doc in self.id2doc.values()
                if getattr(doc, "texte", None) is not None
            )
        return self._texte_global

    def search(self, motcle, taille=30):
        if not motcle:
            return []
        var = self._get_texte_global()
        return [
            var[max(0, m.start() - taille) : m.end() + taille]
            for m in re.finditer(motcle, var, re.IGNORECASE)
        ]

    def concorde(self, motcle, taille=30):
        colonnes = ["contexte gauche", "motif trouvé", "contexte droit"]
        if not motcle:
            return pd.DataFrame(columns=colonnes)
        var = self._get_texte_global()
        tab = []
        for m in re.finditer(motcle, var, re.IGNORECASE):
            gauche = var[max(0, m.start() - taille) : m.start()]
            droite = var[m.end() : m.end() + taille]
            tab.append({
                "contexte gauche": gauche,
                "motif trouvé": m.group(),
                "contexte droit": droite,
            })
        return pd.DataFrame(tab, columns=colonnes)

    # Partie 2 - 2.3, 2.4 et 2.5 : Vocabulaire, DataFrame freq et stats
    def _construire_freq(self):
        vocab = {}
        freq_totale = Counter()
        freq_docs = Counter()

        for doc in self.id2doc.values():
            texte_propre = nettoyer_texte(getattr(doc, "texte", ""))
            tokens = texte_propre.split()
            if not tokens:
                continue

            comptage_doc = Counter(tokens)
            for mot, nb in comptage_doc.items():
                if mot not in vocab:
                    vocab[mot] = len(vocab)
                freq_totale[mot] += nb
                freq_docs[mot] += 1

        self.vocab = vocab

        lignes = [
            {
                "mot": mot,
                "id": vocab[mot],
                "occurrences": freq_totale[mot],
                "nb_docs": freq_docs[mot],
            }
            for mot in vocab
        ]

        df_freq = pd.DataFrame(lignes, columns=["mot", "id", "occurrences", "nb_docs"])
        if not df_freq.empty:
            df_freq = df_freq.sort_values(
                by=["occurrences", "nb_docs", "mot"],
                ascending=[False, False, True],
            ).reset_index(drop=True)

        self.freq = df_freq
        return self.freq

    def stats(self, n=10):
        df_freq = self._construire_freq()
        print(f"Nombre de mots différents dans le corpus : {len(df_freq)}")
        print(f"\nTop {n} des mots les plus fréquents :")
        print(df_freq.head(n).to_string(index=False))
        return df_freq


if __name__ == "__main__":
    exemple_html = (
        'Voici un <a href="https://news.ycombinator.com" rel="nofollow">lien</a> '
        "et du <i>texte</i>."
    )
    print("Test supprimer_balises :", supprimer_balises(exemple_html))
    print("Test nettoyer_texte :", nettoyer_texte(exemple_html))
