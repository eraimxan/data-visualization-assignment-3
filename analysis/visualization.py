import psycopg2
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os
from datetime import datetime, timedelta
from openpyxl import load_workbook
from openpyxl.styles import PatternFill
from openpyxl.formatting.rule import ColorScaleRule, Rule
import numpy as np
import sys

# Устанавливаем кодировку для Windows
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass

class TechnoEventsVisualizer:
    def __init__(self):
        try:
            self.connection = psycopg2.connect(
                host="localhost",
                database="techno_events",
                user="postgres",
                password="2005",
                port="5432"
            )
            print("[OK] Database connection successful")
        except Exception as e:
            print(f"[ERROR] Database connection error: {e}")
            raise
    
    def execute_query(self, query, params=None):
        """Выполнение SQL запроса и возврат DataFrame"""
        try:
            df = pd.read_sql_query(query, self.connection)
            return df
        except Exception as e:
            print(f"[ERROR] Error executing query: {e}")
            return pd.DataFrame()
    
    def create_directories(self):
        """Создание необходимых директорий"""
        os.makedirs('charts', exist_ok=True)
        os.makedirs('exports', exist_ok=True)
        print("[OK] Directories created/verified")
    
    # 1. PIE CHART - Распределение мероприятий по странам
    def create_pie_chart(self):
        """Круговая диаграмма: распределение мероприятий по странам"""
        query = """
        SELECT c.name AS country, COUNT(e.id) AS event_count
        FROM events e
        JOIN locations l ON e.locationid = l.id
        JOIN countries c ON l.countryid = c.id
        GROUP BY c.name
        HAVING COUNT(e.id) > 0
        ORDER BY event_count DESC
        """
        
        df = self.execute_query(query)
        
        if df.empty:
            print("[ERROR] No data for pie chart")
            return
        
        print(f"Pie Chart: {len(df)} countries, {df['event_count'].sum()} total events")
        
        plt.figure(figsize=(10, 8))
        colors = plt.cm.Set3(np.linspace(0, 1, len(df)))
        
        plt.pie(df['event_count'], labels=df['country'], autopct='%1.1f%%', 
                colors=colors, startangle=90)
        plt.title('Распределение техно-мероприятий по странам', fontsize=14, fontweight='bold')
        plt.axis('equal')
        
        plt.tight_layout()
        plt.savefig('charts/pie_chart_events_by_country.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        print("[OK] Pie chart created: events distribution by country")
        return df
    
    # 2. BAR CHART - Топ артистов по количеству мероприятий
    def create_bar_chart(self):
        """Столбчатая диаграмма: топ артистов по количеству мероприятий"""
        query = """
        SELECT a.name AS artist_name, COUNT(ea.eventid) AS event_count
        FROM artists a
        JOIN eventartists ea ON a.id = ea.artistid
        JOIN events e ON ea.eventid = e.id
        GROUP BY a.id, a.name
        HAVING COUNT(ea.eventid) > 0
        ORDER BY event_count DESC
        LIMIT 10
        """
        
        df = self.execute_query(query)
        
        if df.empty:
            print("[ERROR] No data for bar chart")
            return
        
        print(f"Bar Chart: Top {len(df)} artists by event count")
        
        plt.figure(figsize=(12, 6))
        bars = plt.bar(df['artist_name'], df['event_count'], 
                      color=plt.cm.viridis(np.linspace(0, 1, len(df))))
        
        plt.title('Топ-10 артистов по количеству мероприятий', fontsize=14, fontweight='bold')
        plt.xlabel('Артисты')
        plt.ylabel('Количество мероприятий')
        plt.xticks(rotation=45, ha='right')
        
        # Добавляем значения на столбцы
        for bar in bars:
            height = bar.get_height()
            plt.text(bar.get_x() + bar.get_width()/2., height,
                    f'{int(height)}', ha='center', va='bottom')
        
        plt.tight_layout()
        plt.savefig('charts/bar_chart_top_artists.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        print("[OK] Bar chart created: top artists by events")
        return df
    
    # 3. HORIZONTAL BAR CHART - Рейтинг мероприятий по среднему рейтингу
    def create_horizontal_bar_chart(self):
        """Горизонтальная столбчатая диаграмма: топ мероприятий по рейтингу"""
        query = """
        SELECT e.name AS event_name, 
               AVG(eh.rate) AS avg_rating,
               COUNT(eh.rate) AS rating_count
        FROM events e
        JOIN eventhistory eh ON e.id = eh.eventid
        WHERE eh.rate IS NOT NULL
        GROUP BY e.id, e.name
        HAVING COUNT(eh.rate) >= 3
        ORDER BY avg_rating DESC
        """
        
        df = self.execute_query(query)
        
        if df.empty:
            print("[ERROR] No data for horizontal bar chart")
            return
        
        print(f"Horizontal Bar Chart: {len(df)} events with ratings")
        
        plt.figure(figsize=(12, 8))
        bars = plt.barh(df['event_name'], df['avg_rating'], 
                       color=plt.cm.plasma(np.linspace(0, 0.8, len(df))))
        
        plt.title('Топ мероприятий по среднему рейтингу пользователей', fontsize=14, fontweight='bold')
        plt.xlabel('Средний рейтинг (1-5)')
        plt.ylabel('Мероприятия')
        
        # Добавляем значения на столбцы
        for i, (bar, count) in enumerate(zip(bars, df['rating_count'])):
            width = bar.get_width()
            plt.text(width + 0.05, bar.get_y() + bar.get_height()/2.,
                    f'{width:.2f} ({count} оценок)', 
                    ha='left', va='center', fontsize=9)
        
        plt.tight_layout()
        plt.savefig('charts/horizontal_bar_events_rating.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        print("[OK] Horizontal bar chart created: events by rating")
        return df
    
    # 4. LINE CHART - Динамика мероприятий по месяцам
    def create_line_chart(self):
        """УЛУЧШЕННЫЙ Линейный график: динамика мероприятий по странам"""
        query = """
        SELECT 
            DATE_TRUNC('month', e.date) AS month,
            c.name AS country,
            COUNT(e.id) AS event_count,
            COUNT(DISTINCT eh.userid) AS unique_users
        FROM events e
        JOIN locations l ON e.locationid = l.id
        JOIN countries c ON l.countryid = c.id
        LEFT JOIN eventhistory eh ON e.id = eh.eventid AND eh.hasattended = 1
        WHERE e.date IS NOT NULL
        GROUP BY month, c.name
        HAVING COUNT(e.id) > 0
        ORDER BY month, country
        """
        
        df = self.execute_query(query)
        
        if df.empty:
            print("[ERROR] No data for improved line chart")
            return None
        
        print(f"Improved Line Chart: {len(df)} data points across {df['country'].nunique()} countries")
        
        # Создаем линейный график с несколькими линиями
        plt.figure(figsize=(14, 8))
        
        for country in df['country'].unique():
            country_data = df[df['country'] == country]
            plt.plot(country_data['month'].astype(str), country_data['event_count'], 
                    marker='o', linewidth=2, label=country)
        
        plt.title('Динамика количества мероприятий по странам и месяцам', fontsize=14, fontweight='bold')
        plt.xlabel('Месяц')
        plt.ylabel('Количество мероприятий')
        plt.legend(title='Страна')
        plt.xticks(rotation=45)
        plt.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('charts/improved_line_chart_countries.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        print("[OK] Improved line chart created: events by countries over time")
        return df
    
    # 5. HISTOGRAM - Распределение рейтингов мероприятий
    def create_histogram(self):
        """УЛУЧШЕННАЯ Гистограмма: распределение рейтингов по жанрам"""
        query = """
        SELECT 
            g.name AS genre,
            eh.rate,
            COUNT(eh.id) AS rating_count
        FROM eventhistory eh
        JOIN events e ON eh.eventid = e.id
        JOIN genres g ON e.genreid = g.id
        WHERE eh.rate IS NOT NULL
        GROUP BY g.name, eh.rate
        ORDER BY g.name, eh.rate
        """
        
        df = self.execute_query(query)
        
        if df.empty:
            print("[ERROR] No data for improved histogram")
            return None
        
        print(f"Improved Histogram: {len(df)} ratings across {df['genre'].nunique()} genres")
        
        # Создаем группированную гистограмму
        plt.figure(figsize=(12, 8))
        
        genres = df['genre'].unique()
        bar_width = 0.15
        x_pos = np.arange(1, 6)  # Рейтинги 1-5
        
        for i, genre in enumerate(genres):
            genre_data = df[df['genre'] == genre]
            ratings_data = [genre_data[genre_data['rate'] == j]['rating_count'].sum() for j in range(1, 6)]
            
            plt.bar(x_pos + i * bar_width, ratings_data, bar_width, label=genre, alpha=0.8)
        
        plt.title('Распределение рейтингов по музыкальным жанрам', fontsize=14, fontweight='bold')
        plt.xlabel('Рейтинг')
        plt.ylabel('Количество оценок')
        plt.xticks(x_pos + bar_width * (len(genres) - 1) / 2, range(1, 6))
        plt.legend(title='Жанр')
        plt.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('charts/improved_histogram_genres.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        print("[OK] Improved histogram created: ratings by genre")
        return df
    def create_user_activity_chart(self):
        """НОВЫЙ график: Активность пользователей по локациям"""
        query = """
        SELECT 
            c.name AS country,
            l.name AS city,
            COUNT(DISTINCT u.id) AS user_count,
            COUNT(DISTINCT eh.eventid) AS events_interacted,
            AVG(eh.rate) AS avg_rating,
            SUM(CASE WHEN eh.hasattended = 1 THEN 1 ELSE 0 END) AS attended_count
        FROM users u
        JOIN locations l ON u.locationid = l.id
        JOIN countries c ON l.countryid = c.id
        LEFT JOIN eventhistory eh ON u.id = eh.userid
        LEFT JOIN events e ON eh.eventid = e.id
        GROUP BY c.name, l.name
        HAVING COUNT(DISTINCT u.id) > 0
        ORDER BY user_count DESC
        """
        
        df = self.execute_query(query)
        
        if df.empty:
            print("[ERROR] No data for user activity chart")
            return None
        
        print(f"User Activity Chart: {len(df)} locations with user data")
        
        # Создаем комбинированный график
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
        
        # График 1: Количество пользователей по городам
        locations = df['city'] + ', ' + df['country']
        ax1.barh(locations, df['user_count'], color='skyblue')
        ax1.set_title('Количество пользователей по локациям')
        ax1.set_xlabel('Количество пользователей')
        
        # График 2: Активность (посещения/взаимодействия)
        x = np.arange(len(locations))
        width = 0.35
        
        ax2.bar(x - width/2, df['events_interacted'], width, label='Взаимодействия', alpha=0.7)
        ax2.bar(x + width/2, df['attended_count'], width, label='Посещения', alpha=0.7)
        ax2.set_title('Активность пользователей по локациям')
        ax2.set_xlabel('Локации')
        ax2.set_ylabel('Количество')
        ax2.set_xticks(x)
        ax2.set_xticklabels(locations, rotation=45, ha='right')
        ax2.legend()
        
        plt.tight_layout()
        plt.savefig('charts/user_activity_analysis.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        print("[OK] User activity chart created")
        return df
        
    # 6. SCATTER PLOT - Связь между интересом и посещениями
    def create_scatter_plot(self):
        """УЛУЧШЕННАЯ Диаграмма рассеяния: анализ эффективности мероприятий"""
        query = """
        SELECT 
            e.name AS event_name,
            g.name AS genre,
            c.name AS country,
            l.name AS city,
            COUNT(DISTINCT ea.artistid) AS artist_count,
            COUNT(CASE WHEN eh.isinterested = 1 THEN 1 END) AS interested_count,
            COUNT(CASE WHEN eh.hasattended = 1 THEN 1 END) AS attended_count,
            AVG(eh.rate) AS avg_rating,
            COUNT(DISTINCT eh.userid) AS unique_users
        FROM events e
        JOIN genres g ON e.genreid = g.id
        JOIN locations l ON e.locationid = l.id
        JOIN countries c ON l.countryid = c.id
        LEFT JOIN eventartists ea ON e.id = ea.eventid
        LEFT JOIN eventhistory eh ON e.id = eh.eventid
        GROUP BY e.id, e.name, g.name, c.name, l.name
        HAVING COUNT(eh.id) > 0
        """
        
        df = self.execute_query(query)
        
        if df.empty:
            print("[ERROR] No data for improved scatter plot")
            return None
        
        print(f"Improved Scatter Plot: {len(df)} events with detailed analysis")
        
        plt.figure(figsize=(14, 10))
        
        # Используем разные цвета для жанров
        genres = df['genre'].unique()
        colors = plt.cm.tab10(np.linspace(0, 1, len(genres)))
        
        for i, genre in enumerate(genres):
            genre_data = df[df['genre'] == genre]
            plt.scatter(genre_data['interested_count'], 
                    genre_data['attended_count'],
                    s=genre_data['artist_count'] * 20,  # Размер по количеству артистов
                    c=[colors[i]], 
                    label=genre,
                    alpha=0.7,
                    edgecolors='black',
                    linewidth=0.5)
        
        plt.title('Анализ эффективности мероприятий: Интерес vs Посещения', fontsize=14, fontweight='bold')
        plt.xlabel('Количество заинтересованных пользователей')
        plt.ylabel('Количество посетивших пользователей')
        plt.legend(title='Музыкальный жанр')
        plt.grid(True, alpha=0.3)
        
        # Добавляем линию идеального соотношения
        max_val = max(df[['interested_count', 'attended_count']].max().max(), 10)
        plt.plot([0, max_val], [0, max_val], 'r--', alpha=0.5, label='Идеальное соотношение')
        
        plt.tight_layout()
        plt.savefig('charts/improved_scatter_analysis.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        print("[OK] Improved scatter plot created: event effectiveness analysis")
        return df
    
    # 7. INTERACTIVE PLOTLY CHART with Time Slider
    def create_interactive_timeline(self):
        """Интерактивный график с временным ползунком - ИСПРАВЛЕННАЯ ВЕРСИЯ"""
        # Сначала получим базовые данные о мероприятиях
        query = """
        SELECT 
            e.id,
            e.name AS event_name,
            e.date,
            l.name AS location,
            c.name AS country,
            COUNT(eh.id) AS total_interactions,
            COUNT(CASE WHEN eh.hasattended = 1 THEN 1 END) AS attended_count,
            AVG(eh.rate) AS avg_rating,
            COUNT(DISTINCT ea.artistid) AS artist_count
        FROM events e
        JOIN locations l ON e.locationid = l.id
        JOIN countries c ON l.countryid = c.id
        LEFT JOIN eventhistory eh ON e.id = eh.eventid
        LEFT JOIN eventartists ea ON e.id = ea.eventid
        WHERE e.date IS NOT NULL
        GROUP BY e.id, e.name, e.date, l.name, c.name
        ORDER BY e.date
        """
        
        df = self.execute_query(query)
        
        if df.empty:
            print("[ERROR] No data for interactive timeline")
            return None
        
        print(f"Interactive Timeline: Found {len(df)} events")
        
        # Если данных мало, создадим демо-данные с разными датами
        if len(df) < 5:
            print("Creating demo data for better animation...")
            df = self.create_demo_timeline_data(df)
        
        # Создаем временные интервалы для анимации
        df = self.prepare_time_animation_data(df)
        
        if df.empty:
            print("[ERROR] No suitable data for animation")
            return None
        
        print(f"Animation ready: {len(df)} data points across {df['time_period'].nunique()} time periods")
        
        # Создаем интерактивный scatter plot с временным ползунком
        fig = px.scatter(df,
                        x="artist_count",
                        y="avg_rating",
                        size="attended_count",
                        color="country",
                        hover_name="event_name",
                        hover_data={
                            "location": True,
                            "total_interactions": True,
                            "avg_rating": ":.2f",
                            "artist_count": True,
                            "attended_count": True
                        },
                        animation_frame="time_period",
                        title="Эволюция популярности техно-мероприятий по времени",
                        labels={
                            "artist_count": "Количество артистов",
                            "avg_rating": "Средний рейтинг",
                            "attended_count": "Количество посещений",
                            "country": "Страна",
                            "time_period": "Временной период"
                        },
                        size_max=30)
        
        # Настраиваем layout
        fig.update_layout(
            width=1000,
            height=700,
            font=dict(size=12),
            showlegend=True
        )
        
        # Настраиваем анимацию
        fig.layout.updatemenus[0].buttons[0].args[1]["frame"]["duration"] = 1000
        fig.layout.updatemenus[0].buttons[0].args[1]["transition"]["duration"] = 500
        
        # Сохраняем как HTML для интерактивности
        fig.write_html("charts/interactive_timeline.html")
        print("[OK] Interactive timeline created: charts/interactive_timeline.html")
        
        # Также показываем график сразу (для демонстрации)
        try:
            fig.show()
        except Exception as e:
            print(f"Note: Could not display plotly figure automatically: {e}")
            print("Open charts/interactive_timeline.html manually in your browser")
        
        return df

    def create_demo_timeline_data(self, original_df):
        """Создает демо-данные для анимации если реальных данных мало"""
        import numpy as np
        
        if original_df.empty:
            # Создаем полностью демо-данные
            countries = ['Germany', 'Netherlands', 'Belgium', 'France']
            locations = ['Berlin', 'Amsterdam', 'Brussels', 'Paris']
            events = [
                'Techno Paradise', 'Deep House Session', 'Minimal Experience',
                'Hard Techno Night', 'Progressive Waves', 'Melodic Journey',
                'Underground Ritual', 'Future Sounds', 'Digital Dreams'
            ]
            
            demo_data = []
            base_date = datetime(2023, 1, 1)
            
            for i in range(20):
                event_date = base_date + timedelta(days=30 * i)
                country = countries[i % len(countries)]
                location = locations[i % len(locations)]
                
                demo_data.append({
                    'id': i + 1000,
                    'event_name': f"{events[i % len(events)]} {2023 + i//12}",
                    'date': event_date,
                    'location': location,
                    'country': country,
                    'total_interactions': np.random.randint(5, 50),
                    'attended_count': np.random.randint(1, 20),
                    'avg_rating': round(np.random.uniform(3.0, 5.0), 2),
                    'artist_count': np.random.randint(1, 8)
                })
            
            return pd.DataFrame(demo_data)
        else:
            # Дополняем существующие данные
            demo_data = original_df.to_dict('records')
            base_date = original_df['date'].max() if not original_df['date'].isna().all() else datetime(2023, 1, 1)
            
            for i in range(10):
                event_date = base_date + timedelta(days=30 * (i + 1))
                demo_data.append({
                    'id': len(demo_data) + 1000,
                    'event_name': f"Future Techno Event {i+1}",
                    'date': event_date,
                    'location': 'Berlin',
                    'country': 'Germany',
                    'total_interactions': np.random.randint(10, 60),
                    'attended_count': np.random.randint(5, 25),
                    'avg_rating': round(np.random.uniform(3.5, 5.0), 2),
                    'artist_count': np.random.randint(2, 10)
                })
            
            return pd.DataFrame(demo_data)

    def prepare_time_animation_data(self, df):
        """Подготавливает данные для анимации по времени"""
        if df.empty:
            return df
        
        # Создаем временные периоды (кварталы или месяцы)
        df['year_month'] = df['date'].dt.to_period('M').astype(str)
        
        # Если временных периодов мало, используем месяцы
        if df['year_month'].nunique() < 4:
            df['time_period'] = df['date'].dt.strftime('%Y-%m')
        else:
            # Если данных много, группируем по кварталам
            df['time_period'] = df['date'].dt.to_period('Q').astype(str)
        
        # Заполняем пропущенные значения
        df['avg_rating'] = df['avg_rating'].fillna(3.0)
        df['attended_count'] = df['attended_count'].fillna(0)
        df['artist_count'] = df['artist_count'].fillna(1)
        df['total_interactions'] = df['total_interactions'].fillna(0)
        
        # Сортируем по времени
        df = df.sort_values('time_period')
        
        return df
        
        # 8. EXPORT TO EXCEL WITH FORMATTING
    def export_to_excel(self, dataframes_dict, filename):
        """Экспорт данных в Excel с форматированием согласно требованиям"""
        try:
            # Убедимся, что папка exports существует
            exports_dir = 'exports'
            os.makedirs(exports_dir, exist_ok=True)
            
            filepath = f'{exports_dir}/{filename}'
            print(f"Creating Excel file: {filepath}")
            
            # Проверим данные для экспорта
            print("Data for Excel export:")
            valid_dataframes = {}
            for sheet_name, df in dataframes_dict.items():
                if df is not None and not df.empty:
                    print(f"  {sheet_name}: {len(df)} rows, {len(df.columns)} columns")
                    valid_dataframes[sheet_name] = df
                else:
                    print(f"  {sheet_name}: EMPTY - skipping")
            
            if not valid_dataframes:
                print("No valid data to export")
                return False
            
            # Создаем Excel файл
            with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
                for sheet_name, df in valid_dataframes.items():
                    print(f"Writing sheet: {sheet_name}")
                    
                    # Записываем DataFrame в лист
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
                    
                    # Получаем workbook и worksheet для форматирования
                    workbook = writer.book
                    worksheet = writer.sheets[sheet_name]
                    
                    # 1. Закрепляем первую строку (заголовки)
                    worksheet.freeze_panes = "A2"
                    
                    # 2. Добавляем фильтры на все колонки
                    if worksheet.max_row > 1:  # Если есть данные кроме заголовка
                        worksheet.auto_filter.ref = worksheet.dimensions
                    
                    # 3. Градиентная заливка для числовых колонок и условное форматирование
                    numeric_columns = []
                    for idx, col in enumerate(df.columns, 1):
                        if pd.api.types.is_numeric_dtype(df[col]):
                            numeric_columns.append(idx)
                    
                    for col_idx in numeric_columns:
                        col_letter = chr(64 + col_idx)  # A, B, C, ...
                        range_str = f"{col_letter}2:{col_letter}{len(df) + 1}"
                        
                        # Градиентная заливка (Color Scale)
                        try:
                            rule = ColorScaleRule(
                                start_type="min", start_color="FFAA0000",  # Красный
                                mid_type="percentile", mid_value=50, mid_color="FFFFFF00",  # Желтый
                                end_type="max", end_color="FF00AA00"  # Зеленый
                            )
                            worksheet.conditional_formatting.add(range_str, rule)
                        except Exception as e:
                            print(f"Warning: Could not apply gradient to column {col_letter}: {e}")
                        
                        # Условное форматирование для выделения минимумов и максимумов
                        try:
                            # Максимум - зеленый
                            max_rule = Rule(type="expression", formula=[f"={col_letter}2=MAX(${col_letter}$2:${col_letter}${len(df)+1})"])
                            max_rule.fill = PatternFill(start_color="00FF00", end_color="00FF00", fill_type="solid")
                            worksheet.conditional_formatting.add(range_str, max_rule)
                            
                            # Минимум - красный
                            min_rule = Rule(type="expression", formula=[f"={col_letter}2=MIN(${col_letter}$2:${col_letter}${len(df)+1})"])
                            min_rule.fill = PatternFill(start_color="FF0000", end_color="FF0000", fill_type="solid")
                            worksheet.conditional_formatting.add(range_str, min_rule)
                        except Exception as e:
                            print(f"Warning: Could not apply min/max formatting to column {col_letter}: {e}")
                    
                    # Автоматическая ширина колонок
                    try:
                        for column in worksheet.columns:
                            max_length = 0
                            column_letter = column[0].column_letter
                            for cell in column:
                                try:
                                    if len(str(cell.value)) > max_length:
                                        max_length = len(str(cell.value))
                                except:
                                    pass
                            adjusted_width = min(max_length + 2, 50)
                            worksheet.column_dimensions[column_letter].width = adjusted_width
                    except Exception as e:
                        print(f"Warning: Could not auto-adjust column widths: {e}")
                    
                    print(f"  ✓ Sheet '{sheet_name}' formatted successfully")
            
            total_rows = sum(len(df) for df in valid_dataframes.values())
            total_sheets = len(valid_dataframes)
            
            print(f"[OK] Created file {filename}, {total_sheets} sheets, {total_rows} total rows")
            print(f"File location: {os.path.abspath(filepath)}")
            return True
            
        except Exception as e:
            print(f"[ERROR] Error exporting to Excel: {e}")
            import traceback
            traceback.print_exc()
            return False
    def create_demo_data_change(self):
        """Демонстрация изменения графика при добавлении данных"""
        print("\nDEMO: Showing data change impact on charts")
        
        # Сохраняем исходные данные для pie chart
        original_query = """
        SELECT c.name AS country, COUNT(e.id) AS event_count
        FROM events e
        JOIN locations l ON e.locationid = l.id
        JOIN countries c ON l.countryid = c.id
        GROUP BY c.name
        ORDER BY event_count DESC
        """
        
        original_df = self.execute_query(original_query)
        print(f"Original data: {len(original_df)} countries")
        
        # Создаем первый график
        self.create_pie_chart_from_data(original_df, "charts/demo_before_change.png", "ДО добавления данных")
        
        # Добавляем тестовое мероприятие (имитируем изменение данных)
        demo_query = """
        SELECT c.name AS country, COUNT(e.id) AS event_count
        FROM events e
        JOIN locations l ON e.locationid = l.id
        JOIN countries c ON l.countryid = c.id
        GROUP BY c.name
        
        UNION ALL
        
        SELECT 'Demo Country' as country, 5 as event_count
        
        ORDER BY event_count DESC
        """
        
        # Имитируем измененные данные
        demo_df = self.execute_query(demo_query)
        if demo_df.empty:
            # Если запрос не сработал, создаем демо-данные вручную
            demo_df = original_df.copy()
            demo_country = "Demo Country"
            if demo_country not in demo_df['country'].values:
                new_row = pd.DataFrame({'country': [demo_country], 'event_count': [5]})
                demo_df = pd.concat([demo_df, new_row], ignore_index=True)
        
        print(f"After demo change: {len(demo_df)} countries")
        
        # Создаем второй график с измененными данными
        self.create_pie_chart_from_data(demo_df, "charts/demo_after_change.png", "ПОСЛЕ добавления данных")
        
        print("[OK] Demo charts created showing data change impact")
    
    def create_pie_chart_from_data(self, df, filename, title_suffix):
        """Вспомогательная функция для создания pie chart из данных"""
        plt.figure(figsize=(10, 8))
        colors = plt.cm.Set3(np.linspace(0, 1, len(df)))
        
        plt.pie(df['event_count'], labels=df['country'], autopct='%1.1f%%', 
                colors=colors, startangle=90)
        plt.title(f'Распределение мероприятий по странам\n{title_suffix}', 
                 fontsize=14, fontweight='bold')
        plt.axis('equal')
        
        plt.tight_layout()
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        plt.close()
    
    def run_all_visualizations(self):
        """Запуск всех визуализаций"""
        print("Starting all visualizations...")
        self.create_directories()
        
        results = {}
        
        # 6 основных графиков
        results['pie_chart'] = self.create_pie_chart()
        results['bar_chart'] = self.create_bar_chart()
        results['horizontal_bar'] = self.create_horizontal_bar_chart()
        results['line_chart'] = self.create_line_chart()
        results['histogram'] = self.create_histogram()
        results['scatter_plot'] = self.create_scatter_plot()
        
        # Интерактивный график
        results['interactive'] = self.create_interactive_timeline()
        
        # Демонстрация изменения данных
        self.create_demo_data_change()
        
        # ЭКСПОРТ В EXCEL - ИСПРАВЛЕННАЯ ВЕРСИЯ
        print("\n" + "="*50)
        print("EXCEL EXPORT")
        print("="*50)

        # Собираем данные для экспорта
        excel_data = {}
        
        # Добавляем только непустые DataFrame
        if results.get('pie_chart') is not None and not results['pie_chart'].empty:
            excel_data['Events_By_Country'] = results['pie_chart']
        
        if results.get('bar_chart') is not None and not results['bar_chart'].empty:
            excel_data['Top_Artists'] = results['bar_chart']
        
        if results.get('horizontal_bar') is not None and not results['horizontal_bar'].empty:
            excel_data['Events_Ratings'] = results['horizontal_bar']
        
        if results.get('line_chart') is not None and not results['line_chart'].empty:
            excel_data['Events_Timeline'] = results['line_chart']
        
        if results.get('histogram') is not None and not results['histogram'].empty:
            excel_data['Ratings_Distribution'] = results['histogram']
        
        if results.get('scatter_plot') is not None and not results['scatter_plot'].empty:
            excel_data['Interest_Analysis'] = results['scatter_plot']

        print(f"Preparing to export {len(excel_data)} sheets to Excel...")
        
        if excel_data:
            # ВЫЗЫВАЕМ МЕТОД ЭКСПОРТА
            success = self.export_to_excel(excel_data, 'techno_events_analysis.xlsx')
            if success:
                print("✅ Excel export completed successfully!")
            else:
                print("❌ Excel export failed")
        else:
            print("⚠️ No data available for Excel export")
        
        print("\n" + "="*50)
        print("ALL VISUALIZATIONS COMPLETED!")
        print("="*50)
        print("Charts saved to: charts/")
        print("Exports saved to: exports/")
        print("Interactive chart: charts/interactive_timeline.html")

if __name__ == "__main__":
    try:
        visualizer = TechnoEventsVisualizer()
        visualizer.run_all_visualizations()
    except Exception as e:
        print(f"[ERROR] Error in visualization process: {e}")