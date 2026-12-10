"""Arquivos esperados da base Olist e o contrato de colunas de cada um.

Se o Kaggle mudar um cabeçalho, a ingestão falha em vez de carregar dados desalinhados.
"""

ARQUIVOS: dict[str, tuple[str, list[str]]] = {
    "olist_orders_dataset.csv": ("orders", [
        "order_id", "customer_id", "order_status", "order_purchase_timestamp", "order_approved_at",
        "order_delivered_carrier_date", "order_delivered_customer_date", "order_estimated_delivery_date",
    ]),
    "olist_order_items_dataset.csv": ("order_items", [
        "order_id", "order_item_id", "product_id", "seller_id", "shipping_limit_date", "price", "freight_value",
    ]),
    "olist_order_payments_dataset.csv": ("order_payments", [
        "order_id", "payment_sequential", "payment_type", "payment_installments", "payment_value",
    ]),
    "olist_order_reviews_dataset.csv": ("order_reviews", [
        "review_id", "order_id", "review_score", "review_comment_title", "review_comment_message",
        "review_creation_date", "review_answer_timestamp",
    ]),
    "olist_customers_dataset.csv": ("customers", [
        "customer_id", "customer_unique_id", "customer_zip_code_prefix", "customer_city", "customer_state",
    ]),
    "olist_sellers_dataset.csv": ("sellers", [
        "seller_id", "seller_zip_code_prefix", "seller_city", "seller_state",
    ]),
    "olist_products_dataset.csv": ("products", [
        "product_id", "product_category_name", "product_name_lenght", "product_description_lenght",
        "product_photos_qty", "product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm",
    ]),
    "olist_geolocation_dataset.csv": ("geolocation", [
        "geolocation_zip_code_prefix", "geolocation_lat", "geolocation_lng", "geolocation_city", "geolocation_state",
    ]),
    "product_category_name_translation.csv": ("product_category_translation", [
        "product_category_name", "product_category_name_english",
    ]),
}
