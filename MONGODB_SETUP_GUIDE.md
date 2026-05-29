# MongoDB Setup Guide for BugSage AI

## 🚀 Quick Start: MongoDB Atlas (Cloud)

### Step 1: Create MongoDB Atlas Account (5 minutes)

1. Go to https://www.mongodb.com/cloud/atlas
2. Click "Sign Up" (or "Sign In" if you have account)
3. Create account with your email:
   - Email: your-email@gmail.com
   - Password: Create strong password
   - Click "Sign Up"
4. Verify email
5. Accept terms and create organization

### Step 2: Create Free Cluster (3 minutes)

After signup:
1. Click "Create Cluster"
2. Select "Free" tier (free forever for dev!)
3. Select region closest to you (or US)
4. Click "Create"
5. Wait 5-10 minutes for cluster to deploy ⏳

### Step 3: Create Database User (2 minutes)

1. In left sidebar, click "Database Access"
2. Click "Add new database user"
3. Choose "Password" authentication
4. Set username: `bugsage` (or any username)
5. Set password: `generateSecurePassword123!` (save this!)
6. Click "Add User"

### Step 4: Whitelist Your IP (2 minutes)

1. In left sidebar, click "Network Access"
2. Click "Add IP Address"
3. Select "Add Current IP Address" (automatically detects your IP)
4. Or select "Allow Access from Anywhere" (less secure, for development only)
5. Click "Confirm"

### Step 5: Get Connection String (3 minutes)

1. Go back to "Databases" (left sidebar)
2. Click "Connect" button on your cluster
3. Select "Connect your application"
4. Choose "Python" and version "3.6 or later"
5. Copy the connection string

**Example string:**
```
mongodb+srv://bugsage:generateSecurePassword123!@cluster0.abc123.mongodb.net/bugsage?retryWrites=true&w=majority
```

### Step 6: Add to BugSage AI (.env file)

1. Open `.env` file in your project:
   ```
   c:\Users\aryan\Desktop\Bug-to-Fix AG_Project\.env
   ```

2. Find this line:
   ```
   MONGODB_URI=
   ```

3. Paste your connection string:
   ```
   MONGODB_URI=mongodb+srv://bugsage:generateSecurePassword123!@cluster0.abc123.mongodb.net/bugsage?retryWrites=true&w=majority
   ```

4. Save the file

### Step 7: Install MongoDB Package

```bash
pip install -r requirements.txt
```

Or just the new package:
```bash
pip install pymongo>=4.6.0
```

### Step 8: Test Connection

```bash
python -c "from core.storage.mongodb_client import MongoDBClient; client = MongoDBClient(); print('✅ Connected!' if client.is_connected() else '❌ Not connected')"
```

**Expected output:**
```
✅ MongoDB indexes created
✅ Connected!
```

### Step 9: Start Your App!

```bash
streamlit run app.py
```

When you create a ticket, it will automatically save to MongoDB! 🎉

---

## 📋 What Happens When You Run the App

```
1. App starts
   ↓
2. TicketManager initializes
   ├─ Tries to connect to MongoDB
   │  ├─ ✅ If connected:
   │  │   └─ Loads tickets from MongoDB
   │  └─ ❌ If not connected:
   │      └─ Uses JSON files as fallback
   ↓
3. You create a ticket
   ↓
4. Ticket Manager saves it
   ├─ To MongoDB (fast, cloud)
   └─ To JSON (backup, local)
   ↓
5. Pipeline runs
   ├─ Processes ticket
   └─ Updates MongoDB + JSON after each stage
```

---

## 🔒 Security Best Practices

