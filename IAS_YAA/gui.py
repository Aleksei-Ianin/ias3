"""
gui.py (Янин Алексей Андреевич, БИСО-03-23)
Графический интерфейс ИАС (Темная тема, верхняя навигация)
"""
import os
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext

import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import pandas as pd

# Настройка путей
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core import DataExtractor, WarehouseBuilder, SalesAnalyzer

# Цветовая палитра (Dark Theme)
BG_MAIN = "#1E1E1E"
BG_NAV = "#333333"
FG_TEXT = "#D4D4D4"
BTN_COLOR = "#0E639C"
BTN_ACTIVE = "#1177BB"
ACCENT = "#4FC1FF"

class ElectronicsApp(tk.Tk):
    def __init__(self):
        super().__init__()
        
        self.title("ИАС Электроника - Янин А.А.")
        self.geometry("1150x700")
        self.minsize(950, 600)
        self.configure(bg=BG_MAIN)
        
        # Модули бэкенда
        self.extractor = DataExtractor()
        self.builder = WarehouseBuilder()
        self.analyzer = SalesAnalyzer(self.builder)
        
        # Настройка стилей для ttk
        self.style = ttk.Style(self)
        self.style.theme_use('clam')
        self.style.configure("Treeview", background="#2D2D30", foreground=FG_TEXT, fieldbackground="#2D2D30", borderwidth=0)
        self.style.map('Treeview', background=[('selected', BTN_COLOR)])
        self.style.configure("Treeview.Heading", background="#3E3E42", foreground="white", relief="flat")
        
        self._build_ui()
        self.show_screen("etl")

    def _build_ui(self):
        # 1. Верхняя панель навигации (Top Navbar)
        self.nav_frame = tk.Frame(self, bg=BG_NAV, height=60)
        self.nav_frame.pack(fill="x", side="top")
        self.nav_frame.pack_propagate(False)
        
        tk.Label(self.nav_frame, text="⚡ TECH RETAIL", font=("Segoe UI", 16, "bold"), 
                 bg=BG_NAV, fg=ACCENT).pack(side="left", padx=20)
        
        buttons = [
            ("ETL Процесс", "etl"),
            ("Витрина БД", "mart"),
            ("BI Аналитика", "analytics"),
            ("Отчетность", "reports"),
            ("Справка", "help")
        ]
        
        for text, key in buttons:
            btn = tk.Button(self.nav_frame, text=text, bg=BG_NAV, fg=FG_TEXT, 
                            font=("Segoe UI", 11), relief="flat", activebackground=BTN_ACTIVE, 
                            activeforeground="white", cursor="hand2",
                            command=lambda k=key: self.show_screen(k))
            btn.pack(side="left", padx=10, fill="y", pady=10)
            
        # 2. Главная область контента
        self.content_frame = tk.Frame(self, bg=BG_MAIN)
        self.content_frame.pack(fill="both", expand=True)
        
        # Словарик экранов
        self.screens = {
            "etl": ScreenETL(self.content_frame, self),
            "mart": ScreenMart(self.content_frame, self),
            "analytics": ScreenAnalytics(self.content_frame, self),
            "reports": ScreenReports(self.content_frame, self),
            "help": ScreenHelp(self.content_frame, self)
        }
        
        for screen in self.screens.values():
            screen.grid(row=0, column=0, sticky="nsew")
            
        self.content_frame.grid_rowconfigure(0, weight=1)
        self.content_frame.grid_columnconfigure(0, weight=1)
        
        # 3. Статус-бар
        self.status_lbl = tk.Label(self, text="Система готова", bg=BTN_COLOR, fg="white", anchor="w", font=("Segoe UI", 9))
        self.status_lbl.pack(side="bottom", fill="x")

    def set_status(self, text):
        self.status_lbl.config(text=f"  {text}")
        self.update_idletasks()

    def show_screen(self, key):
        self.screens[key].tkraise()
        self.set_status(f"Открыт раздел: {key.upper()}")


