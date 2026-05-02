"""
data_loader.py
==============
Tập trung toàn bộ logic đọc và merge dữ liệu cho Datathon 2026.

Quy tắc sử dụng:
- Hàm load_*()        : đọc 1 bảng duy nhất, không side-effect
- Hàm get_*()         : merge 2+ bảng, trả về view đã sẵn sàng để phân tích
- Dữ liệu gốc (raw/)  : KHÔNG bao giờ ghi đè
- parse_dates          : luôn được khai báo rõ ràng ở đây, không làm ở notebook

Cách import:
    import sys
    sys.path.append('../src')        # nếu chạy từ notebooks/
    from data_loader import load_sales, get_orders_with_geo

    # Hoặc nếu có __init__.py:
    from src.data_loader import load_sales
"""

import pandas as pd
import numpy as np
from pathlib import Path

# ─────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"


def _path(filename: str) -> Path:
    """Trả về đường dẫn tuyệt đối tới file trong data/raw/."""
    return DATA_DIR / filename


#LOAD ĐƠN LẺ (Master tables)


def load_products() -> pd.DataFrame:
    """
    products.csv — Danh mục sản phẩm.
    Columns: product_id, product_name, category, segment, size, color, price, cogs
    """
    return pd.read_csv(_path("products.csv"))


def load_customers() -> pd.DataFrame:
    """
    customers.csv — Thông tin khách hàng.
    Columns: customer_id, zip, city, signup_date, gender, age_group, acquisition_channel
    """
    return pd.read_csv(_path("customers.csv"), parse_dates=["signup_date"])


def load_promotions() -> pd.DataFrame:
    """
    promotions.csv — Các chiến dịch khuyến mãi.
    Columns: promo_id, promo_name, promo_type, discount_value,
             start_date, end_date, applicable_category, promo_channel,
             stackable_flag, min_order_value
    """
    return pd.read_csv(
        _path("promotions.csv"),
        parse_dates=["start_date", "end_date"],
    )


def load_geography() -> pd.DataFrame:
    """
    geography.csv — Danh sách mã bưu chính các vùng.
    Columns: zip, city, region, district
    """
    return pd.read_csv(_path("geography.csv"))


#LOAD ĐƠN LẺ (Transaction tables)

def load_orders() -> pd.DataFrame:
    """
    orders.csv — Thông tin đơn hàng.
    Columns: order_id, order_date, customer_id, zip,
             order_status, payment_method, device_type, order_source
    """
    return pd.read_csv(_path("orders.csv"), parse_dates=["order_date"])


def load_order_items() -> pd.DataFrame:
    """
    order_items.csv — Chi tiết từng dòng sản phẩm trong đơn.
    Columns: order_id, product_id, quantity, unit_price,
             discount_amount, promo_id, promo_id_2
    Note: low_memory=False để tránh DtypeWarning ở cột promo_id_2.
    """
    return pd.read_csv(_path("order_items.csv"), low_memory=False)


def load_payments() -> pd.DataFrame:
    """
    payments.csv — Thông tin thanh toán (quan hệ 1:1 với orders).
    Columns: order_id, payment_method, payment_value, installments
    """
    return pd.read_csv(_path("payments.csv"))


def load_shipments() -> pd.DataFrame:
    """
    shipments.csv — Thông tin vận chuyển.
    Columns: order_id, ship_date, delivery_date, shipping_fee
    Chỉ tồn tại cho đơn shipped / delivered / returned.
    """
    return pd.read_csv(
        _path("shipments.csv"),
        parse_dates=["ship_date", "delivery_date"],
    )


def load_returns() -> pd.DataFrame:
    """
    returns.csv — Các sản phẩm bị trả lại.
    Columns: return_id, order_id, product_id, return_date,
             return_reason, return_quantity, refund_amount
    """
    return pd.read_csv(_path("returns.csv"), parse_dates=["return_date"])


def load_reviews() -> pd.DataFrame:
    """
    reviews.csv — Đánh giá sản phẩm sau giao hàng.
    Columns: review_id, order_id, product_id, customer_id,
             review_date, rating, review_title
    """
    return pd.read_csv(_path("reviews.csv"), parse_dates=["review_date"])


#LOAD ĐƠN LẺ (Analytical / Operational)

