"""
main.py (Янин Алексей Андреевич, БИСО-03-23)
Точка запуска ИАС (Графика / Консоль)
"""
import sys
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

def start_gui():
    from gui import ElectronicsApp
    app = ElectronicsApp()
    app.mainloop()

def start_cli():
    from core import DataExtractor, WarehouseBuilder, SalesAnalyzer
    
    extr = DataExtractor()
    bldr = WarehouseBuilder()
    anlz = SalesAnalyzer(bldr)
    
    print("="*40)
    print(" ИАС ЭЛЕКТРОНИКА - КОНСОЛЬНЫЙ РЕЖИМ")
    print(" Разработчик: Янин А.А. (БИСО-03-23)")
    print("="*40)
    
    while True:
        print("\n[1] Выполнить ETL (Извлечение, Очистка, Запись)")
        print("[2] Построить витрину Data Mart")
        print("[3] Вывести матрицу ABC-XYZ")
        print("[4] Сформировать отчет: Топ-10 товаров")
        print("[5] Проверить целостность БД (MD5)")
        print("[0] Выход")
        
        choice = input("\nВыберите опцию: ")
        
        try:
            if choice == "0":
                break
            elif choice == "1":
                df_s, df_p, df_st, logs = extr.process_data()
                print("\n".join(logs))
                print(bldr.load_to_db(df_s, df_p, df_st))
            elif choice == "2":
                print(bldr.create_datamart())
            elif choice == "3":
                print(anlz.matrix_abc_xyz().head(20).to_string(index=False))
            elif choice == "4":
                print(anlz.top_10_products().to_string(index=False))
            elif choice == "5":
                res, hsh = bldr.check_integrity()
                print("\n".join(res))
                print(f"ХЕШ: {hsh}")
            else:
                print("Неизвестная команда!")
        except Exception as e:
            print(f"ОШИБКА ВЫПОЛНЕНИЯ: {e}")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--cli":
        start_cli()
    else:
        try:
            start_gui()
        except Exception as e:
            print(f"Не удалось запустить GUI: {e}. Переход в консольный режим.")
            start_cli()