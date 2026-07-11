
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