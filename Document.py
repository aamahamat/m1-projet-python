#_______________________________________________
# Partie 1
#________________________________________________

# 1.1 Création de la classe avec ses attributs
class Document:
    def __init__(self, titre, auteur, date, url, texte):
        self.titre = titre
        self.auteur = auteur
        self.date = date
        self.url = url
        self.texte = texte
        self.type = "Document"

    # 1.2 Affichage
    def afficher(self):
        print("Titre :", self.titre)
        print("L'auteur :", self.auteur)
        print("Date :", self.date)
        print("URL :", self.url)
        print("Texte :", self.texte)

    def getType(self):
        return self.type

    def __str__(self):
        return self.titre


# TD 5 : classes filles et patron usine
class HackerNewsDocument(Document):
    def __init__(self, titre, auteur, date, url, texte, nbr_commentaires=0):
        super().__init__(titre, auteur, date, url, texte)
        self.nbr_commentaires = nbr_commentaires
        self.type = "Hacker News"

    def getType(self):
        return self.type

    def get_nbr_commentaires(self):
        return self.nbr_commentaires

    def set_nbr_commentaires(self, nbr_commentaires):
        if nbr_commentaires < 0:
            print("Le nombre des commentaires ne peut etre négatif.")
        else:
            self.nbr_commentaires = nbr_commentaires

    def __str__(self):
        return (
            f"[Hacker News] {self.titre} | Auteur: {self.auteur} | "
            f"Commentaires: {self.nbr_commentaires} | Date: {self.date} | URL: {self.url}"
        )


class ArxivDocument(Document):
    def __init__(self, titre, auteur, date, url, texte, coauteurs=None):
        super().__init__(titre, auteur, date, url, texte)
        self.coauteurs = list(coauteurs) if coauteurs else []
        self.type = "Arxiv"

    def getType(self):
        return self.type

    def get_coauteurs(self):
        return self.coauteurs

    def set_coauteurs(self, coauteurs):
        if not coauteurs:
            print("Cet article est publié par un seul auteur.")
            self.coauteurs = []
        else:
            self.coauteurs = list(coauteurs)

    def __str__(self):
        coauteurs_str = ", ".join(self.coauteurs) if self.coauteurs else "Aucun"
        return (
            f"[Arxiv] {self.titre} | Auteur: {self.auteur} | "
            f"Co-auteurs: {coauteurs_str} | Date: {self.date} | URL: {self.url}"
        )


class DocumentFactory:
    @staticmethod
    def creer(source, titre, auteur, date, url, texte, nb_commentaires=0, co_auteurs=None):
        if source == "Hacker News":
            return HackerNewsDocument(titre, auteur, date, url, texte, nb_commentaires)
        elif source == "Arxiv":
            return ArxivDocument(titre, auteur, date, url, texte, co_auteurs)
        elif source == "Document":
            return Document(titre, auteur, date, url, texte)
        else:
            raise ValueError("Source inconnue : " + str(source))
