# scripts/export_events_csv.py
import pandas as pd
import psycopg2
from datetime import datetime

def export_events_to_csv():
    """Экспортировать текущие данные о мероприятиях в CSV"""
    conn = psycopg2.connect(
        host="localhost",
        database="techno_events",
        user="postgres", 
        password="2005",
        port="5432"
    )
    
    query = """
    SELECT 
        id, name, date, genreid, locationid, venue,
        description, coverurl
    FROM events
    WHERE date >= NOW() - INTERVAL '30 days'
    """
    
    df = pd.read_sql_query(query, conn)
    df.to_csv('data/events_snapshot.csv', index=False)
    print(f"✅ Экспортировано {len(df)} мероприятий в CSV")
    
    conn.close()

if __name__ == "__main__":
    export_events_to_csv()