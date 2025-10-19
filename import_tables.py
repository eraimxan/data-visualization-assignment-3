# scripts/find_and_import_tables.py
import requests
import json
import time
import sys

# Устанавливаем кодировку для Windows
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass

class SupersetImporter:
    def __init__(self):
        self.base_url = "http://localhost:8088"
        self.username = "admin"
        self.password = "admin"
        self.access_token = None
        
    def login(self):
        """Аутентификация в Superset"""
        login_data = {
            "username": self.username,
            "password": self.password,
            "provider": "db"
        }
        
        response = requests.post(
            f"{self.base_url}/api/v1/security/login",
            json=login_data
        )
        
        if response.status_code == 200:
            self.access_token = response.json()["access_token"]
            print("[OK] Успешная аутентификация")
            return True
        else:
            print(f"[ERROR] Ошибка аутентификации: {response.text}")
            return False
    
    def get_headers(self):
        """Получить заголовки с токеном"""
        return {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }
    
    def list_all_databases(self):
        """Показать все доступные базы данных"""
        response = requests.get(
            f"{self.base_url}/api/v1/database/",
            headers=self.get_headers()
        )
        
        if response.status_code == 200:
            databases = response.json()["result"]
            print("\n[INFO] Найдены базы данных:")
            for db in databases:
                print(f"  - ID: {db['id']}, Name: {db['database_name']}")
            return databases
        else:
            print(f"[ERROR] Не удалось получить список БД: {response.text}")
            return []
    
    def find_database_by_name(self, search_terms):
        """Найти базу данных по различным вариантам названия"""
        databases = self.list_all_databases()
        
        for db in databases:
            db_name_lower = db["database_name"].lower()
            for term in search_terms:
                if term.lower() in db_name_lower:
                    print(f"[OK] Найдена подходящая БД: {db['database_name']} (ID: {db['id']})")
                    return db["id"]
        
        print("[ERROR] Не найдено подходящей базы данных")
        return None
    
    def import_table(self, db_id, table_name):
        """Импортировать таблицу в Superset"""
        table_data = {
            "database": db_id,
            "schema": "public",
            "table_name": table_name
        }
        
        response = requests.post(
            f"{self.base_url}/api/v1/dataset/",
            headers=self.get_headers(),
            json=table_data
        )
        
        if response.status_code in [200, 201]:
            print(f"[OK] Таблица {table_name} импортирована")
            return response.json()["id"]
        elif response.status_code == 422:
            # Таблица уже существует
            print(f"[INFO] Таблица {table_name} уже импортирована")
            return "exists"
        else:
            print(f"[ERROR] Ошибка импорта {table_name}: {response.text}")
            return None
    
    def import_all_tables(self):
        """Импортировать все таблицы"""
        if not self.login():
            return False
        
        # Попробуем разные варианты названий базы данных
        search_terms = [
            "techno", "events", "postgres", "localhost", 
            "5432", "techno_events", "techno events","Techno Events DB"
        ]
        
        db_id = self.find_database_by_name(search_terms)
        if not db_id:
            print("\n[ERROR] Не удалось найти базу данных автоматически")
            print("[INFO] Пожалуйста, укажите ID базы данных вручную:")
            databases = self.list_all_databases()
            if databases:
                db_id = input("Введите ID базы данных: ")
            else:
                return False
        
        tables = [
            'users', 'artists', 'events', 'eventhistory',
            'favoriteartists', 'favoritegenres', 'eventartists',
            'locations', 'countries', 'genres'
        ]
        
        imported_count = 0
        for table in tables:
            result = self.import_table(db_id, table)
            if result:
                imported_count += 1
            time.sleep(1)  # Пауза между запросами
        
        print(f"\n[OK] Импортировано таблиц: {imported_count}/{len(tables)}")
        return True

if __name__ == "__main__":
    importer = SupersetImporter()
    success = importer.import_all_tables()
    
    if not success:
        print("\n" + "="*60)
        print("РЕШЕНИЕ ПРОБЛЕМЫ:")
        print("="*60)
        print("1. Убедитесь, что база данных подключена в Superset")
        print("2. Проверьте название базы данных в интерфейсе Superset")
        print("3. Запустите скрипт снова после проверки")
        print("="*60)