import sqlite3,json,os
from app.config import DATABASE_PATH
SCHEMA="""
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS branches(branch_id TEXT PRIMARY KEY,branch_name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS customers(customer_id TEXT PRIMARY KEY,full_name TEXT NOT NULL,branch_id TEXT NOT NULL,phone TEXT,email TEXT,created_at TEXT);
CREATE TABLE IF NOT EXISTS loans(loan_id TEXT PRIMARY KEY,customer_id TEXT NOT NULL,branch_id TEXT NOT NULL,loan_type TEXT,principal_amount REAL,annual_interest_rate REAL,disbursement_date TEXT,tenure_months INTEGER,loan_status TEXT);
CREATE TABLE IF NOT EXISTS payments(payment_id TEXT PRIMARY KEY,loan_id TEXT NOT NULL,customer_id TEXT NOT NULL,branch_id TEXT NOT NULL,due_date TEXT,paid_date TEXT,due_amount REAL,paid_amount REAL,payment_status TEXT,payment_method TEXT,reference_no TEXT,notes TEXT);
CREATE TABLE IF NOT EXISTS users(user_id TEXT PRIMARY KEY,password_hash TEXT NOT NULL,role TEXT NOT NULL,branch_id TEXT,customer_id TEXT,active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY,user_id TEXT NOT NULL,expires_at TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ix_payments_paid_date ON payments(paid_date);
CREATE INDEX IF NOT EXISTS ix_payments_branch ON payments(branch_id);
"""
def connect(readonly=False):
 if readonly:
  path=os.path.abspath(DATABASE_PATH); c=sqlite3.connect(f"file:{path}?mode=ro",uri=True,check_same_thread=False)
 else:
  os.makedirs(os.path.dirname(DATABASE_PATH) or ".",exist_ok=True); c=sqlite3.connect(DATABASE_PATH,check_same_thread=False)
 c.row_factory=sqlite3.Row; c.execute("PRAGMA foreign_keys=ON"); return c
def init_db():
 c=connect(); c.executescript(SCHEMA); c.commit(); c.close()
def seed_db():
 from app.services.auth_service import hash_password
 init_db(); c=connect()
 if c.execute("SELECT COUNT(*) FROM customers").fetchone()[0]: c.close(); return
 d=json.load(open("data/sample_data.json",encoding="utf-8"))
 c.executemany("INSERT INTO branches VALUES(:branch_id,:branch_name)",d['branches'])
 c.executemany("INSERT INTO customers VALUES(:customer_id,:full_name,:branch_id,:phone,:email,:created_at)",d['customers'])
 c.executemany("INSERT INTO loans VALUES(:loan_id,:customer_id,:branch_id,:loan_type,:principal_amount,:annual_interest_rate,:disbursement_date,:tenure_months,:loan_status)",d['loans'])
 c.executemany("INSERT INTO payments VALUES(:payment_id,:loan_id,:customer_id,:branch_id,:due_date,:paid_date,:due_amount,:paid_amount,:payment_status,:payment_method,:reference_no,:notes)",d['payments'])
 demo=[('admin','Admin@123','admin',None,None),('hyd_user','Hyd@123','bank_user','HYD',None),('mum_user','Mum@123','bank_user','MUM',None),('customer_1','Cust@123','customer',None,'CUST001'),('customer_11','Cust@123','customer',None,'CUST011')]
 for uid,pwd,role,branch,cid in demo: c.execute("INSERT INTO users VALUES(?,?,?,?,?,1)",(uid,hash_password(pwd),role,branch,cid))
 c.commit(); c.close()
