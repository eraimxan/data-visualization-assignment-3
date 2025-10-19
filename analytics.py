import psycopg2
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
import os
import sys

# Устанавливаем правильную кодировку для Windows
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass

# Добавляем путь к модулю визуализаций
sys.path.append('analysis')

try:
    from visualization import TechnoEventsVisualizer
except ImportError:
    print("WARNING: Visualization module not found, running basic analytics only")

class TechnoEventsAnalyzer:
    def __init__(self):
        try:
            self.connection = psycopg2.connect(
                host="localhost",
                database="techno_events",
                user="postgres",
                password="2005",
                port="5432"
            )
            self.cursor = self.connection.cursor()
            print("[OK] Database connection successful")
        except Exception as e:
            print(f"[ERROR] Database connection error: {e}")
            sys.exit(1)
    
    def execute_query(self, query, params=None):
        """Выполнение SQL запроса и возврат результатов"""
        try:
            if params:
                self.cursor.execute(query, params)
            else:
                self.cursor.execute(query)
            
            if query.strip().upper().startswith('SELECT'):
                columns = [desc[0] for desc in self.cursor.description]
                results = self.cursor.fetchall()
                df = pd.DataFrame(results, columns=columns)
                return df
            else:
                self.connection.commit()
                return None
                
        except Exception as e:
            print(f"[ERROR] Error executing query: {e}")
            return None
    
    def run_advanced_analytics(self):
        """Запуск расширенной аналитики с визуализациями"""
        print("\n" + "="*60)
        print("ADVANCED ANALYTICS WITH VISUALIZATIONS")
        print("="*60)
        
        try:
            visualizer = TechnoEventsVisualizer()
            visualizer.run_all_visualizations()
        except Exception as e:
            print(f"ERROR: Advanced analytics failed: {e}")
            print("WARNING: Running basic analytics instead...")
            self.run_basic_analytics()
    
    def run_basic_analytics(self):
        """Базовая аналитика (запасной вариант)"""
        print("\nRunning basic analytics...")
        
        # Пример сложного запроса с JOIN
        complex_query = """
        SELECT 
            c.name AS country,
            COUNT(DISTINCT e.id) AS total_events,
            COUNT(DISTINCT u.id) AS total_users,
            AVG(eh.rate) AS avg_rating
        FROM countries c
        LEFT JOIN locations l ON c.id = l.countryid
        LEFT JOIN events e ON l.id = e.locationid
        LEFT JOIN users u ON l.id = u.locationid
        LEFT JOIN eventhistory eh ON e.id = eh.eventid
        GROUP BY c.id, c.name
        HAVING COUNT(DISTINCT e.id) > 0
        ORDER BY total_events DESC
        """
        
        df = self.execute_query(complex_query)
        if df is not None and not df.empty:
            print("Country-wise Analytics:")
            print(df)
        else:
            print("No data for complex analytics")
    
    def close_connection(self):
        """Закрытие соединения с БД"""
        if hasattr(self, 'cursor'):
            self.cursor.close()
        if hasattr(self, 'connection'):
            self.connection.close()

def main():
    analyzer = TechnoEventsAnalyzer()
    
    try:
        # Запуск расширенной аналитики с визуализациями
        analyzer.run_advanced_analytics()
        
    except Exception as e:
        print(f"[ERROR] Error during analysis: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        analyzer.close_connection()
        print("\n[OK] Analysis completed!")

if __name__ == "__main__":
    main()