class BaseScreen(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG_MAIN)
        self.app = app

    def build_grid(self, columns):
        frame = tk.Frame(self, bg=BG_MAIN)
        scroll_y = ttk.Scrollbar(frame)
        scroll_x = ttk.Scrollbar(frame, orient="horizontal")
        
        tree = ttk.Treeview(frame, columns=columns, show="headings", 
                            yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=120)
            
        scroll_y.config(command=tree.yview)
        scroll_x.config(command=tree.xview)
        
        scroll_y.pack(side="right", fill="y")
        scroll_x.pack(side="bottom", fill="x")
        tree.pack(side="left", fill="both", expand=True)
        return frame, tree

    def populate(self, tree, df):
        tree.delete(*tree.get_children())
        tree["columns"] = list(df.columns)
        for col in df.columns:
            tree.heading(col, text=col)
            tree.column(col, width=max(100, len(str(col)) * 10))
        for _, row in df.iterrows():
            tree.insert("", "end", values=list(row))


class ScreenETL(BaseScreen):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        
        tk.Label(self, text="Извлечение и трансформация данных", font=("Segoe UI", 16), bg=BG_MAIN, fg=ACCENT).pack(pady=15)
        
        ctrl = tk.Frame(self, bg=BG_MAIN)
        ctrl.pack(pady=5)
        
        tk.Button(ctrl, text="▶ Запустить ETL-пайплайн", bg=BTN_COLOR, fg="white", font=("Segoe UI", 11), 
                  command=self.run_pipeline).pack(side="left", padx=10)
        tk.Button(ctrl, text="🔍 Аудит БД (MD5)", bg="#4CAF50", fg="white", font=("Segoe UI", 11), 
                  command=self.audit_db).pack(side="left", padx=10)
        
        self.log_txt = scrolledtext.ScrolledText(self, bg="#252526", fg="#CE9178", font=("Consolas", 11), height=15)
        self.log_txt.pack(fill="both", expand=True, padx=20, pady=20)

    def log(self, text):
        self.log_txt.insert("end", text + "\n")
        self.log_txt.see("end")

    def run_pipeline(self):
        def job():
            self.app.set_status("ETL в процессе...")
            self.log_txt.delete(1.0, "end")
            try:
                self.log("[ОЖИДАНИЕ] Чтение CSV файлов...")
                df_sales, df_prod, df_stor, logs = self.app.extractor.process_data()
                for line in logs: self.log(f"[ИНФО] {line}")
                
                self.log("[ОЖИДАНИЕ] Сохранение в SQLite...")
                msg = self.app.builder.load_to_db(df_sales, df_prod, df_stor)
                self.log(f"[УСПЕХ] {msg}")
                self.app.set_status("ETL завершен успешно")
            except Exception as e:
                self.log(f"[ОШИБКА] {e}")
                self.app.set_status("Сбой ETL")
        threading.Thread(target=job, daemon=True).start()

    def audit_db(self):
        try:
            res, md5 = self.app.builder.check_integrity()
            messagebox.showinfo("Аудит БД", "\n".join(res) + f"\n\nMD5: {md5}")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))


class ScreenMart(BaseScreen):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        tk.Label(self, text="Сборка аналитической витрины", font=("Segoe UI", 16), bg=BG_MAIN, fg=ACCENT).pack(pady=15)
        
        tk.Button(self, text="Скомпилировать Datamart", bg=BTN_COLOR, fg="white", font=("Segoe UI", 11), 
                  command=self.build).pack(pady=10)
                  
        self.grid_frame, self.tree = self.build_grid([])
        self.grid_frame.pack(fill="both", expand=True, padx=20, pady=20)

    def build(self):
        try:
            self.app.set_status("Сборка витрины...")
            msg = self.app.builder.create_datamart()
            df = self.app.analyzer._get_mart("SELECT * FROM datamart_sales LIMIT 500")
            self.populate(self.tree, df)
            self.app.set_status(msg)
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))


