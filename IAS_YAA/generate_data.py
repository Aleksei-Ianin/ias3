"""
generate_data.py (Янин Алексей Андреевич, БИСО-03-23)
Скрипт для генерации исходных датасетов (ниша: Электроника).
"""
import pandas as pd
import numpy as np
import os
import random
from datetime import datetime, timedelta

# Определяем пути и создаем папку для данных
DATA_DIR = os.path.join(os.getcwd(), 'data_electronics')
os.makedirs(DATA_DIR, exist_ok=True)

print(f"Запуск генерации данных для Алексея Янина в папку: {DATA_DIR}...")

# --- 1. Генерация справочника "Товары" ---
# 15 уникальных позиций электроники
electronics_products = {
    'product_id': [301, 302, 303, 304, 305, 306, 307, 308, 309, 310, 311, 312, 313, 314, 315],
    'product_name': [
        'Телевизор 55" 4K', 'Саундбар Atmos', 'Игровая приставка Gen9',
        'Ноутбук Pro 16"', 'Монитор 27" IPS', 'Клавиатура механика',
        'Смартфон Flagship', 'Планшет 11"', 'Наушники TWS',
        'Холодильник NoFrost', 'Стиральная машина', 'Пылесос робот',
        'Кофемашина авто', 'Микроволновка', 'Блендер погружной'
    ],
    'category': [
        'ТВ и Аудио', 'ТВ и Аудио', 'ТВ и Аудио',
        'Компьютеры', 'Компьютеры', 'Компьютеры',
        'Мобильные устройства', 'Мобильные устройства', 'Мобильные устройства',
        'Крупная техника', 'Крупная техника', 'Мелкая техника',
        'Мелкая техника', 'Мелкая техника', 'Мелкая техника'
    ],
    'supplier': [
        'Sony Corp', 'Sony Corp', 'Sony Corp',
        'FruitInc', 'FruitInc', 'LogiDevices',
        'SamSolution', 'FruitInc', 'SamSolution',
        'EuroGoods', 'EuroGoods', 'RoboClean',
        'CoffeeMakers', 'EuroGoods', 'RoboClean'
    ]
}
df_products = pd.DataFrame(electronics_products)
# Специально сохраняем в UTF-8 без BOM, чтобы усложнить ETL (потребует указания кодировки)
df_products.to_csv(os.path.join(DATA_DIR, 'products.csv'), index=False, encoding='utf-8')


# --- 2. Генерация справочника "Магазины" ---
# 5 магазинов в крупных городах
electronics_stores = {
    'store_id': [21, 22, 23, 24, 25],
    'city': ['Нижний Новгород', 'Екатеринбург', 'Новосибирск', 'Челябинск', 'Омск'],
    'district': ['Автозаводский', 'Центральный', 'Ленинский', 'Калининский', 'Кировский'],
    'store_type': ['Гипермаркет', 'Гипермаркет', 'Супермаркет', 'Супермаркет', 'Минимаркет']
}
df_stores = pd.DataFrame(electronics_stores)
df_stores.to_csv(os.path.join(DATA_DIR, 'stores.csv'), index=False, encoding='utf-8')


# --- 3. Генерация транзакций "Продажи" ---
# Увеличим объем до 2000 записей (чтобы статистика отличалась)
num_records = 2000
start_date = datetime(2025, 1, 1)

# Базовые цены электроники
price_map = {
    301: 75000, 302: 25000, 303: 55000, 304: 150000, 305: 35000, 306: 8000,
    307: 90000, 308: 60000, 309: 15000, 310: 85000, 311: 45000, 312: 20000,
    313: 40000, 314: 12000, 315: 5000
}

sales_data = []
for _ in range(num_records):
    p_id = random.choice(electronics_products['product_id'])
    s_id = random.choice(electronics_stores['store_id'])
    
    # Крупную технику берут реже 1 шт, мелкую и аксессуары - чаще
    if p_id in [301, 304, 310, 311]:
        qty = random.randint(1, 2)
    elif p_id in [306, 309, 315]:
        qty = random.randint(1, 5)
    else:
        qty = random.randint(1, 3)
        
    price = price_map[p_id]
    
    # Случайная дата в течение года
    date_sale = start_date + timedelta(days=random.randint(0, 364))
    
    sales_data.append({
        'date': date_sale.strftime('%Y-%m-%d'),
        'product_id': p_id,
        'store_id': s_id,
        'quantity': qty,
        'price': price
    })

df_sales = pd.DataFrame(sales_data)

# --- Внедрение "грязных" данных (Тестирование ETL для Алексея) ---
# Новая логика аномалий: пустые цены, выбросы в ценах, дубликаты.

# 1. Пропуски в поле ЦЕНА (NaN) - ETL должен будет их удалить
missing_price_indices = random.sample(range(num_records), 20)
df_sales.loc[missing_price_indices, 'price'] = np.nan

# 2. Аномально низкие/высокие цены (выбросы) - ETL должен будет их исправить
# Например, телевизор (301) за 1000 руб или Монитор (305) за 500 тыс.
df_sales.loc[50, 'price'] = 1000   # Неверная цена для p_id 301
df_sales.loc[51, 'price'] = 500000 # Неверная цена для p_id 305

# 3. Дубликаты строк (Полные дубли) - ETL должен будет их дедуплицировать
df_sales = pd.concat([df_sales, df_sales.iloc[100:105]], ignore_index=True)

df_sales.to_csv(os.path.join(DATA_DIR, 'sales.csv'), index=False, encoding='utf-8')

print(f"Данные успешно сгенерированы в папке 'data_electronics'. Всего записей фактов: {len(df_sales)}.")
print("Созданы аномалии: пустые цены (NaN), выбросы в ценах, полные дубликаты.")