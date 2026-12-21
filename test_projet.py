# test_projet.py : suite de tests unitaires et d'intégration (TD 4 à TD 8)
import contextlib
import io
import os
import tempfile
import unittest
from datetime import date, datetime
import pandas as pd
from scipy import sparse

from Author import Author
from Document import Document, HackerNewsDocument, ArxivDocument, DocumentFactory
from Corpus import Corpus, supprimer_balises, nettoyer_texte
from SearchEngine import SearchEngine


class TestAuthor(unittest.TestCase):
    """Tests unitaires de la classe Author (TD 4)."""

    def test_creation_et_ajout(self):
        auteur = Author("Ada Lovelace")
        self.assertEqual(auteur.name, "Ada Lovelace")
        self.assertEqual(auteur.ndoc, 0)
        self.assertEqual(auteur.production, {})

        doc = Document("Notes", "Ada Lovelace", datetime(1843, 1, 1), "http://ex.com", "Algorithm text")
        auteur.add(doc)
        self.assertEqual(auteur.ndoc, 1)
        self.assertIs(auteur.production[0], doc)
        self.assertIn("Ada Lovelace", str(auteur))
        self.assertIn("1", str(auteur))


class TestDocumentEtHeritage(unittest.TestCase):
    """Tests unitaires de Document, classes filles et DocumentFactory (TD 4 & TD 5)."""

    def test_document_mere(self):
        doc = Document("Titre A", "Alice", datetime(2025, 5, 1), "http://a.com", "Un texte")
        self.assertEqual(doc.getType(), "Document")
        self.assertEqual(str(doc), "Titre A")

    def test_hackernews_document(self):
        hn = HackerNewsDocument(
            "HN Story", "bob", datetime(2025, 6, 2), "https://news.ycombinator.com", "Contenu HN", 15
        )
        self.assertIsInstance(hn, Document)
        self.assertEqual(hn.getType(), "Hacker News")
        self.assertEqual(hn.get_nbr_commentaires(), 15)

        with contextlib.redirect_stdout(io.StringIO()):
            hn.set_nbr_commentaires(-3)
        self.assertEqual(hn.get_nbr_commentaires(), 15)  # valeur négative refusée

        hn.set_nbr_commentaires(42)
        self.assertEqual(hn.get_nbr_commentaires(), 42)

        affichage = str(hn)
        self.assertIn("[Hacker News]", affichage)
        self.assertIn("HN Story", affichage)
        self.assertIn("Commentaires: 42", affichage)

    def test_arxiv_document(self):
        arx_seul = ArxivDocument(
            "Paper 1", "Dr. Smith", datetime(2024, 3, 10), "http://arxiv.org/1", "Abstract 1"
        )
        self.assertIsInstance(arx_seul, Document)
        self.assertEqual(arx_seul.getType(), "Arxiv")
        self.assertEqual(arx_seul.get_coauteurs(), [])
        self.assertIn("Co-auteurs: Aucun", str(arx_seul))

        arx_seul.set_coauteurs(["Dr. Martin", "Dr. Durand"])
        self.assertEqual(arx_seul.get_coauteurs(), ["Dr. Martin", "Dr. Durand"])
        self.assertIn("Dr. Martin, Dr. Durand", str(arx_seul))

        with contextlib.redirect_stdout(io.StringIO()):
            arx_seul.set_coauteurs([])
        self.assertEqual(arx_seul.get_coauteurs(), [])

    def test_document_factory(self):
        d = datetime(2026, 1, 15)
        hn = DocumentFactory.creer("Hacker News", "T1", "A1", d, "http://1", "Texte 1", nb_commentaires=7)
        arx = DocumentFactory.creer("Arxiv", "T2", "A2", d, "http://2", "Texte 2", co_auteurs=["C1", "C2"])
        base = DocumentFactory.creer("Document", "T3", "A3", d, "http://3", "Texte 3")

        self.assertIsInstance(hn, HackerNewsDocument)
        self.assertEqual(hn.get_nbr_commentaires(), 7)
        self.assertIsInstance(arx, ArxivDocument)
        self.assertEqual(arx.get_coauteurs(), ["C1", "C2"])
        self.assertIs(type(base), Document)

        # Cohérence entre getType() et DocumentFactory
        arx2 = DocumentFactory.creer(arx.getType(), "T2", "A2", d, "http://2", "Texte 2")
        self.assertIsInstance(arx2, ArxivDocument)

        with self.assertRaises(ValueError):
            DocumentFactory.creer("Inconnu", "T", "A", d, "http://x", "Texte")