def load_sales(split: str = "train") -> pd.DataFrame:
    """
    sales.csv hoặc sales_test.csv — Dữ liệu doanh thu theo ngày.
    Columns: Date, Revenue, COGS

    Args:
        split: "train" (2012-2022) | "test" (2023-2024) | "sample" (submission template)
    """
    mapping = {
        "train": "sales.csv",
        "test": "sales_test.csv",
        "sample": "sample_submission.csv",
    }
    if split not in mapping:
        raise ValueError(f"split phải là một trong: {list(mapping.keys())}")
    return pd.read_csv(_path(mapping[split]), parse_dates=["Date"])


def load_inventory(enhanced: bool = False) -> pd.DataFrame:
    """
    inventory.csv hoặc inventory_enhanced.csv — Tồn kho cuối tháng.
    Columns: snapshot_date, product_id, stock_on_hand, units_received,
             units_sold, stockout_days, days_of_supply, fill_rate,
             stockout_flag, overstock_flag, reorder_flag, sell_through_rate,
             product_name, category, segment, year, month

    Args:
        enhanced: True để đọc inventory_enhanced.csv (có thêm chỉ số dẫn xuất)
    """
    filename = "inventory_enhanced.csv" if enhanced else "inventory.csv"
    return pd.read_csv(_path(filename), parse_dates=["snapshot_date"])


def load_web_traffic() -> pd.DataFrame:
    """
    web_traffic.csv — Lưu lượng truy cập website hàng ngày.
    Columns: date, sessions, unique_visitors, page_views,
             bounce_rate, avg_session_duration_sec,
             conversion_rate, traffic_source
    """
    return pd.read_csv(_path("web_traffic.csv"), parse_dates=["date"])


# HÀM TIỆN ÍCH (Utility merges)


def get_orders_with_geo() -> pd.DataFrame:
    """
    orders + geography → thêm region, district vào mỗi đơn hàng.
    Dùng cho: phân tích doanh thu theo vùng, Câu 7 MCQ.

    Returns:
        DataFrame orders với thêm cột: region, district (từ geography)
    """
    orders = load_orders()
    geo = load_geography()[["zip", "region", "district"]]
    return orders.merge(geo, on="zip", how="left")


def get_order_items_enriched() -> pd.DataFrame:
    """
    order_items + products → thêm category, segment, size, color, price, cogs.
    Dùng cho: phân tích doanh thu theo sản phẩm, EDA phần 2.

    Returns:
        DataFrame order_items với đầy đủ thông tin sản phẩm.
        Thêm cột 'line_revenue' = quantity × unit_price - discount_amount
    """
    items = load_order_items()
    products = load_products()
    df = items.merge(products, on="product_id", how="left")
    df["line_revenue"] = df["quantity"] * df["unit_price"] - df["discount_amount"]
    return df


def get_returns_enriched() -> pd.DataFrame:
    """
    returns + products → thêm category, segment, size.
    Dùng cho: phân tích return rate theo size/category, Câu 3 & 9 MCQ.

    Returns:
        DataFrame returns với thêm cột: category, segment, size (từ products)
    """
    returns = load_returns()
    products = load_products()[["product_id", "category", "segment", "size"]]
    return returns.merge(products, on="product_id", how="left")


def get_orders_full() -> pd.DataFrame:
    """
    orders + customers + geography → view đầy đủ thông tin đơn hàng.
    Dùng cho: phân tích hành vi khách hàng theo vùng, age_group, EDA phần 2.

    Returns:
        DataFrame orders với thêm:
        - age_group, gender, acquisition_channel, signup_date (từ customers)
        - region, district (từ geography)
    """
    orders = load_orders()
    customers = load_customers()[
        ["customer_id", "age_group", "gender", "acquisition_channel", "signup_date"]
    ]
    geo = load_geography()[["zip", "region", "district"]]
    return orders.merge(customers, on="customer_id", how="left").merge(
        geo, on="zip", how="left"
    )


def get_revenue_by_order() -> pd.DataFrame:
    """
    orders + order_items + geography → doanh thu theo đơn hàng, có region.
    Dùng cho: Câu 7 MCQ (revenue theo region), EDA phần 2.

    Returns:
        DataFrame với cột: order_id, order_date, region,
        order_status, total_revenue (tổng line_revenue trong đơn)
    """
    items = get_order_items_enriched()[["order_id", "line_revenue"]]
    order_revenue = items.groupby("order_id")["line_revenue"].sum().reset_index()
    order_revenue.rename(columns={"line_revenue": "total_revenue"}, inplace=True)

    orders_geo = get_orders_with_geo()[
        ["order_id", "order_date", "order_status", "region", "customer_id"]
    ]
    return orders_geo.merge(order_revenue, on="order_id", how="left")


