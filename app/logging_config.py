import logging,os
from logging.handlers import RotatingFileHandler
def setup_logging():
 os.makedirs('logs',exist_ok=True);root=logging.getLogger()
 if root.handlers:return
 root.setLevel(logging.INFO);fmt=logging.Formatter('%(asctime)s %(levelname)s %(name)s %(message)s');h=RotatingFileHandler('logs/app.log',maxBytes=1000000,backupCount=3);h.setFormatter(fmt);root.addHandler(h);root.addHandler(logging.StreamHandler())
