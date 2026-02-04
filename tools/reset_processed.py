#!/usr/bin/env python3
"""
Reset/Clear processed responses tracker
Useful when the detection system gets out of sync
"""

import os
import sys
import shutil
from datetime import datetime


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)


def main():
    """Main reset function"""
    processed_file = 'processed_responses.txt'
    
    print("=" * 70)
    print("PROCESSED RESPONSES MANAGER")
    print("=" * 70)
    
    if os.path.exists(processed_file):
        # Get file info
        file_size = os.path.getsize(processed_file)
        mod_time = datetime.fromtimestamp(os.path.getmtime(processed_file))
        
        with open(processed_file, 'r') as f:
            line_count = len(f.readlines())
        
        print(f"\nCurrent file: {processed_file}")
        print(f"  Size: {file_size} bytes")
        print(f"  Lines: {line_count}")
        print(f"  Last modified: {mod_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        
        print("Options:")
        print("  1) Clear all (delete file - next run will reprocess all posts)")
        print("  2) Backup and clear (backup to .bak - safe, can restore)")
        print("  3) View last 10 entries")
        print("  4) Cancel\n")
        
        choice = input("Select option (1-4): ").strip()
        
        if choice == '1':
            os.remove(processed_file)
            print(f"✓ Deleted {processed_file}")
            print("⚠️  Next scan will treat ALL posts as new!")
        
        elif choice == '2':
            backup_file = f"{processed_file}.bak"
            shutil.copy(processed_file, backup_file)
            os.remove(processed_file)
            print(f"✓ Backed up to {backup_file}")
            print(f"✓ Deleted {processed_file}")
            print("⚠️  Next scan will treat ALL posts as new!")
            print(f"   To restore: mv {backup_file} {processed_file}")
        
        elif choice == '3':
            with open(processed_file, 'r') as f:
                lines = f.readlines()
            print("\nLast 10 entries:")
            print("-" * 70)
            for line in lines[-10:]:
                print(f"  {line.strip()}")
        
        elif choice == '4':
            print("Cancelled")
        
        else:
            print("Invalid option")
    
    else:
        print(f"\n✓ No processed file found - system is clean")
        print("  All posts will be treated as new on next scan")
    
    print("\n" + "=" * 70)


if __name__ == "__main__":
    main()