def get_customer_order_stats() -> pd.DataFrame:
    """
    orders + customers → thống kê đơn hàng theo từng khách hàng.
    Dùng cho: phân tích RFM, inter-order gap, Câu 1 & 6 MCQ.

    Returns:
        DataFrame với cột:
        - customer_id, age_group, gender, acquisition_channel
        - order_count    : tổng số đơn
        - first_order    : ngày đặt đơn đầu tiên
        - last_order     : ngày đặt đơn gần nhất
        - median_gap_days: trung vị số ngày giữa 2 đơn liên tiếp
    """
    orders = load_orders()
    customers = load_customers()[
        ["customer_id", "age_group", "gender", "acquisition_channel"]
    ]

    # Tính inter-order gap
    orders_sorted = orders.sort_values(["customer_id", "order_date"])
    orders_sorted["gap"] = orders_sorted.groupby("customer_id")["order_date"].diff().dt.days

    stats = (
        orders_sorted.groupby("customer_id")
        .agg(
            order_count=("order_id", "count"),
            first_order=("order_date", "min"),
            last_order=("order_date", "max"),
            median_gap_days=("gap", "median"),
        )
        .reset_index()
    )
    return stats.merge(customers, on="customer_id", how="left")


def get_sales_with_features(split: str = "train") -> pd.DataFrame:
    """
    sales + web_traffic (monthly aggregated) → sales kèm traffic signals.
    Dùng cho: feature engineering Phần 3 (forecasting).

    Args:
        split: "train" | "test" | "sample"

    Returns:
        DataFrame sales với thêm:
        - sessions_monthly, conversion_rate_monthly (từ web_traffic)
        - Thêm log_revenue, log_cogs (log transform)
    """
    sales = load_sales(split)
    traffic = load_web_traffic()

    # Aggregate traffic theo tháng
    traffic["year_month"] = traffic["date"].dt.to_period("M")
    monthly_traffic = (
        traffic.groupby("year_month")
        .agg(
            sessions_monthly=("sessions", "sum"),
            conversion_rate_monthly=("conversion_rate", "mean"),
            bounce_rate_monthly=("bounce_rate", "mean"),
        )
        .reset_index()
    )
    monthly_traffic["year_month"] = monthly_traffic["year_month"].dt.to_timestamp()

    sales["year_month"] = sales["Date"].dt.to_period("M").dt.to_timestamp()
    df = sales.merge(monthly_traffic, on="year_month", how="left").drop(
        columns=["year_month"]
    )

    # Log transform (Revenue và COGS đều > 0)
    if "Revenue" in df.columns and (df["Revenue"] > 0).all():
        df["log_revenue"] = np.log(df["Revenue"])
    if "COGS" in df.columns and (df["COGS"] > 0).all():
        df["log_cogs"] = np.log(df["COGS"])

    return df


# ═════════════════════════════════════════════
# SECTION 5 — QUICK SANITY CHECK
# ═════════════════════════════════════════════

def print_data_summary() -> None:
    """In tóm tắt nhanh tất cả các bảng để verify data đã load đúng."""
    loaders = {
        "products": load_products,
        "customers": load_customers,
        "promotions": load_promotions,
        "geography": load_geography,
        "orders": load_orders,
        "order_items": load_order_items,
        "payments": load_payments,
        "shipments": load_shipments,
        "returns": load_returns,
        "reviews": load_reviews,
        "sales_train": lambda: load_sales("train"),
        "inventory": load_inventory,
        "web_traffic": load_web_traffic,
    }
    print(f"{'Table':<15} {'Rows':>8} {'Cols':>6}  Date range / Notes")
    print("-" * 65)
    for name, fn in loaders.items():
        try:
            df = fn()
            date_cols = [c for c in df.columns if "date" in c.lower() or c == "Date"]
            note = ""
            if date_cols:
                col = date_cols[0]
                note = f"{df[col].min().date()} → {df[col].max().date()}"
            print(f"{name:<15} {len(df):>8,} {len(df.columns):>6}  {note}")
        except FileNotFoundError:
            print(f"{name:<15} {'FILE NOT FOUND':>15}")


if __name__ == "__main__":
    print_data_summary()