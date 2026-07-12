import pandas as pd
from scripts.kpi_utils import fichier_est_vide, controle_qualite
from scripts.kpi_utils import (
    fichier_est_vide,
    controle_qualite,
    calculer_indicateurs_globaux,
    top_produits,
    ca_par_categorie,
    ca_par_region,
    evolution_mensuelle,
    detail_categorie,
)


def df_exemple():
    # jeu de donnees fabrique a la main, valeurs connues d'avance
    # utilise par tous les tests de ce fichier
    return pd.DataFrame({
        "date": ["2017-01-05", "2017-01-10", "2017-02-01", "2017-02-15"],
        "produit": ["bed_bath_table", "bed_bath_table", "health_beauty", "auto"],
        "quantite": [1, 1, 1, 1],
        "prix": [100.0, 50.0, 80.0, 200.0],
        "montant": [100.0, 50.0, 80.0, 200.0],
        "region": ["SP", "SP", "RJ", "SP"],
        "client": ["c1", "c2", "c3", "c1"],
        "order_id": ["o1", "o2", "o3", "o4"],
        "order_item_id": [1, 1, 1, 1],
    })


def test_fichier_est_vide_sur_dataframe_vide():
    df = pd.DataFrame()
    assert fichier_est_vide(df) is True


def test_fichier_est_vide_sur_dataframe_rempli():
    df = df_exemple()
    assert fichier_est_vide(df) is False


def test_controle_qualite_rejette_montant_negatif():
    df = df_exemple()
    df.loc[0, "montant"] = -10
    df_valide, df_invalide, stats = controle_qualite(df)
    assert stats["lignes_invalides"] == 1
    assert stats["lignes_valides"] == 3


def test_controle_qualite_rejette_quantite_invalide():
    df = df_exemple()
    df.loc[0, "quantite"] = 0
    df_valide, df_invalide, stats = controle_qualite(df)
    assert stats["lignes_invalides"] == 1
    assert stats["lignes_valides"] == 3


def test_controle_qualite_garde_donnees_propres():
    df = df_exemple()
    df_valide, df_invalide, stats = controle_qualite(df)
    assert stats["lignes_totales"] == 4
    assert stats["lignes_valides"] == 4
    assert stats["lignes_invalides"] == 0

def test_calculer_indicateurs_globaux():
    df = df_exemple()
    indicateurs = calculer_indicateurs_globaux(df)
    assert indicateurs["nb_commandes"] == 4
    assert indicateurs["nb_clients"] == 3
    assert indicateurs["chiffre_affaires"] == 430.0

def test_top_produits_trie_par_volume():
    df = df_exemple()
    resultat = top_produits(df, n=10)
    # bed_bath_table apparait deux fois dans notre jeu de donnees
    # donc doit arriver en premier, trie par volume de vente
    assert resultat[0]["produit"] == "bed_bath_table"
    assert resultat[0]["sales"] == 2

def test_ca_par_categorie():
    df = df_exemple()
    resultat = ca_par_categorie(df)
    categorie_bed = next(c for c in resultat if c["categorie"] == "bed_bath_table")
    assert categorie_bed["chiffre_affaires"] == 150.0


def test_ca_par_region():
    df = df_exemple()
    resultat = ca_par_region(df)
    region_sp = next(r for r in resultat if r["region"] == "SP")
    assert region_sp["chiffre_affaires"] == 350.0

def test_evolution_mensuelle():
    df = df_exemple()
    resultat = evolution_mensuelle(df)
    mois_janvier = next(m for m in resultat if m["mois"] == "2017-01")
    assert mois_janvier["chiffre_affaires"] == 150.0


def test_detail_categorie():
    df = df_exemple()
    resultat = detail_categorie(df, "auto")
    assert resultat["categorie"] == "auto"
    assert resultat["sales"] == 1
    assert resultat["revenue"] == 200.0