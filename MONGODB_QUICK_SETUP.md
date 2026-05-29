# 🚀 MongoDB Quick Setup Checklist

## Copy-Paste Instructions

Follow these exact steps. Save this file and check them off as you go!

---

## ✅ Phase 1: MongoDB Atlas Setup (15 min)

- [ ] **Step 1:** Go to https://www.mongodb.com/cloud/atlas
- [ ] **Step 2:** Click "Sign Up" → Create account with email
- [ ] **Step 3:** Verify email from inbox
- [ ] **Step 4:** On dashboard, click "Create Cluster"
- [ ] **Step 5:** Select "FREE" tier
- [ ] **Step 6:** Select region (closest to you or US)
- [ ] **Step 7:** Click "Create" → Wait 5-10 minutes ⏳

**After cluster is ready:**

- [ ] **Step 8:** Left sidebar → "Database Access"
- [ ] **Step 9:** Click "Add new database user"
- [ ] **Step 10:** 
  - Username: `bugsage`
  - Password: `GenerateSecurePassword123!` (save this!)
  - Click "Add User"

- [ ] **Step 11:** Left sidebar → "Network Access"
- [ ] **Step 12:** Click "Add IP Address"
- [ ] **Step 13:** Select "Add Current IP Address" → Confirm

---

## ✅ Phase 2: Get Connection String (5 min)

- [ ] **Step 1:** Go to "Databases" (left sidebar)
- [ ] **Step 2:** Click "Connect" button
- [ ] **Step 3:** Select "Connect your application"
- [ ] **Step 4:** Choose Python 3.6+
- [ ] **Step 5:** Copy the connection string

**Your connection string looks like:**
```
mongodb+srv://bugsage:GenerateSecurePassword123!@cluster0.abc123.mongodb.net/bugsage?retryWrites=true&w=majority

mongodb+srv://bugsage:GenerateSecurePassword123!@cluster25may.knyuftc.mongodb.net/?appName=Cluster25May
```

---

## ✅ Phase 3: Update .env File (2 min)

- [ ] **Step 1:** Open `.env` file in your project folder
- [ ] **Step 2:** Find this line:
  ```
  MONGODB_URI=
  ```
- [ ] **Step 3:** Paste your connection string:
  ```
  MONGODB_URI=mongodb+srv://bugsage:GenerateSecurePassword123!@cluster0.abc123.mongodb.net/bugsage?retryWrites=true&w=majority
  ```
- [ ] **Step 4:** Save file (Ctrl+S)

---

## ✅ Phase 4: Install Dependencies (5 min)

Open terminal/PowerShell and run:

```bash
cd c:\Users\aryan\Desktop\Bug-to-Fix AG_Project
pip install -r requirements.txt
```

Or just:
```bash
pip install pymongo
```

- [ ] Installation complete

---

## ✅ Phase 5: Verify Connection (2 min)

Run this command:

```bash
python verify_mongodb.py
```

**Expected output:**
```
✅ ALL CHECKS PASSED!
```

If you see errors, check:
- MONGODB_URI in .env is correct
- IP is whitelisted
- MongoDB cluster is "READY"

- [ ] Verification passed

---

## ✅ Phase 6: Test with App (5 min)

```bash
streamlit run app.py
```

- [ ] App starts successfully
- [ ] Dashboard opens at http://localhost:8501
- [ ] Click "Create Mock Ticket"
- [ ] Enter bug description
- [ ] Click "Submit Ticket"
- [ ] Watch pipeline progress

---

## ✅ Phase 7: Verify Data in MongoDB (3 min)

1. Go to https://cloud.mongodb.com
2. Login to your account
3. Click on your cluster
4. Click "Collections"
5. Expand "bugsage" → "tickets"
6. See your ticket document!

- [ ] Ticket appears in MongoDB

---

## ✅ Phase 8: Verify JSON Backup (1 min)

Open folder: `data/tickets/`

- [ ] See JSON files with ticket data
- [ ] Confirms dual persistence working

---

## ✅ All Done! 🎉

**Summary:**
- ✅ MongoDB Atlas account created
- ✅ Cluster deployed and ready
- ✅ Connection string in .env
- ✅ pymongo installed
- ✅ Verification passed
- ✅ App working with MongoDB
- ✅ Data syncing to cloud

---

## 📊 Monitoring Your Data

**View all your tickets in MongoDB:**

Go to: https://cloud.mongodb.com
→ Click cluster
→ Click "Collections"
→ Explore your data!

**In Python code:**
```python
from core.ticket_manager import get_manager
manager = get_manager()
print(f"Total tickets: {len(manager.all())}")
print(f"Stats: {manager.mongo.get_stats()}")
```

---

## ⚡ Pro Tips

1. **Keep MongoDB dashboard open** while testing:
   - One window: https://cloud.mongodb.com
   - Other window: http://localhost:8501
   - Create ticket → See it appear instantly! 🚀

2. **Check logs if issues:**
   ```bash
   tail -f data/bugsage.log | grep -i "mongodb"
   ```

3. **Manual connection test:**
   ```bash
   python -c "from core.storage.mongodb_client import MongoDBClient; print(MongoDBClient().is_connected())"
   ```

4. **View specific ticket:**
   ```bash
   python -c "from core.ticket_manager import get_manager; m = get_manager(); print(m.all()[0].__dict__ if m.all() else 'No tickets')"
   ```

---

## 🆘 Stuck? 

### Can't connect?
1. Check connection string in `.env`
2. Verify IP in MongoDB "Network Access"
3. Run: `python verify_mongodb.py`

### Can't find tickets?
1. Check MongoDB Atlas Collections tab
2. Check data/tickets/ folder for JSON
3. Create a new ticket and watch

### Need detailed help?
Read: `MONGODB_SETUP_GUIDE.md` (full troubleshooting section)

---

## 📝 Your Connection Info (SAVE THIS!)

**MongoDB Account:**
- Email: ________________
- Password: (stored securely)

**Database User:**
- Username: `bugsage`
- Password: `GenerateSecurePassword123!`

**Cluster Name:** `cluster0` (or your name)

**Connection String:**
```
mongodb+srv://bugsage:GenerateSecurePassword123!@cluster0.abc123.mongodb.net/bugsage?retryWrites=true&w=majority
```

**Cluster Region:** ________________

---

**Status:** 
- [ ] Not started
- [ ] In progress
- [ ] Complete! ✅

Last updated: [Date you complete this]

---

Questions? See `MONGODB_SETUP_GUIDE.md` for detailed explanations! 📖
