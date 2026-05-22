"""
core.py (Янин Алексей Андреевич, БИСО-03-23)
Ядро ИАС для сети электроники: ETL, DWH, Аналитика.
"""
import os
import sqlite3
import hashlib
import pandas as pd
import numpy as np

DB_FILE = os.path.join(os.path.dirname(__file__), "electronics.db")
DATA_DIR = os.path.join(os.path.dirname(__file__), "data_electronics")

class DataExtractor:
    """Отвечает за чтение CSV и первичную очистку данных (Extract & Transform)."""
    
    def __init__(self, data_path=DATA_DIR):
        self.data_path = data_path

    def process_data(self):
        logs = []
        try:
            df_sales = pd.read_csv(os.path.join(self.data_path, "sales.csv"))
            df_products = pd.read_csv(os.path.join(self.data_path, "products.csv"))
            df_stores = pd.read_csv(os.path.join(self.data_path, "stores.csv"))
            logs.append("CSV файлы успешно загружены.")
        except FileNotFoundError as e:
            raise RuntimeError(f"Отсутствуют файлы данных: {e}")

        initial_len = len(df_sales)

        # 1. Удаление полных дубликатов
        df_sales = df_sales.drop_duplicates()
        
        # 2. Обработка пропусков в цене (NaN)
        df_sales = df_sales.dropna(subset=['price'])
        
        # 3. Фильтрация выбросов цен (убираем слишком дешевые или дорогие товары)
        # Оставляем цены от 1000 до 200000 руб.
        df_sales = df_sales[(df_sales['price'] >= 1000) & (df_sales['price'] <= 200000)]

        # 4. Проверка ссылочной целостности
        valid_pids = df_products['product_id'].unique()
        valid_sids = df_stores['store_id'].unique()
        df_sales = df_sales[df_sales['product_id'].isin(valid_pids) & df_sales['store_id'].isin(valid_sids)]

        # 5. Преобразования форматов и дат
        df_sales['date'] = pd.to_datetime(df_sales['date'])
        df_sales['year'] = df_sales['date'].dt.year
        df_sales['month'] = df_sales['date'].dt.month
        df_sales['quarter'] = df_sales['date'].dt.quarter
        df_sales['date'] = df_sales['date'].dt.strftime('%Y-%m-%d')
        
        df_sales['revenue'] = (df_sales['quantity'] * df_sales['price']).round(2)
        
        logs.append(f"Очистка завершена. Удалено дубликатов и аномалий: {initial_len - len(df_sales)}")
        return df_sales, df_products, df_stores, logs


