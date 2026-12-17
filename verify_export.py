"""Run from the extracted evidence folder: python verify.py"""
import json,hashlib,base64
from pathlib import Path
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import ec
root=Path(__file__).resolve().parent
def canon(o):return json.dumps(o,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
try:
 m=json.loads((root/"manifest.json").read_text());key=serialization.load_pem_public_key((root/"public_key.pem").read_bytes());prev="0"*64
 if not m["chunks"]:raise ValueError("empty manifest")
 for i,record in enumerate(m["chunks"],1):
  c=dict(record);path=c.pop("path");sig=base64.b64decode(c.pop("signature"))
  if c["seq"]!=i or c["previous_hash"]!=prev or c["hash"]!=sha((root/path).read_bytes()):raise ValueError(f"chunk {i} hash or chain mismatch")
  key.verify(sig,canon(c),ec.ECDSA(hashes.SHA256()));prev=c["hash"]
 prev="0"*64
 for row in json.loads((root/"custody_log.json").read_text()):
  rec={k:row[k] for k in ["incident","time","actor","event","detail","prev"]}
  if rec["prev"]!=prev or sha(canon(rec))!=row["hash"]:raise ValueError("audit chain mismatch")
  prev=row["hash"]
 print("PASS: local hashes, signatures and chains verify. No trusted time or independent key attestation.")
except Exception as e:
 print("FAIL:",type(e).__name__,e);raise SystemExit(1)
