import os
from db import add_asset, get_connection

INPUT_DIR = r"C:\Users\sasch\AUTOMATE_SOCIAL\input"
PRODUCTS_DIR = r"C:\Users\sasch\AUTOMATE_SOCIAL\products"

def sync_directory(directory, asset_type):
    count = 0
    if not os.path.exists(directory):
        print(f"Directory {directory} does not exist.")
        return count

    for item in os.listdir(directory):
        item_path = os.path.join(directory, item)
        if os.path.isdir(item_path):
            # Check if metadata.json exists to confirm it's a valid product folder
            if os.path.exists(os.path.join(item_path, "metadata.json")):
                product_id = item
                add_asset(product_id, asset_type)
                count += 1
    return count

def main():
    print("Syncing Hype assets from input/...")
    hype_count = sync_directory(INPUT_DIR, 'hype')
    print(f"Added/Verified {hype_count} hype assets.")

    print("Syncing Wallpaper assets from products/...")
    wallpaper_count = sync_directory(PRODUCTS_DIR, 'wallpaper')
    print(f"Added/Verified {wallpaper_count} wallpaper assets.")

    # Status ausgeben
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT asset_type, COUNT(*) as cnt FROM assets GROUP BY asset_type")
    rows = c.fetchall()
    print("\nAktueller DB Status:")
    for row in rows:
        print(f"- {row['asset_type']}: {row['cnt']}")
    conn.close()

if __name__ == '__main__':
    main()