class WarehouseBuilder:
    """Отвечает за работу с БД SQLite (Load & Data Mart)."""
    
    def __init__(self, db_path=DB_FILE):
        self.db_path = db_path

    def _connect(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        return sqlite3.connect(self.db_path)

    def load_to_db(self, df_sales, df_products, df_stores):
        """Транзакционная загрузка данных."""
        # DDL Схемы "Звезда"
        ddl = [
            "CREATE TABLE IF NOT EXISTS dim_product (product_id INTEGER PRIMARY KEY, product_name TEXT, category TEXT, supplier TEXT);",
            "CREATE TABLE IF NOT EXISTS dim_store (store_id INTEGER PRIMARY KEY, city TEXT, district TEXT, store_type TEXT);",
            """CREATE TABLE IF NOT EXISTS fact_sales (
                sale_id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT, year INTEGER, month INTEGER, quarter INTEGER, 
                product_id INTEGER, store_id INTEGER, quantity INTEGER, price REAL, revenue REAL,
                FOREIGN KEY(product_id) REFERENCES dim_product(product_id),
                FOREIGN KEY(store_id) REFERENCES dim_store(store_id)
            );"""
        ]
        
        with self._connect() as conn:
            try:
                conn.execute("BEGIN TRANSACTION;")
                for query in ddl: conn.execute(query)
                
                conn.execute("DELETE FROM fact_sales;")
                conn.execute("DELETE FROM dim_product;")
                conn.execute("DELETE FROM dim_store;")
                
                df_products.to_sql('dim_product', conn, if_exists='append', index=False)
                df_stores.to_sql('dim_store', conn, if_exists='append', index=False)
                df_sales.to_sql('fact_sales', conn, if_exists='append', index=False)
                
                conn.commit()
                return "Данные успешно загружены в БД."
            except Exception as e:
                conn.rollback()
                raise RuntimeError(f"Ошибка БД. Откат транзакции: {e}")

    def create_datamart(self):
        """Сборка витрины данных."""
        query = """
        CREATE TABLE IF NOT EXISTS datamart_sales AS
        SELECT 
            fs.year, fs.quarter, fs.month,
            dp.category, dp.supplier, dp.product_id, dp.product_name,
            ds.city, ds.store_type, ds.store_id,
            SUM(fs.quantity) as total_qty,
            SUM(fs.revenue) as total_rev,
            AVG(fs.revenue) as avg_check,
            COUNT(fs.sale_id) as tx_count
        FROM fact_sales fs
        JOIN dim_product dp ON fs.product_id = dp.product_id
        JOIN dim_store ds ON fs.store_id = ds.store_id
        GROUP BY fs.year, fs.quarter, fs.month, dp.category, dp.supplier, dp.product_id, dp.product_name, ds.city, ds.store_type, ds.store_id;
        """
        with self._connect() as conn:
            conn.execute("DROP TABLE IF EXISTS datamart_sales;")
            conn.execute(query)
            conn.commit()
            count = conn.execute("SELECT COUNT(*) FROM datamart_sales;").fetchone()[0]
            return f"Витрина данных создана. Строк: {count}"

    def check_integrity(self):
        """Проверка таблиц и MD5 хеш."""
        results = []
        with self._connect() as conn:
            for tbl in ['dim_product', 'dim_store', 'fact_sales']:
                try:
                    cnt = conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
                    results.append(f"{tbl}: OK ({cnt})")
                except:
                    results.append(f"{tbl}: FAIL")
        
        md5 = hashlib.md5(str(results).encode()).hexdigest()
        return results, md5


class SalesAnalyzer:
    """Бизнес-логика, АВС/XYZ анализ и отчеты."""
    
    def __init__(self, builder: WarehouseBuilder):
        self.builder = builder

    def _get_mart(self, query="SELECT * FROM datamart_sales"):
        with self.builder._connect() as conn:
            return pd.read_sql_query(query, conn)

    def analyze_abc(self) -> pd.DataFrame:
        df = self._get_mart("SELECT product_id, product_name, SUM(total_rev) as revenue FROM datamart_sales GROUP BY product_id, product_name ORDER BY revenue DESC")
        if df.empty: return pd.DataFrame()
        
        df['cumsum_pct'] = (df['revenue'].cumsum() / df['revenue'].sum()) * 100
        df['Class'] = np.select([df['cumsum_pct'] <= 80, df['cumsum_pct'] <= 95], ['A', 'B'], 'C')
        df['revenue'] = df['revenue'].round(2)
        df['cumsum_pct'] = df['cumsum_pct'].round(2)
        return df

    def analyze_xyz(self) -> pd.DataFrame:
        df = self._get_mart("SELECT product_id, product_name, year, month, SUM(total_qty) as qty FROM datamart_sales GROUP BY product_id, product_name, year, month")
        if df.empty: return pd.DataFrame()

        # Использование метода .agg для расчета CV
        res = df.groupby(['product_id', 'product_name'])['qty'].agg(
            mean='mean',
            std='std'
        ).reset_index()
        
        res['std'] = res['std'].fillna(0)
        res['CV'] = np.where(res['mean'] > 0, (res['std'] / res['mean']) * 100, 0)
        res['Class'] = np.select([res['CV'] <= 10, res['CV'] <= 25], ['X', 'Y'], 'Z')
        res['CV'] = res['CV'].round(2)
        return res

    def matrix_abc_xyz(self) -> pd.DataFrame:
        abc = self.analyze_abc()[['product_id', 'product_name', 'revenue', 'Class']]
        xyz = self.analyze_xyz()[['product_id', 'CV', 'Class']]
        merged = pd.merge(abc, xyz, on='product_id', suffixes=('_ABC', '_XYZ'))
        merged['Matrix'] = merged['Class_ABC'] + merged['Class_XYZ']
        return merged

    def revenue_dynamics(self, category="All"):
        q = "SELECT year, month, SUM(total_rev) as rev FROM datamart_sales"
        p = ()
        if category != "All":
            q += " WHERE category = ?"
            p = (category,)
        q += " GROUP BY year, month ORDER BY year, month"
        
        df = self._get_mart(q) if not p else pd.read_sql_query(q, self.builder._connect(), params=p)
        if not df.empty:
            df['period'] = df['year'].astype(str) + "-" + df['month'].astype(str).str.zfill(2)
            df['rev'] = df['rev'].round(2)
        return df

    def get_cats(self):
        df = self._get_mart("SELECT DISTINCT category FROM datamart_sales")
        return df['category'].tolist()

    # --- Отчеты ---
    def top_10_products(self):
        df = self._get_mart("SELECT product_name, category, SUM(total_rev) as revenue FROM datamart_sales GROUP BY product_id ORDER BY revenue DESC LIMIT 10")
        df.insert(0, '#', range(1, len(df)+1))
        return df

    def top_5_stores(self):
        df = self._get_mart("SELECT city, store_type, AVG(avg_check) as average_bill FROM datamart_sales GROUP BY store_id ORDER BY average_bill DESC LIMIT 5")
        df.insert(0, '#', range(1, len(df)+1))
        return df

    def suppliers_report(self):
        df = self._get_mart("SELECT supplier, SUM(total_rev) as revenue FROM datamart_sales GROUP BY supplier ORDER BY revenue DESC")
        df.insert(0, '#', range(1, len(df)+1))
        return df