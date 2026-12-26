import hashlib,secrets
from datetime import datetime,timedelta,timezone
from app.db import connect
from app.config import SESSION_TTL_MINUTES
def hash_password(p):
 salt=secrets.token_hex(16); digest=hashlib.pbkdf2_hmac('sha256',p.encode(),salt.encode(),200000).hex(); return salt+'$'+digest
def verify_password(p,stored):
 try:
  salt,digest=stored.split('$',1); candidate=hashlib.pbkdf2_hmac('sha256',p.encode(),salt.encode(),200000).hex(); return secrets.compare_digest(candidate,digest)
 except Exception: return False
def login(uid,pwd):
 c=connect(); u=c.execute('SELECT * FROM users WHERE user_id=? AND active=1',(uid,)).fetchone()
 if not u or not verify_password(pwd,u['password_hash']): c.close(); return None
 token=secrets.token_urlsafe(32); h=hashlib.sha256(token.encode()).hexdigest(); now=datetime.now(timezone.utc); exp=now+timedelta(minutes=SESSION_TTL_MINUTES)
 c.execute('INSERT INTO sessions VALUES(?,?,?,?)',(h,uid,exp.isoformat(),now.isoformat())); c.commit(); c.close()
 return {'access_token':token,'expires_at':exp.isoformat(),'user':{'user_id':u['user_id'],'role':u['role'],'branch_id':u['branch_id'],'customer_id':u['customer_id']}}
def authenticate(token):
 if not token:return None
 h=hashlib.sha256(token.encode()).hexdigest(); c=connect(); row=c.execute('SELECT u.user_id,u.role,u.branch_id,u.customer_id,s.expires_at FROM sessions s JOIN users u ON u.user_id=s.user_id WHERE s.token_hash=? AND u.active=1',(h,)).fetchone()
 if not row:c.close();return None
 if datetime.fromisoformat(row['expires_at'])<=datetime.now(timezone.utc): c.execute('DELETE FROM sessions WHERE token_hash=?',(h,));c.commit();c.close();return None
 exp=(datetime.now(timezone.utc)+timedelta(minutes=SESSION_TTL_MINUTES)).isoformat();c.execute('UPDATE sessions SET expires_at=? WHERE token_hash=?',(exp,h));c.commit();c.close();return dict(row)
def logout(token):
 if token:
  h=hashlib.sha256(token.encode()).hexdigest();c=connect();c.execute('DELETE FROM sessions WHERE token_hash=?',(h,));c.commit();c.close()
