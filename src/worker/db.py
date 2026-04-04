import sqlite3
import os
import json
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), 'social_state.db')

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    c = conn.cursor()
    
    # Assets Tabelle: Speichert das grundlegende Video (product_id) und ob es Hype oder Wallpaper ist
    c.execute('''
        CREATE TABLE IF NOT EXISTS assets (
            product_id TEXT PRIMARY KEY,
            asset_type TEXT NOT NULL, -- 'hype' oder 'wallpaper'
            status TEXT DEFAULT 'new', -- 'new', 'posted', 'evergreen', 'archived'
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Post Instances: Welches Asset wurde wann auf welcher Plattform gepostet
    c.execute('''
        CREATE TABLE IF NOT EXISTS post_instances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id TEXT,
            platform TEXT NOT NULL, -- 'youtube', 'tiktok', 'instagram', 'pinterest', 'x'
            posted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES assets(product_id)
        )
    ''')

    # Metrics Tabelle (optional für später, schon mal vorbereitet)
    c.execute('''
        CREATE TABLE IF NOT EXISTS metrics (
            product_id TEXT,
            platform TEXT,
            views INTEGER DEFAULT 0,
            likes INTEGER DEFAULT 0,
            comments INTEGER DEFAULT 0,
            shares INTEGER DEFAULT 0,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (product_id, platform),
            FOREIGN KEY (product_id) REFERENCES assets(product_id)
        )
    ''')
    
    conn.commit()
    conn.close()

def add_asset(product_id, asset_type):
    conn = get_connection()
    c = conn.cursor()
    c.execute(
        "INSERT OR IGNORE INTO assets (product_id, asset_type) VALUES (?, ?)", 
        (product_id, asset_type)
    )
    conn.commit()
    conn.close()

def log_post(product_id, platform):
    conn = get_connection()
    c = conn.cursor()
    c.execute(
        "INSERT INTO post_instances (product_id, platform) VALUES (?, ?)",
        (product_id, platform)
    )
    c.execute(
        "UPDATE assets SET status = 'posted' WHERE product_id = ?",
        (product_id,)
    )
    conn.commit()
    conn.close()

def get_next_candidate(asset_type=None):
    """
    Holt das nächste noch nicht gepostete Asset.
    Wenn asset_type ('hype', 'wallpaper') angegeben ist, wird danach gefiltert.
    """
    conn = get_connection()
    c = conn.cursor()
    
    query = "SELECT * FROM assets WHERE status = 'new'"
    params = []
    
    if asset_type:
        query += " AND asset_type = ?"
        params.append(asset_type)
        
    query += " ORDER BY created_at ASC LIMIT 1"
    
    c.execute(query, params)
    row = c.fetchone()
    conn.close()
    
    return dict(row) if row else None

if __name__ == '__main__':
    init_db()
    print("Database initialized.")
