"""
MongoDB Connection Verification Script
Run this to verify your MongoDB setup is working correctly.
"""
import sys
import os
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv
load_dotenv()

print("\n" + "="*60)
print("🔍 BugSage AI - MongoDB Connection Verification")
print("="*60 + "\n")

# Check 1: Is pymongo installed?
print("✓ Step 1: Checking if pymongo is installed...")
try:
    import pymongo
    print(f"  ✅ pymongo {pymongo.__version__} is installed\n")
except ImportError:
    print("  ❌ pymongo is NOT installed!")
    print("  💡 Run: pip install pymongo\n")
    sys.exit(1)

# Check 2: Is MONGODB_URI set?
print("✓ Step 2: Checking MONGODB_URI environment variable...")
mongo_uri = os.getenv("MONGODB_URI", "").strip()
if not mongo_uri:
    print("  ❌ MONGODB_URI is empty or not set!")
    print("  💡 Add MONGODB_URI=... to your .env file\n")
    print("  📖 See MONGODB_SETUP_GUIDE.md for instructions\n")
    sys.exit(1)

# Mask sensitive parts
masked_uri = mongo_uri[:20] + "..." + mongo_uri[-20:] if len(mongo_uri) > 40 else "***"
print(f"  ✅ MONGODB_URI is set: {masked_uri}\n")

# Check 3: Can we import MongoDBClient?
print("✓ Step 3: Importing MongoDBClient...")
try:
    from core.storage.mongodb_client import MongoDBClient
    print("  ✅ MongoDBClient imported successfully\n")
except ImportError as e:
    print(f"  ❌ Failed to import MongoDBClient: {e}")
    print("  💡 Make sure core/storage/mongodb_client.py exists\n")
    sys.exit(1)

# Check 4: Can we connect to MongoDB?
print("✓ Step 4: Connecting to MongoDB Atlas...")
try:
    mongo = MongoDBClient()
    if not mongo.is_connected():
        print("  ⚠️  Connection failed!")
        print("  💡 Check these:")
        print("     - Is MONGODB_URI correct in .env?")
        print("     - Is your IP whitelisted in MongoDB Atlas?")
        print("     - Is your MongoDB cluster status 'READY'?")
        print("     - Do username/password match?\n")
        sys.exit(1)
    print("  ✅ Connected to MongoDB Atlas!\n")
except Exception as e:
    print(f"  ❌ Connection error: {e}\n")
    sys.exit(1)

# Check 5: Can we access the database?
print("✓ Step 5: Accessing database...")
try:
    stats = mongo.get_stats()
    print(f"  ✅ Database accessible!")
    print(f"     Total tickets: {stats.get('total_tickets', 0)}\n")
except Exception as e:
    print(f"  ❌ Database access error: {e}\n")
    sys.exit(1)

# Check 6: TicketManager integration
print("✓ Step 6: Testing TicketManager integration...")
try:
    from core.ticket_manager import get_manager
    manager = get_manager()
    if manager.mongo and manager.mongo.is_connected():
        print("  ✅ TicketManager using MongoDB!\n")
    else:
        print("  ⚠️  TicketManager using JSON fallback (MongoDB not connected)\n")
except Exception as e:
    print(f"  ❌ TicketManager error: {e}\n")
    sys.exit(1)

# All checks passed!
print("="*60)
print("✅ ALL CHECKS PASSED!")
print("="*60)
print("""
🎉 Your MongoDB setup is working perfectly!

Next steps:
1. Run: streamlit run app.py
2. Create a mock ticket from the dashboard
3. Watch it appear in MongoDB Atlas (Collections tab)

To monitor in real-time:
- Open MongoDB Atlas in one window: https://cloud.mongodb.com
- Open BugSage AI in another: http://localhost:8501
- Create tickets and watch them sync instantly!

For more help, see MONGODB_SETUP_GUIDE.md
""")