class TestCorpus(unittest.TestCase):
    """Tests unitaires de Corpus, nettoyage, recherche, concordancier et stats (TD 4 à TD 6)."""

    def setUp(self):
        self._ancien_singleton = Corpus.instance
        Corpus.instance = None

        self.corpus = Corpus("test")
        self.corpus.add_doc(
            DocumentFactory.creer(
                "Hacker News",
                "Zebra climate news",
                "alice",
                datetime(2023, 5, 10),
                "https://example.com/hn1",
                'Climate change <a href="https://test.com">link</a> impacts climate models 2023!',
                nb_commentaires=25,
            )
        )
        self.corpus.add_doc(
            DocumentFactory.creer(
                "Arxiv",
                "Alpha ocean warming",
                "Dr. Bob",
                datetime(2021, 1, 20),
                "http://arxiv.org/abs/2101.00001",
                "Ocean warming and solar energy under global climate change.",
                co_auteurs=["Dr. Claire", "Dr. Dan"],
            )
        )
        self.corpus.add_doc(
            DocumentFactory.creer(
                "Hacker News",
                "Solar battery storage",
                "alice",
                datetime(2024, 9, 1),
                "https://example.com/hn2",
                "Solar panels and battery storage are improving rapidly.",
                nb_commentaires=12,
            )
        )

    def tearDown(self):
        Corpus.instance = self._ancien_singleton

    def test_ajout_et_compteurs(self):
        self.assertEqual(self.corpus.ndoc, 3)
        self.assertEqual(self.corpus.naut, 2)
        self.assertEqual(self.corpus.authors["alice"].ndoc, 2)
        self.assertEqual(self.corpus.authors["Dr. Bob"].ndoc, 1)

    def test_singleton(self):
        c1 = Corpus.get_instance("premier")
        c2 = Corpus.get_instance("deuxieme")
        self.assertIs(c1, c2)
        self.assertEqual(c2.nom, "premier")

    def test_tris_et_sources(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.corpus.trier_par_date(2)
        lignes_date = buf.getvalue().strip().splitlines()
        self.assertEqual(len(lignes_date), 2)
        self.assertIn("Alpha ocean warming", lignes_date[0])
        self.assertIn("Zebra climate news", lignes_date[1])

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.corpus.trier_par_titre(3)
        lignes_titre = buf.getvalue().strip().splitlines()
        self.assertIn("Alpha ocean warming", lignes_titre[0])
        self.assertIn("Solar battery storage", lignes_titre[1])
        self.assertIn("Zebra climate news", lignes_titre[2])

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.corpus.afficher_avec_source(2)
        lignes_src = buf.getvalue().strip().splitlines()
        self.assertTrue(lignes_src[0].startswith("Hacker News :"))
        self.assertTrue(lignes_src[1].startswith("Arxiv :"))

    def test_save_and_load_preserves_subclasses(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            chemin = os.path.join(tmpdir, "test_corpus.csv")
            self.corpus.save(chemin)

            recharge = Corpus("recharge")
            recharge.load(chemin)

            self.assertEqual(recharge.ndoc, 3)
            self.assertEqual(recharge.naut, 2)

            self.assertIsInstance(recharge.id2doc[0], HackerNewsDocument)
            self.assertEqual(recharge.id2doc[0].getType(), "Hacker News")
            self.assertEqual(recharge.id2doc[0].get_nbr_commentaires(), 25)

            self.assertIsInstance(recharge.id2doc[1], ArxivDocument)
            self.assertEqual(recharge.id2doc[1].getType(), "Arxiv")
            self.assertEqual(recharge.id2doc[1].get_coauteurs(), ["Dr. Claire", "Dr. Dan"])

            self.assertIsInstance(recharge.id2doc[2], HackerNewsDocument)
            self.assertEqual(recharge.id2doc[2].get_nbr_commentaires(), 12)

    def test_nettoyage_html_et_texte(self):
        brut = 'Un <a href="http://x.fr" rel="nofollow">Lien</a>\navec 123 & <i>Italique</i>!'
        sans_balises = supprimer_balises(brut)
        self.assertNotIn("href", sans_balises)
        self.assertNotIn("<a", sans_balises)
        self.assertIn("Lien", sans_balises)

        propre = nettoyer_texte(brut)
        self.assertEqual(propre, "un lien avec italique")

    def test_search_et_concorde(self):
        passages = self.corpus.search("climate", taille=15)
        self.assertEqual(len(passages), 3)
        self.assertTrue(any(len(p) > len("climate") for p in passages))

        texte_cache = self.corpus._texte_global
        self.assertIsNotNone(texte_cache)
        self.corpus.search("solar")
        self.assertIs(self.corpus._texte_global, texte_cache)

        self.assertEqual(self.corpus.search(""), [])
        self.assertEqual(self.corpus.search("inexistant_xyz"), [])

        df_conc = self.corpus.concorde("solar", taille=10)
        self.assertEqual(list(df_conc.columns), ["contexte gauche", "motif trouvé", "contexte droit"])
        self.assertEqual(len(df_conc), 2)

        df_vide = self.corpus.concorde("inexistant_xyz")
        self.assertTrue(df_vide.empty)
        self.assertEqual(list(df_vide.columns), ["contexte gauche", "motif trouvé", "contexte droit"])

    def test_stats_tf_et_df(self):
        with contextlib.redirect_stdout(io.StringIO()):
            df_freq = self.corpus.stats(n=5)
        ligne_climate = df_freq[df_freq["mot"] == "climate"].iloc[0]
        self.assertEqual(int(ligne_climate["occurrences"]), 3)
        self.assertEqual(int(ligne_climate["nb_docs"]), 2)
        self.assertNotIn("href", self.corpus.vocab)


class TestSearchEngine(unittest.TestCase):
    """Tests unitaires du moteur de recherche TF-IDF (TD 7)."""

    def setUp(self):
        self.corpus = Corpus("moteur_test")
        self.corpus.add_doc(
            DocumentFactory.creer(
                "Hacker News",
                "Doc Climate",
                "alice",
                datetime(2024, 1, 1),
                "http://1",
                "climate climate warming carbon emissions",
                nb_commentaires=5,
            )
        )
        self.corpus.add_doc(
            DocumentFactory.creer(
                "Arxiv",
                "Doc Ocean",
                "bob",
                datetime(2024, 2, 1),
                "http://2",
                "ocean warming currents marine biodiversity",
                co_auteurs=["carol"],
            )
        )
        self.corpus.add_doc(
            DocumentFactory.creer(
                "Hacker News",
                "Doc Solar",
                "charlie",
                datetime(2024, 3, 1),
                "http://3",
                "solar panels battery renewable grid",
                nb_commentaires=9,
            )
        )
        self.moteur = SearchEngine(self.corpus)

    def test_matrices_et_vocab(self):
        mots = list(self.moteur.vocab.keys())
        self.assertEqual(mots, sorted(mots))

        self.assertIsInstance(self.moteur.mat_TF, sparse.csr_matrix)
        self.assertIsInstance(self.moteur.mat_TFxIDF, sparse.csr_matrix)
        self.assertEqual(self.moteur.mat_TF.shape, (3, len(mots)))
        self.assertEqual(self.moteur.mat_TFxIDF.shape, (3, len(mots)))

        self.assertEqual(self.moteur.vocab["climate"]["occurrences"], 2)
        self.assertEqual(self.moteur.vocab["climate"]["nb_docs"], 1)
        self.assertEqual(self.moteur.vocab["warming"]["occurrences"], 2)
        self.assertEqual(self.moteur.vocab["warming"]["nb_docs"], 2)

        idf_climate = self.moteur._idf[self.moteur.vocab["climate"]["id"]]
        idf_warming = self.moteur._idf[self.moteur.vocab["warming"]["id"]]
        self.assertGreater(idf_climate, idf_warming)

    def test_recherche_pertinence_et_filtrage_score_zero(self):
        res_solar = self.moteur.search("solar battery", nb_docs=5)
        self.assertEqual(len(res_solar), 1)
        self.assertEqual(int(res_solar.iloc[0]["doc_id"]), 2)
        self.assertGreater(float(res_solar.iloc[0]["score"]), 0.0)

        res_climate = self.moteur.search("climate warming", nb_docs=5)
        self.assertEqual(len(res_climate), 2)
        self.assertEqual(int(res_climate.iloc[0]["doc_id"]), 0)
        self.assertEqual(int(res_climate.iloc[1]["doc_id"]), 1)
        self.assertGreater(float(res_climate.iloc[0]["score"]), float(res_climate.iloc[1]["score"]))

    def test_recherche_vide_ou_inconnue(self):
        colonnes_attendues = ["rang", "doc_id", "titre", "auteur", "date", "score", "extrait"]
        res_inconnu = self.moteur.search("dinosaure quantique", nb_docs=5)
        self.assertTrue(res_inconnu.empty)
        self.assertEqual(list(res_inconnu.columns), colonnes_attendues)

        res_vide = self.moteur.search("", nb_docs=5)
        self.assertTrue(res_vide.empty)

    def test_recherche_avec_filtres_auteur_et_date(self):
        # "warming" est dans doc 0 (alice, 2024-01-01) et doc 1 (bob, 2024-02-01)
        res_bob = self.moteur.search("warming", nb_docs=5, auteur="bob")
        self.assertEqual(len(res_bob), 1)
        self.assertEqual(res_bob.iloc[0]["auteur"], "bob")

        res_tous = self.moteur.search("warming", nb_docs=5, auteur="Tous")
        self.assertEqual(len(res_tous), 2)

        res_apres_fev = self.moteur.search("warming", nb_docs=5, date_debut=date(2024, 1, 15))
        self.assertEqual(len(res_apres_fev), 1)
        self.assertEqual(res_apres_fev.iloc[0]["date"], "2024-02-01")

        res_avant_fev = self.moteur.search("warming", nb_docs=5, date_fin=date(2024, 1, 15))
        self.assertEqual(len(res_avant_fev), 1)
        self.assertEqual(res_avant_fev.iloc[0]["date"], "2024-01-01")

        res_hors_plage = self.moteur.search("warming", nb_docs=5, date_debut=date(2025, 1, 1))
        self.assertTrue(res_hors_plage.empty)


class TestIntegrationCorpusCSV(unittest.TestCase):
    """Tests d'intégration sur les fichiers de données réels du projet."""

    def test_discours_us_csv_present(self):
        chemin_us = os.path.join(os.path.dirname(os.path.abspath(__file__)), "discours_US.csv")
        if not os.path.exists(chemin_us):
            self.skipTest("discours_US.csv absent")

        df = pd.read_csv(chemin_us, sep="\t")
        self.assertEqual(len(df), 164)
        self.assertEqual(set(df["speaker"].unique()), {"CLINTON", "TRUMP"})

    def test_corpus_csv_reel(self):
        chemin_csv = os.path.join(os.path.dirname(os.path.abspath(__file__)), "corpus.csv")
        if not os.path.exists(chemin_csv):
            self.skipTest("corpus.csv absent")

        corpus = Corpus("integration")
        corpus.load(chemin_csv)

        self.assertGreater(corpus.ndoc, 0)
        types = {doc.getType() for doc in corpus.id2doc.values()}
        self.assertIn("Hacker News", types)
        self.assertIn("Arxiv", types)
        self.assertNotIn("Document", types)

        hn_docs = [d for d in corpus.id2doc.values() if isinstance(d, HackerNewsDocument)]
        arx_docs = [d for d in corpus.id2doc.values() if isinstance(d, ArxivDocument)]
        self.assertGreater(len(hn_docs), 0)
        self.assertGreater(len(arx_docs), 0)
        self.assertTrue(any(d.get_nbr_commentaires() > 0 for d in hn_docs))
        self.assertTrue(any(len(d.get_coauteurs()) > 0 for d in arx_docs))

        moteur = SearchEngine(corpus)
        res = moteur.search("climate change", nb_docs=5)
        self.assertGreater(len(res), 0)
        self.assertTrue((res["score"] > 0).all())
        scores = list(res["score"])
        self.assertEqual(scores, sorted(scores, reverse=True))


if __name__ == "__main__":
    unittest.main(verbosity=2)