### ✅ DO:
- Use strong passwords for MongoDB user
- Keep `.env` file private (don't commit to git!)
- Use "Current IP" for production if possible
- Regularly backup your data in Atlas

### ❌ DON'T:
- Share your MongoDB connection string
- Commit `.env` to version control
- Use simple passwords like "123456"
- Leave "Allow from Anywhere" enabled in production

---

## 📊 View Your Data in MongoDB Atlas

### Option 1: Use MongoDB UI

1. Go to https://cloud.mongodb.com
2. Click on your cluster
3. Click "Collections"
4. You'll see:
   ```
   bugsage (database)
   └── tickets (collection)
       ├── Document 1
       ├── Document 2
       └── ... (all your tickets)
   ```

5. Click on a document to see its contents:
   ```json
   {
     "id": "18b0711e-8e03-49ec-8b54-affe03eb4389",
     "summary": "Login fails",
     "description": "...",
     "status": "APPROVED",
     "priority": "High",
     ...
   }
   ```

### Option 2: Use Python Code

```python
from core.storage.mongodb_client import MongoDBClient

mongo = MongoDBClient()

# Get all tickets
tickets = mongo.get_all_tickets()
print(f"Total tickets: {len(tickets)}")

# Get statistics
stats = mongo.get_stats()
print(f"Stats: {stats}")

# Get specific ticket
ticket = mongo.get_ticket("ticket-id-here")
print(ticket)

# Search by status
approved = mongo.get_tickets_by_status("APPROVED")
print(f"Approved tickets: {len(approved)}")
```

---

## 🆘 Troubleshooting

### Problem: "MongoDB connection failed"

**Solutions:**
1. Check MongoDB URI is correct in `.env`
2. Check username/password are correct
3. Verify IP is whitelisted in "Network Access"
4. Try connecting with MongoDB Compass (tool for debugging)

### Problem: "MONGODB_URI not found in environment variables"

**Solutions:**
1. Make sure `.env` file exists in project root
2. Make sure `MONGODB_URI=...` is in the file
3. Restart app after editing `.env`

### Problem: "Tickets not showing up in MongoDB"

**Solutions:**
1. Check if MongoDB is connected (check logs)
2. Manually create a ticket and check:
   - MongoDB UI (Collections tab)
   - JSON files (data/tickets/)
3. Run: `python -c "from core.ticket_manager import get_manager; m = get_manager(); print(m.mongo.get_all_tickets())"`

### Problem: "Connection timeout"

**Solutions:**
1. Check your internet connection
2. Check MongoDB cluster status (should be "READY")
3. Try adding IP manually instead of "Current IP"
4. Try different region for cluster

---

## 🆓 Free Tier Limits

MongoDB Atlas Free Tier includes:
- ✅ 512 MB storage (plenty for dev!)
- ✅ Unlimited databases & collections
- ✅ 100 max connections
- ✅ Shared cluster hardware
- ✅ Data retention: Forever
- ✅ Backups: Manual snapshots only

**Upgrade to Paid when:**
- You need >512 MB storage
- You need automatic backups
- You go to production

---

## 📞 Support

**If something doesn't work:**

1. Check logs:
   ```bash
   tail -f data/bugsage.log | grep -i "mongodb"
   ```

2. Check MongoDB status:
   ```bash
   python -c "from core.storage.mongodb_client import MongoDBClient; client = MongoDBClient(); print(client.is_connected())"
   ```

3. Verify connection string format:
   ```
   mongodb+srv://username:password@cluster.mongodb.net/bugsage?retryWrites=true&w=majority
   ```

4. Check MongoDB Atlas documentation: https://docs.mongodb.com/atlas/

---

## ✨ What I Implemented For You

### New Files Created:
- `core/storage/__init__.py` - Storage module
- `core/storage/mongodb_client.py` - MongoDB client with all methods

### Updated Files:
- `core/ticket_manager.py` - Now uses MongoDB!
- `requirements.txt` - Added pymongo
- `.env` - Added MONGODB_URI

### Features Included:
- ✅ Automatic connection to MongoDB
- ✅ Fallback to JSON if MongoDB unavailable
- ✅ Dual persistence (MongoDB + JSON backup)
- ✅ All CRUD operations
- ✅ Query by status, priority, source
- ✅ Statistics & aggregations
- ✅ Thread-safe operations
- ✅ Comprehensive error handling
- ✅ Automatic retries on failures

---

## 🎯 Next Steps

1. **Create MongoDB Atlas account** (5 min)
2. **Get connection string** (5 min)
3. **Add to .env** (1 min)
4. **Install pymongo** (1 min)
5. **Test connection** (1 min)
6. **Run app** (start with `streamlit run app.py`)
7. **Create a ticket** and watch it save to MongoDB!

---

## 💡 Pro Tips

1. **Test MongoDB before presenting:**
   ```bash
   streamlit run app.py
   # Create a mock ticket
   # Check it appears in MongoDB Atlas UI
   ```

2. **Monitor in real-time:**
   - Keep MongoDB Atlas open in one window
   - Your app in another window
   - Create ticket → See it appear in real-time in MongoDB!

3. **Show your teachers:**
   - Open MongoDB Atlas Collections tab
   - Show how tickets appear automatically
   - Show the JSON structure
   - Explain why it's better than files

4. **Backup your data:**
   - In MongoDB Atlas, go to "Backup" tab
   - Click "Create Backup" manually
   - Can restore if needed

---

Good luck with MongoDB! You're now using enterprise-grade database! 🚀
