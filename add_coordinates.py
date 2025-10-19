# scripts/add_coordinates.py
import psycopg2
import random

class CoordinatesGenerator:
    def __init__(self):
        try:
            self.connection = psycopg2.connect(
                host="localhost",
                database="techno_events",
                user="postgres",
                password="2005",
                port="5432"
            )
            print("✅ Подключение к базе данных установлено")
        except Exception as e:
            print(f"❌ Ошибка подключения: {e}")
            raise
    
    def add_coordinates_to_locations(self):
        """Добавить координаты для локаций - ОБНОВЛЕННЫЙ СПИСОК ГОРОДОВ"""
        # Координаты для техно-столиц мира
        city_coordinates = {
            # Германия - родина техно
            'Berlin': (52.5200, 13.4050),
            'Cologne': (50.9375, 6.9603),
            'Leipzig': (51.3397, 12.3731),
            'Hamburg': (53.5511, 9.9937),
            'Frankfurt': (50.1109, 8.6821),
            
            # США
            'New York': (40.7128, -74.0060),
            'Detroit': (42.3314, -83.0458),  # Родина техно в США!
            
            # Нидерланды
            'Amsterdam': (52.3676, 4.9041),
            'Rotterdam': (51.9244, 4.4777),
            
            # Великобритания
            'London': (51.5074, -0.1278),
            
            # Испания
            'Barcelona': (41.3851, 2.1734),
            'Ibiza': (38.9089, 1.4330),
            
            # Турция
            'Istanbul': (41.0082, 28.9784)
        }
        
        try:
            with self.connection.cursor() as cursor:
                # Добавляем колонки если их нет
                print("Добавляем колонки latitude и longitude...")
                cursor.execute("""
                    ALTER TABLE locations 
                    ADD COLUMN IF NOT EXISTS latitude DECIMAL(10,6),
                    ADD COLUMN IF NOT EXISTS longitude DECIMAL(10,6)
                """)
                
                # Обновляем координаты для техно-столиц
                print("Обновляем координаты для техно-столиц...")
                updated_cities = []
                for city, (lat, lon) in city_coordinates.items():
                    cursor.execute("""
                        UPDATE locations 
                        SET latitude = %s, longitude = %s
                        WHERE name = %s
                    """, (lat, lon, city))
                    
                    # Проверяем, была ли обновлена хотя бы одна строка
                    if cursor.rowcount > 0:
                        updated_cities.append(city)
                        print(f"  ✅ {city}: {lat}, {lon}")
                    else:
                        print(f"  ⚠️ Город '{city}' не найден в таблице locations")
                
                # Для остальных локаций генерируем случайные координаты в Европе
                print("Генерируем координаты для остальных локаций...")
                cursor.execute("""
                    UPDATE locations 
                    SET 
                        latitude = 45.0 + (RANDOM() * 20.0),  -- 45°N to 65°N (Европа)
                        longitude = -10.0 + (RANDOM() * 50.0) -- -10°W to 40°E
                    WHERE latitude IS NULL OR longitude IS NULL
                """)
                
                # Проверяем сколько строк обновлено
                cursor.execute("SELECT COUNT(*) FROM locations WHERE latitude IS NOT NULL")
                updated_count = cursor.fetchone()[0]
                
                self.connection.commit()
                print(f"✅ Координаты добавлены для {updated_count} локаций")
                print(f"📍 Обновлены техно-столицы: {', '.join(updated_cities)}")
                return True
                
        except Exception as e:
            print(f"❌ Ошибка при добавлении координат: {e}")
            self.connection.rollback()
            return False
    
    def create_techno_views(self):
        """Создать специализированные views для техно-аналитики"""
        try:
            with self.connection.cursor() as cursor:
                # Основной view для мероприятий с координатами
                cursor.execute("""
                    CREATE OR REPLACE VIEW techno_events_geo AS
                    SELECT 
                        e.id,
                        e.name AS event_name,
                        e.date,
                        l.name AS location_name,
                        l.latitude,
                        l.longitude,
                        c.name AS country,
                        g.name AS genre,
                        COUNT(eh.id) AS interactions_count,
                        AVG(eh.rate) AS avg_rating,
                        COUNT(CASE WHEN eh.isinterested = 1 THEN 1 END) AS interested_count,
                        COUNT(CASE WHEN eh.hasattended = 1 THEN 1 END) AS attended_count,
                        -- Дополнительные поля для техно-аналитики
                        EXTRACT(YEAR FROM e.date) AS event_year,
                        EXTRACT(MONTH FROM e.date) AS event_month,
                        CASE 
                            WHEN l.name IN ('Berlin', 'Detroit') THEN 'Techno Capital'
                            WHEN l.name IN ('Amsterdam', 'London', 'New York') THEN 'Major Scene'
                            ELSE 'Developing Scene'
                        END AS scene_importance
                    FROM events e
                    JOIN locations l ON e.locationid = l.id
                    JOIN countries c ON l.countryid = c.id
                    JOIN genres g ON e.genreid = g.id
                    LEFT JOIN eventhistory eh ON e.id = eh.eventid
                    WHERE l.latitude IS NOT NULL AND l.longitude IS NOT NULL
                    GROUP BY e.id, e.name, e.date, l.name, l.latitude, l.longitude, c.name, g.name
                """)
                print("✅ View techno_events_geo создан")
                
                # View для анализа по странам
                cursor.execute("""
                    CREATE OR REPLACE VIEW techno_country_analysis AS
                    SELECT 
                        c.name AS country,
                        COUNT(e.id) AS total_events,
                        COUNT(DISTINCT l.id) AS cities_count,
                        AVG(eh.rate) AS avg_rating,
                        COUNT(DISTINCT eh.userid) AS unique_users,
                        SUM(CASE WHEN eh.hasattended = 1 THEN 1 ELSE 0 END) AS total_attended,
                        ROUND(
                            SUM(CASE WHEN eh.hasattended = 1 THEN 1 ELSE 0 END) * 100.0 / 
                            NULLIF(SUM(CASE WHEN eh.isinterested = 1 THEN 1 ELSE 0 END), 0),
                            2
                        ) AS conversion_rate
                    FROM countries c
                    JOIN locations l ON c.id = l.countryid
                    JOIN events e ON l.id = e.locationid
                    LEFT JOIN eventhistory eh ON e.id = eh.eventid
                    GROUP BY c.id, c.name
                    HAVING COUNT(e.id) > 0
                    ORDER BY total_events DESC
                """)
                print("✅ View techno_country_analysis создан")
                
                # View для heatmap (жанры по городам)
                cursor.execute("""
                    CREATE OR REPLACE VIEW techno_genre_city_heatmap AS
                    SELECT 
                        g.name AS genre,
                        l.name AS city,
                        l.latitude,
                        l.longitude,
                        COUNT(e.id) AS event_count,
                        AVG(eh.rate) AS avg_rating,
                        COUNT(DISTINCT a.id) AS unique_artists
                    FROM genres g
                    JOIN events e ON g.id = e.genreid
                    JOIN locations l ON e.locationid = l.id
                    LEFT JOIN eventartists ea ON e.id = ea.eventid
                    LEFT JOIN artists a ON ea.artistid = a.id
                    LEFT JOIN eventhistory eh ON e.id = eh.eventid
                    WHERE l.latitude IS NOT NULL
                    GROUP BY g.name, l.name, l.latitude, l.longitude
                    HAVING COUNT(e.id) > 0
                """)
                print("✅ View techno_genre_city_heatmap создан")
                
                # View для трекинга развития сцен
                cursor.execute("""
                    CREATE OR REPLACE VIEW techno_scene_growth AS
                    SELECT 
                        l.name AS city,
                        c.name AS country,
                        EXTRACT(YEAR FROM e.date) AS year,
                        EXTRACT(MONTH FROM e.date) AS month,
                        COUNT(e.id) AS monthly_events,
                        COUNT(DISTINCT eh.userid) AS monthly_users,
                        AVG(eh.rate) AS monthly_avg_rating,
                        LAG(COUNT(e.id), 1) OVER (PARTITION BY l.name ORDER BY EXTRACT(YEAR FROM e.date), EXTRACT(MONTH FROM e.date)) AS prev_month_events,
                        ROUND(
                            (COUNT(e.id) - LAG(COUNT(e.id), 1) OVER (PARTITION BY l.name ORDER BY EXTRACT(YEAR FROM e.date), EXTRACT(MONTH FROM e.date))) * 100.0 /
                            NULLIF(LAG(COUNT(e.id), 1) OVER (PARTITION BY l.name ORDER BY EXTRACT(YEAR FROM e.date), EXTRACT(MONTH FROM e.date)), 0),
                            2
                        ) AS growth_percentage
                    FROM locations l
                    JOIN countries c ON l.countryid = c.id
                    JOIN events e ON l.id = e.locationid
                    LEFT JOIN eventhistory eh ON e.id = eh.eventid
                    WHERE e.date IS NOT NULL AND l.latitude IS NOT NULL
                    GROUP BY l.name, c.name, EXTRACT(YEAR FROM e.date), EXTRACT(MONTH FROM e.date)
                    ORDER BY city, year, month
                """)
                print("✅ View techno_scene_growth создан")
                
                self.connection.commit()
                return True
                
        except Exception as e:
            print(f"❌ Ошибка при создании views: {e}")
            self.connection.rollback()
            return False
    
    def verify_techno_capitals(self):
        """Проверить координаты техно-столиц"""
        try:
            with self.connection.cursor() as cursor:
                # Проверяем основные техно-столицы
                techno_capitals = ['Berlin', 'Detroit', 'Amsterdam', 'London', 'New York']
                
                cursor.execute("""
                    SELECT name, latitude, longitude 
                    FROM locations 
                    WHERE name IN %s
                    ORDER BY name
                """, (tuple(techno_capitals),))
                
                capitals = cursor.fetchall()
                
                print("Проверка техно-столиц:")
                print("-" * 60)
                for name, lat, lon in capitals:
                    status = "✅" if lat is not None else "❌"
                    print(f"  {status} {name}: {lat}, {lon}")
                print("-" * 60)
                
                return len(capitals) == len(techno_capitals)
                
        except Exception as e:
            print(f"❌ Ошибка при проверке техно-столиц: {e}")
            return False
    
    def generate_sample_data_for_superset(self):
        """Сгенерировать примеры данных для демонстрации в Superset"""
        try:
            with self.connection.cursor() as cursor:
                # Создаем временную таблицу с популярными техно-жанрами
                cursor.execute("""
                    CREATE OR REPLACE VIEW techno_popular_genres AS
                    SELECT 
                        g.name AS genre,
                        COUNT(e.id) AS event_count,
                        COUNT(DISTINCT l.id) AS cities_covered,
                        AVG(eh.rate) AS avg_rating,
                        COUNT(DISTINCT eh.userid) AS unique_followers,
                        ROUND(
                            COUNT(DISTINCT fa.userid) * 100.0 / 
                            NULLIF(COUNT(DISTINCT eh.userid), 0),
                            2
                        ) AS engagement_rate
                    FROM genres g
                    LEFT JOIN events e ON g.id = e.genreid
                    LEFT JOIN locations l ON e.locationid = l.id
                    LEFT JOIN eventhistory eh ON e.id = eh.eventid
                    LEFT JOIN favoritegenres fa ON g.id = fa.genreid
                    GROUP BY g.id, g.name
                    HAVING COUNT(e.id) > 0
                    ORDER BY event_count DESC
                """)
                print("✅ View techno_popular_genres создан")
                
                self.connection.commit()
                return True
                
        except Exception as e:
            print(f"❌ Ошибка при создании sample data: {e}")
            self.connection.rollback()
            return False
    
    def close_connection(self):
        """Закрыть соединение с БД"""
        if self.connection:
            self.connection.close()
            print("✅ Соединение с БД закрыто")

