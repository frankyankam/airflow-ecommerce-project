import json
import os
from datetime import datetime

import pandas as pd
from airflow.decorators import dag, task
from airflow.operators.python import get_current_context
from airflow.sensors.filesystem import FileSensor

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

FICHIER_SOURCE = "/opt/airflow/data/processed/olist_merged.csv"
FICHIER_ERREURS = "/opt/airflow/data/processed/errors.csv"
FICHIER_VALIDE_TEMP = "/opt/airflow/data/processed/valid_temp.csv"


@dag(
    dag_id="ecommerce_sales_pipeline",
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
    tags=["ecommerce", "olist"],
)
def ecommerce_sales_pipeline():

    attendre_fichier = FileSensor(
        task_id="attendre_fichier",
        filepath=FICHIER_SOURCE,
        poke_interval=10,
        timeout=300,
    )

    @task
    def verifier_fichier_non_vide():
        # etape 3, verifie que le fichier n'est pas vide
        df = pd.read_csv(FICHIER_SOURCE)
        return {"vide": fichier_est_vide(df), "nb_lignes": len(df)}

    @task
    def executer_controle_qualite():
        # etape 4, applique les regles de gestion metier
        df = pd.read_csv(FICHIER_SOURCE)
        df_valide, df_invalide, stats = controle_qualite(df)

        df_invalide.to_csv(FICHIER_ERREURS, index=False)
        df_valide.to_csv(FICHIER_VALIDE_TEMP, index=False)

        return stats

    @task.branch
    def decider_branche(stats: dict, verif: dict):
        # etape 5, decide quel chemin suivre selon l'etat des donnees
        if verif["vide"] or stats["lignes_valides"] == 0:
            return "arret_propre"
        return "calculer_indicateurs"

    @task
    def arret_propre():
        # chemin choisi si le fichier est vide ou sans lignes valides
        return {"status": "partial", "message": "aucune donnee valide a traiter"}

    @task
    def calculer_indicateurs():
        # etapes 6 et 7, chargement des donnees valides et calcul des kpi
        df_valide = pd.read_csv(FICHIER_VALIDE_TEMP)

        indicateurs = calculer_indicateurs_globaux(df_valide)
        top = top_produits(df_valide)
        categories = ca_par_categorie(df_valide)
        regions = ca_par_region(df_valide)
        evolution = evolution_mensuelle(df_valide)

        return {
            "indicateurs": indicateurs,
            "top_produits": top,
            "categories": categories,
            "regions": regions,
            "evolution": evolution,
        }

    @task
    def obtenir_top_10_categories_detail(kpis: dict):
        # on reprend les donnees deja calculees dans ca_par_categorie
        # plutot que de relire le csv, on filtre juste sur les 10 categories du top
        noms_top_10 = {item["produit"] for item in kpis["top_produits"]}
        return [cat for cat in kpis["categories"] if cat["categorie"] in noms_top_10]

    @task
    def analyser_categorie(categorie_data: dict):
        # etape 9, tache dynamique, aucune lecture de fichier ici
        # la donnee est deja recue directement via xcom
        return categorie_data
    
    @task(trigger_rule="all_done")
    def generer_rapport():
        # etape 11, genere un rapport final quel que soit le chemin suivi
        # on va chercher les xcom nous memes, avec une valeur par defaut,
        # pour eviter une erreur si la tache correspondante a ete sautee
        contexte = get_current_context()
        ti = contexte["ti"]

        kpis = ti.xcom_pull(task_ids="calculer_indicateurs", default=None)
        arret = ti.xcom_pull(task_ids="arret_propre", default=None)

        if kpis is not None:
            status = "success"
            resume = kpis["indicateurs"]
        else:
            status = arret["status"] if arret is not None else "failed"
            resume = {}

        return {
            "execution_date": datetime.now().strftime("%Y-%m-%d"),
            "status": status,
            "resume": resume,
        }

    @task(trigger_rule="all_done")
    def stocker_mongodb(rapport: dict):
        # etape 12, stocke le document final dans mongodb
        from pymongo import MongoClient

        contexte = get_current_context()
        ti = contexte["ti"]
        kpis = ti.xcom_pull(task_ids="calculer_indicateurs", default=None)

        client = MongoClient("mongodb://mongo:27017/")
        db = client["ecommerce_analytics"]
        collection = db["sales_metrics"]

        document = {
            "execution_date": rapport["execution_date"],
            "dag_id": "ecommerce_sales_pipeline",
            "dataset": "olist",
            "source_file": "olist_merged.csv",
            "status": rapport["status"],
        }

        if kpis is not None:
            document["global_metrics"] = kpis["indicateurs"]
            document["top_products"] = kpis["top_produits"]
            document["region_metrics"] = kpis["regions"]

        collection.insert_one(document)
        client.close()

        return "document insere"

    verif = verifier_fichier_non_vide()
    stats = executer_controle_qualite()
    branche = decider_branche(stats, verif)

    chemin_arret = arret_propre()
    kpis = calculer_indicateurs()

    top_categories = obtenir_top_10_categories_detail(kpis)
    details = analyser_categorie.expand(categorie_data=top_categories)

    rapport = generer_rapport()
    stockage = stocker_mongodb(rapport)

    attendre_fichier >> verif >> stats >> branche
    branche >> chemin_arret >> rapport
    branche >> kpis >> top_categories >> details >> rapport
    rapport >> stockage


ecommerce_sales_pipeline()