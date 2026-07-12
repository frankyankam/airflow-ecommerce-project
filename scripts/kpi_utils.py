
import pandas as pd 

def fichier_est_vide(df):
    return len(df) == 0

def controle_qualite(df):
    df = df.copy()

    montant_invalide = df["montant"] < 0
    quantite_invalide = df["quantite"] <= 0
    ligne_dupliquee = df.duplicated(subset=["order_id", "order_item_id"], keep="first")

    ligne_invalide = montant_invalide | quantite_invalide | ligne_dupliquee

    df_valide = df[~ligne_invalide].copy()
    df_invalide = df[ligne_invalide].copy()

    stats = {
        "lignes_totales": len(df),
        "lignes_valides": len(df_valide),
        "lignes_invalides": len(df_invalide),
    }

    return df_valide, df_invalide, stats 

def calculer_indicateurs_globaux(df):
    nb_commandes = df["order_id"].nunique()
    nb_clients = df["client"].nunique()
    chiffre_affaires = df["montant"].sum()
    panier_moyen = df.groupby("order_id")["montant"].sum().mean()

    return {
        "nb_commandes": int(nb_commandes),
        "nb_clients": int(nb_clients),
        "chiffre_affaires": float(round(chiffre_affaires, 2)),
        "panier_moyen": float(round(panier_moyen, 2)),
    }


def top_produits(df, n=10):
    # on regroupe les lignes par categorie de produit
    # sales = nombre d'unites vendues (une ligne = une unite)
    # revenue = chiffre d'affaires genere par cette categorie
    resultat = (
        df.groupby("produit")
        .agg(sales=("produit", "count"), revenue=("montant", "sum"))
        .sort_values("sales", ascending=False)  # tri par volume, conforme au sujet
        .head(n)
        .reset_index()
    )

    resultat["revenue"] = resultat["revenue"].round(2)

    # conversion en liste de dictionnaires pour correspondre
    # au format attendu dans le document MongoDB du sujet
    return resultat.to_dict(orient="records")

def ca_par_categorie(df):
    # chiffre d'affaires total genere par chaque categorie de produit
    resultat = (
        df.groupby("produit")["montant"]
        .sum()
        .round(2)
        .sort_values(ascending=False)
        .reset_index()
        .rename(columns={"produit": "categorie", "montant": "chiffre_affaires"})
    )

    return resultat.to_dict(orient="records")


def ca_par_region(df):
    # chiffre d'affaires total genere par region du client
    resultat = (
        df.groupby("region")["montant"]
        .sum()
        .round(2)
        .sort_values(ascending=False)
        .reset_index()
        .rename(columns={"montant": "chiffre_affaires"})
    )

    return resultat.to_dict(orient="records")


def evolution_mensuelle(df):
    # on convertit la colonne date en vrai type datetime pour pouvoir extraire le mois
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df["mois"] = df["date"].dt.to_period("M").astype(str)

    resultat = ( 
        df.groupby("mois")["montant"]
        .sum()
        .round(2)
        .reset_index()
        .rename(columns={"montant": "chiffre_affaires"})
        .sort_values("mois")
    )

    return resultat.to_dict(orient="records")

def detail_categorie(df, categorie):
    # calcule le detail d'une seule categorie de produit
    # utilise par les tests, gardee comme fonction utilitaire disponible
    sous_ensemble = df[df["produit"] == categorie]

    return {
        "categorie": categorie,
        "sales": int(len(sous_ensemble)),
        "revenue": float(round(sous_ensemble["montant"].sum(), 2)),
    }
