import os
import time
from pathlib import Path
from datetime import datetime
import random

def create_dummy_file(path, content="Dummy content", year=None):
    try:
        # Create file
        with open(path, 'w') as f:
            f.write(content)
        
        # Modify Timestamp if year provided
        if year:
            # Create a timestamp for mid-year
            date_str = f"{year}-06-15 12:00:00"
            dt = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
            mod_time = time.mktime(dt.timetuple())
            
            # Update Access and Modified times
            os.utime(path, (mod_time, mod_time))
            
        print(f"Created: {path} (Year: {year if year else 'Current'})")
            
    except Exception as e:
        print(f"Error creating {path}: {e}")

def main():
    base_dir = Path("TEST_GROUND_TRUTH")
    # Clean recreate
    if base_dir.exists():
        import shutil
        try:
            shutil.rmtree(base_dir)
        except:
            pass
    base_dir.mkdir(exist_ok=True)

    print(f"Generating INTELLIGENT test data in '{base_dir.absolute()}'...\n")

    # 1. Standard Categories
    create_dummy_file(base_dir / "invoice_2024.pdf", "Invoice content")
    create_dummy_file(base_dir / "setup.exe", "Binary content")
    create_dummy_file(base_dir / "song.mp3", "Music content")
    create_dummy_file(base_dir / "movie.mp4", "Video content")

    # 2. Year Sorting Test (Images)
    # Since we can't easily write valid EXIF binary data without PIL/piexif in a simple script,
    # we rely on the FALLBACK mechanism of NanoSort (Filesystem Date) which we CAN manipulate.
    # This proves the "Year Logic" works generally.
    
    years = [2015, 2018, 2021, 2024, 2026]
    
    for y in years:
        filename = f"photo_from_{y}.jpg"
        create_dummy_file(base_dir / filename, f"Image data from {y}", year=y)
        
        filename2 = f"holiday_{y}.png"
        create_dummy_file(base_dir / filename2, f"PNG data from {y}", year=y)

    print("\n✅ Test data generated! Contains files from 2015-2026.")
    print("👉 Run NanoSort now to see them sorted into 09_Bilder/YYYY folders!")

if __name__ == "__main__":
    main()
