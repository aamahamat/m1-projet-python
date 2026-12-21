import re
from collections import Counter
import numpy as np
import pandas as pd
from scipy import sparse
from Corpus import nettoyer_texte


class SearchEngine:
    def __init__(self, corpus):
        """
        Initialise le moteur de recherche à partir d'un objet Corpus
        et construit immédiatement vocab, mat_TF et mat_TFxIDF.
        """
        self.corpus = corpus
        self.doc_ids = list(corpus.id2doc.keys())
        self.docs = [corpus.id2doc[doc_id] for doc_id in self.doc_ids]
        self.ndoc = len(self.docs)

        self.vocab = {}
        self.index_to_mot = []
        self.mat_TF = None
        self.mat_TFxIDF = None
        self._idf = None
        self._norms_tfidf = None

        self._construire_matrices()

    def _construire_matrices(self):
        """Construit vocab (trié alphabétiquement), mat_TF (CSR) et mat_TFxIDF."""
        if self.ndoc == 0:
            self.vocab = {}
            self.index_to_mot = []
            self.mat_TF = sparse.csr_matrix((0, 0), dtype=np.float64)
            self.mat_TFxIDF = sparse.csr_matrix((0, 0), dtype=np.float64)
            self._idf = np.array([], dtype=np.float64)
            self._norms_tfidf = np.array([], dtype=np.float64)
            return

        # Tokenisation par document et vocabulaire trié par ordre alphabétique
        tokens_par_doc = []
        mots_uniques = set()

        for doc in self.docs:
            texte_propre = nettoyer_texte(getattr(doc, "texte", ""))
            tokens = texte_propre.split()
            tokens_par_doc.append(tokens)
            mots_uniques.update(tokens)

        mots_tries = sorted(mots_uniques)
        self.index_to_mot = mots_tries
        n_mots = len(mots_tries)

        # Initialisation de vocab : mot -> dictionnaire d'informations
        self.vocab = {
            mot: {"id": idx, "occurrences": 0, "nb_docs": 0}
            for idx, mot in enumerate(mots_tries)
        }

        if n_mots == 0:
            self.mat_TF = sparse.csr_matrix((self.ndoc, 0), dtype=np.float64)
            self.mat_TFxIDF = sparse.csr_matrix((self.ndoc, 0), dtype=np.float64)
            self._idf = np.array([], dtype=np.float64)
            self._norms_tfidf = np.zeros(self.ndoc, dtype=np.float64)
            return

        # Construction de la matrice creuse TF via LIL puis conversion en CSR
        mat_tf_lil = sparse.lil_matrix((self.ndoc, n_mots), dtype=np.float64)

        for i, tokens in enumerate(tokens_par_doc):
            comptage = Counter(tokens)
            for mot, tf in comptage.items():
                j = self.vocab[mot]["id"]
                mat_tf_lil[i, j] = tf

        self.mat_TF = mat_tf_lil.tocsr()

        # 1.3 : Calcul des occurrences totales et du nombre de documents depuis mat_TF
        occ_totales = np.asarray(self.mat_TF.sum(axis=0)).ravel()
        df_par_mot = np.asarray((self.mat_TF > 0).sum(axis=0)).ravel()

        for j, mot in enumerate(self.index_to_mot):
            self.vocab[mot]["occurrences"] = int(occ_totales[j])
            self.vocab[mot]["nb_docs"] = int(df_par_mot[j])

        # 1.4 : Calcul de mat_TFxIDF
        self._idf = np.log((1.0 + self.ndoc) / (1.0 + df_par_mot)) + 1.0
        self.mat_TFxIDF = self.mat_TF.multiply(self._idf).tocsr()

        # Pré-calcul des normes L2 de chaque ligne (document) pour la similarité cosinus
        norms_sq = np.asarray(self.mat_TFxIDF.power(2).sum(axis=1)).ravel()
        self._norms_tfidf = np.sqrt(norms_sq)

    def _vectoriser_requete(self, requete):
        """Transforme une chaîne de mots-clés en vecteur TF-IDF creux (1 x V)."""
        n_mots = len(self.index_to_mot)
        vec = sparse.lil_matrix((1, n_mots), dtype=np.float64)
        if n_mots == 0 or not requete:
            return vec.tocsr()

        tokens = nettoyer_texte(requete).split()
        comptage = Counter(tokens)
        for mot, tf in comptage.items():
            if mot in self.vocab:
                j = self.vocab[mot]["id"]
                vec[0, j] = tf

        vec_csr = vec.tocsr()
        return vec_csr.multiply(self._idf).tocsr()

    def search(self, requete, nb_docs=5):
        """
        Recherche les documents les plus pertinents pour `requete`
        (similarité cosinus sur mat_TFxIDF) et retourne un DataFrame pandas.
        """
        colonnes = ["rang", "doc_id", "titre", "auteur", "score", "extrait"]
        if self.ndoc == 0 or len(self.index_to_mot) == 0 or nb_docs <= 0:
            return pd.DataFrame(columns=colonnes)

        q_vec = self._vectoriser_requete(requete)
        q_norm = np.sqrt(q_vec.power(2).sum())

        if q_norm == 0.0:
            return pd.DataFrame(columns=colonnes)

        # Produit scalaire entre la requête (1 x V) et tous les documents (N x V)
        dots = np.asarray(self.mat_TFxIDF.dot(q_vec.T).T.todense()).ravel()
        denom = self._norms_tfidf * q_norm
        scores = np.divide(
            dots,
            denom,
            out=np.zeros_like(dots, dtype=np.float64),
            where=denom > 0,
        )

        # Tri décroissant des documents pertinents (score > 0)
        indices_pertinents = np.where(scores > 0)[0]
        if len(indices_pertinents) == 0:
            return pd.DataFrame(columns=colonnes)

        ordre = np.argsort(-scores[indices_pertinents], kind="mergesort")
        indices_tries = indices_pertinents[ordre][:nb_docs]

        lignes = []
        for rang, idx_pos in enumerate(indices_tries, start=1):
            doc = self.docs[idx_pos]
            texte_brut = re.sub(r"\s+", " ", str(getattr(doc, "texte", ""))).strip()
            extrait = texte_brut[:140] + ("..." if len(texte_brut) > 140 else "")
            lignes.append({
                "rang": rang,
                "doc_id": self.doc_ids[idx_pos],
                "titre": getattr(doc, "titre", ""),
                "auteur": getattr(doc, "auteur", ""),
                "score": round(float(scores[idx_pos]), 4),
                "extrait": extrait,
            })

        return pd.DataFrame(lignes, columns=colonnes)
