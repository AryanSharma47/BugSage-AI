#!/usr/bin/env python3
"""
Cleanup script to clear old tickets from MongoDB and JSON files.
Run: python cleanup_tickets.py [option]

Options:
  all       - Clear ALL tickets (start fresh)
  failed    - Clear only FAILED and REJECTED tickets
  1d        - Clear tickets older than 1 day (useful to keep recent work)
  [number]d - Clear tickets older than N days
"""
import sys
import os
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from core.ticket_manager import get_manager

def main():
    manager = get_manager()
    
    if len(sys.argv) < 2:
        print("❌ Please specify a cleanup option:")
        print("  python cleanup_tickets.py all          # Clear ALL tickets")
        print("  python cleanup_tickets.py failed       # Clear only failed/rejected")
        print("  python cleanup_tickets.py 1d           # Clear tickets older than 1 day")
        sys.exit(1)
    
    option = sys.argv[1].lower()
    
    if option == "all":
        count = manager.clear_all()
        print(f"✅ Cleared {count} tickets")
        
    elif option == "failed":
        count = manager.clear_failed_tickets()
        print(f"✅ Cleared {count} failed/rejected tickets")
        
    elif option.endswith("d"):
        try:
            days = int(option[:-1])
            count = manager.clear_old_tickets(days=days)
            print(f"✅ Cleared {count} tickets older than {days} day(s)")
        except ValueError:
            print(f"❌ Invalid option: {option}")
            sys.exit(1)
    else:
        print(f"❌ Unknown option: {option}")
        print("Valid options: all, failed, [number]d")
        sys.exit(1)

if __name__ == "__main__":
    main()