class ScreenAnalytics(BaseScreen):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        
        ctrl = tk.Frame(self, bg=BG_MAIN)
        ctrl.pack(fill="x", padx=20, pady=10)
        
        tk.Button(ctrl, text="Классификация ABC", bg="#569CD6", fg="white", command=lambda: self.run_calc("abc")).pack(side="left", padx=5)
        tk.Button(ctrl, text="Анализ спроса XYZ", bg="#569CD6", fg="white", command=lambda: self.run_calc("xyz")).pack(side="left", padx=5)
        tk.Button(ctrl, text="Сводная матрица", bg="#C586C0", fg="white", command=lambda: self.run_calc("matrix")).pack(side="left", padx=5)
        
        self.cat_var = tk.StringVar(value="All")
        self.combo = ttk.Combobox(ctrl, textvariable=self.cat_var, state="readonly", width=15)
        self.combo.pack(side="left", padx=(30, 5))
        tk.Button(ctrl, text="Построить тренд", bg="#4CAF50", fg="white", command=self.draw_trend).pack(side="left", padx=5)
        
        self.bind("<Visibility>", self.refresh_combo)
        
        self.data_view, self.tree = self.build_grid([])
        self.data_view.pack(fill="both", expand=True, padx=20, pady=5)
        
        self.chart_view = tk.Frame(self, bg=BG_MAIN)
        self.chart_view.pack(fill="both", expand=True, padx=20, pady=5)
        
        # По умолчанию скрываем график
        self.chart_view.pack_forget()

    def refresh_combo(self, e=None):
        try:
            self.combo['values'] = ["All"] + self.app.analyzer.get_cats()
        except: pass

    def run_calc(self, m_type):
        self.chart_view.pack_forget()
        self.data_view.pack(fill="both", expand=True, padx=20, pady=5)
        try:
            if m_type == "abc": df = self.app.analyzer.analyze_abc()
            elif m_type == "xyz": df = self.app.analyzer.analyze_xyz()
            else: df = self.app.analyzer.matrix_abc_xyz()
            self.populate(self.tree, df)
            self.app.set_status("Анализ выполнен")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def draw_trend(self):
        self.data_view.pack_forget()
        self.chart_view.pack(fill="both", expand=True, padx=20, pady=5)
        try:
            cat = self.cat_var.get()
            df = self.app.analyzer.revenue_dynamics(cat)
            
            for w in self.chart_view.winfo_children(): w.destroy()
            
            # Настройка тёмной темы для графика
            plt.style.use('dark_background')
            fig, ax = plt.subplots(figsize=(8, 4))
            ax.plot(df['period'], df['rev'], marker='o', color=ACCENT, linewidth=2)
            ax.fill_between(df['period'], df['rev'], color=ACCENT, alpha=0.3)
            ax.set_title(f"Динамика продаж: {cat}")
            
            canvas = FigureCanvasTkAgg(fig, master=self.chart_view)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True)
            self.app.set_status("График тренда построен")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))


class ScreenReports(BaseScreen):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        
        ctrl = tk.Frame(self, bg=BG_MAIN)
        ctrl.pack(pady=15)
        
        reports = [("Топ-10 Электроники", self.app.analyzer.top_10_products),
                   ("Топ-5 Магазинов сети", self.app.analyzer.top_5_stores),
                   ("Сводка по поставщикам", self.app.analyzer.suppliers_report)]
                   
        for txt, cmd in reports:
            tk.Button(ctrl, text=txt, bg=BG_NAV, fg="white", font=("Segoe UI", 10), 
                      command=lambda c=cmd: self.load_rep(c)).pack(side="left", padx=5)
                      
        self.grid_frame, self.tree = self.build_grid([])
        self.grid_frame.pack(fill="both", expand=True, padx=20, pady=10)

    def load_rep(self, cmd_func):
        try:
            self.populate(self.tree, cmd_func())
            self.app.set_status("Отчет сформирован")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))


class ScreenHelp(BaseScreen):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        info = """
=== ИНФОРМАЦИОННО-АНАЛИТИЧЕСКАЯ СИСТЕМА (ТЕХНИКА) ===

Разработчик: Янин Алексей Андреевич
Группа: БИСО-03-23
Дисциплина: Проектирование ИАС

ОСОБЕННОСТИ РЕАЛИЗАЦИИ (ETL):
1. Очистка от пустых значений (NaN) в критических полях (цена).
2. Фильтрация ценовых выбросов (слишком дешевые/дорогие товары).
3. Удаление полных дубликатов транзакций.

АРХИТЕКТУРА ХРАНИЛИЩА:
- СУБД: SQLite
- Схема: Звезда (fact_sales, dim_product, dim_store)

МОДУЛЬ АНАЛИТИКИ:
- Векторизованный расчет ABC и XYZ классификаций.
- Агрегация и формирование кросс-матрицы.
- Построение динамических графиков (тренд выручки).
"""
        txt = scrolledtext.ScrolledText(self, bg=BG_MAIN, fg=FG_TEXT, font=("Consolas", 12))
        txt.pack(fill="both", expand=True, padx=40, pady=40)
        txt.insert("end", info)
        txt.config(state="disabled")

if __name__ == "__main__":
    app = ElectronicsApp()
    app.mainloop()