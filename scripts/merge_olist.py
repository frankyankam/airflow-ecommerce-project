import pandas as pd
import os

RAW_DIR = "data/raw"
OUTPUT_DIR = "data/processed"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "olist_merged.csv")


def load_datasets():
    orders = pd.read_csv(os.path.join(RAW_DIR, "olist_orders_dataset.csv"))
    order_items = pd.read_csv(os.path.join(RAW_DIR, "olist_order_items_dataset.csv"))
    customers = pd.read_csv(os.path.join(RAW_DIR, "olist_customers_dataset.csv"))
    products = pd.read_csv(os.path.join(RAW_DIR, "olist_products_dataset.csv"))
    translation = pd.read_csv(os.path.join(RAW_DIR, "product_category_name_translation.csv"))
    return orders, order_items, customers, products, translation


def filter_delivered_orders(orders):
    return orders[orders["order_status"] == "delivered"].copy()


def merge_all(orders, order_items, customers, products, translation):
    df = order_items.merge(orders, on="order_id", how="inner")
    df = df.merge(customers, on="customer_id", how="left")
    df = df.merge(products, on="product_id", how="left")
    df = df.merge(translation, on="product_category_name", how="left")
    return df


def build_final_dataset(df):
    df["product_category_name_english"] = df["product_category_name_english"].fillna("unknown")

    final = pd.DataFrame({
        "date": df["order_purchase_timestamp"],
        "produit": df["product_category_name_english"],
        "quantite": 1,
        "prix": df["price"],
        "montant": df["price"],
        "region": df["customer_state"],
        "client": df["customer_unique_id"],
        "order_id": df["order_id"],
        "order_item_id": df["order_item_id"]
    })
    return final


def main():
    orders, order_items, customers, products, translation = load_datasets()
    orders_delivered = filter_delivered_orders(orders)
    merged = merge_all(orders_delivered, order_items, customers, products, translation)
    final = build_final_dataset(merged)

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    final.to_csv(OUTPUT_FILE, index=False)

    print(f"Fichier consolidé généré : {OUTPUT_FILE}")
    print(f"Nombre de lignes : {len(final)}")
    print(f"Nombre de commandes uniques : {final['order_id'].nunique()}")
    print(f"Nombre de clients uniques : {final['client'].nunique()}")


if __name__ == "__main__":
    main()