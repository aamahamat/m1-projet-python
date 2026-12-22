# CorpusComparator.py : analyse comparative de deux corpus (TD 9 Piste 1)
import pandas as pd
from Corpus import Corpus, nettoyer_texte


class CorpusComparator:
    """
    Outil de comparaison lexicale entre sous-corpus séparés par source
    via la méthode getType() des documents (ex. Hacker News vs Arxiv).
    """

    def __init__(self, corpus, annee_debut=None, annee_fin=None):
        """
        Construit les sous-corpus par source à partir d'un objet Corpus,
        avec un filtrage optionnel par plage d'années.
        """
        self.corpus = corpus
        self.annee_debut = annee_debut
        self.annee_fin = annee_fin
        self.sous_corpus = {}
        self.freq_par_source = {}
        self.vocab_par_source = {}

        self._construire_sous_corpus()

    def _construire_sous_corpus(self):
        """Sépare les documents selon doc.getType() et calcule leurs fréquences."""
        for doc in self.corpus.id2doc.values():
            if self.annee_debut is not None or self.annee_fin is not None:
                doc_date = getattr(doc, "date", None)
                if not hasattr(doc_date, "year"):
                    continue
                if self.annee_debut is not None and doc_date.year < self.annee_debut:
                    continue
                if self.annee_fin is not None and doc_date.year > self.annee_fin:
                    continue

            source = doc.getType() if hasattr(doc, "getType") else "Document"
            if source not in self.sous_corpus:
                self.sous_corpus[source] = Corpus(f"{self.corpus.nom}_{source}")
            self.sous_corpus[source].add_doc(doc)

        for source, sc in self.sous_corpus.items():
            df_freq = sc._construire_freq()
            self.freq_par_source[source] = df_freq
            self.vocab_par_source[source] = set(df_freq["mot"]) if not df_freq.empty else set()

    def resume_sources(self):
        """Retourne un DataFrame résumant chaque source (nb de documents, auteurs, taille du vocabulaire)."""
        lignes = []
        for source, sc in sorted(self.sous_corpus.items()):
            lignes.append({
                "source": source,
                "nb_docs": sc.ndoc,
                "nb_auteurs": sc.naut,
                "taille_vocabulaire": len(self.vocab_par_source[source]),
            })
        return pd.DataFrame(lignes, columns=["source", "nb_docs", "nb_auteurs", "taille_vocabulaire"])

    def _df_freq(self, source):
        """Retourne le DataFrame des fréquences d'une source (vide si absente)."""
        if source in self.freq_par_source:
            return self.freq_par_source[source]
        return pd.DataFrame(columns=["mot", "id", "occurrences", "nb_docs"])

    def vocabulaire(self, source):
        """Retourne l'ensemble (set) des mots présents dans le sous-corpus d'une source."""
        return set(self.vocab_par_source.get(source, set()))

    def top_mots(self, source, n=10):
        """Retourne les n mots les plus fréquents d'une source."""
        df = self._df_freq(source)
        if df.empty or n <= 0:
            return pd.DataFrame(columns=["mot", "occurrences", "nb_docs"])
        return df[["mot", "occurrences", "nb_docs"]].head(n).reset_index(drop=True)

    def mots_communs(self, source1="Hacker News", source2="Arxiv", n=None):
        """
        Retourne les mots présents dans les deux corpus (vocab1 & vocab2)
        avec leurs occurrences dans chaque source, triés par fréquence totale.
        """
        col1 = f"occ_{source1}"
        col2 = f"occ_{source2}"
        colonnes = ["mot", col1, col2, "occ_totale"]

        communs = self.vocabulaire(source1) & self.vocabulaire(source2)
        if not communs:
            return pd.DataFrame(columns=colonnes)

        df1 = self._df_freq(source1).set_index("mot")["occurrences"].to_dict()
        df2 = self._df_freq(source2).set_index("mot")["occurrences"].to_dict()

        lignes = [
            {
                "mot": mot,
                col1: int(df1.get(mot, 0)),
                col2: int(df2.get(mot, 0)),
                "occ_totale": int(df1.get(mot, 0)) + int(df2.get(mot, 0)),
            }
            for mot in communs
        ]
        df_res = pd.DataFrame(lignes, columns=colonnes).sort_values(
            by=["occ_totale", "mot"],
            ascending=[False, True],
        ).reset_index(drop=True)

        if n is not None:
            return df_res.head(n).reset_index(drop=True)
        return df_res

    def mots_specifiques(self, source1, source2, n=10):
        """
        Retourne les n mots les plus fréquents spécifiques à source1 par rapport à source2
        (vocab1 - vocab2).
        """
        colonnes = ["mot", "occurrences", "nb_docs"]
        specifiques = self.vocabulaire(source1) - self.vocabulaire(source2)
        if not specifiques or n <= 0:
            return pd.DataFrame(columns=colonnes)

        df1 = self._df_freq(source1)
        df_spec = df1[df1["mot"].isin(specifiques)][colonnes]
        return df_spec.head(n).reset_index(drop=True)

    def comparer_mots(self, requete, source1="Hacker News", source2="Arxiv"):
        """
        Compare la présence et les occurrences d'un ou plusieurs mots saisis par
        l'utilisateur entre source1 et source2.
        """
        col_occ1 = f"occ_{source1}"
        col_doc1 = f"docs_{source1}"
        col_occ2 = f"occ_{source2}"
        col_doc2 = f"docs_{source2}"
        colonnes = ["mot", col_occ1, col_doc1, col_occ2, col_doc2, "statut"]

        mots = list(dict.fromkeys(nettoyer_texte(requete).split()))
        if not mots:
            return pd.DataFrame(columns=colonnes)

        df1 = self._df_freq(source1).set_index("mot")
        df2 = self._df_freq(source2).set_index("mot")

        lignes = []
        for mot in mots:
            occ1 = int(df1.loc[mot, "occurrences"]) if mot in df1.index else 0
            doc1 = int(df1.loc[mot, "nb_docs"]) if mot in df1.index else 0
            occ2 = int(df2.loc[mot, "occurrences"]) if mot in df2.index else 0
            doc2 = int(df2.loc[mot, "nb_docs"]) if mot in df2.index else 0

            if occ1 > 0 and occ2 > 0:
                statut = "Commun"
            elif occ1 > 0:
                statut = f"Spécifique {source1}"
            elif occ2 > 0:
                statut = f"Spécifique {source2}"
            else:
                statut = "Absent"

            lignes.append({
                "mot": mot,
                col_occ1: occ1,
                col_doc1: doc1,
                col_occ2: occ2,
                col_doc2: doc2,
                "statut": statut,
            })

        return pd.DataFrame(lignes, columns=colonnes)