def main():
    generator = None
    try:
        generator = CoordinatesGenerator()
        
        print("🚀 НАСТРОЙКА ГЕО-ДАННЫХ ДЛЯ ТЕХНО-СЦЕНЫ")
        print("=" * 60)
        
        # 1. Добавляем координаты
        print("\n1. Добавление координат для техно-столиц...")
        if not generator.add_coordinates_to_locations():
            print("❌ Не удалось добавить координаты")
            return
        
        # 2. Проверяем техно-столицы
        print("\n2. Проверка координат техно-столиц...")
        if not generator.verify_techno_capitals():
            print("⚠️ Не все техно-столицы найдены в базе")
        
        # 3. Создаем специализированные views
        print("\n3. Создание аналитических views для техно-аналитики...")
        if not generator.create_techno_views():
            print("❌ Не удалось создать аналитические views")
            return
            
        # 4. Генерируем sample data
        print("\n4. Подготовка демонстрационных данных...")
        if not generator.generate_sample_data_for_superset():
            print("⚠️ Не удалось создать демонстрационные данные")
        
        print("\n🎉 НАСТРОЙКА ЗАВЕРШЕНА!")
        print("=" * 60)
        print("Теперь доступны следующие views для Superset:")
        print("  • techno_events_geo - мероприятия с координатами")
        print("  • techno_country_analysis - анализ по странам") 
        print("  • techno_genre_city_heatmap - heatmap жанров по городам")
        print("  • techno_scene_growth - рост сцен по месяцам")
        print("  • techno_popular_genres - популярность жанров")
        print("\nМожно создавать визуализации в Apache Superset!")
        
    except Exception as e:
        print(f"❌ Критическая ошибка: {e}")
    finally:
        if generator:
            generator.close_connection()

if __name__ == "__main__":
    main()