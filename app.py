<<<<<<< HEAD
import streamlit as st
import torch
import cv2
import numpy as np
import av
import threading
import time
from collections import deque
from pathlib import Path
from PIL import Image
from model import CNN_LSTM
from rwf_utils import (
    CLASS_TO_IDX,
    SAMPLE_EVERY_N,
    SEQUENCE_LENGTH,
    bgr_frame_to_rgb_sample,
    decode_sampled_frames,
    rgb_frames_to_tensor,
)
from streamlit_webrtc import VideoProcessorBase, webrtc_streamer

# Load trained model
device = "cuda" if torch.cuda.is_available() else "cpu"
model = CNN_LSTM().to(device)
corrected_checkpoint = Path("rwf2000_corrected_model.pth")
checkpoint_path = (
    corrected_checkpoint
    if corrected_checkpoint.exists()
    else Path("rwf2000_final_model.pth")
)
checkpoint = torch.load(
    checkpoint_path,
    map_location=device,
    weights_only=True,
)
checkpoint_is_validated = checkpoint_path == corrected_checkpoint
if checkpoint_is_validated:
    if checkpoint.get("class_to_idx") != CLASS_TO_IDX:
        raise ValueError("Checkpoint class mapping does not match the app")
    state_dict = checkpoint["model_state_dict"]
else:
    state_dict = checkpoint
model.load_state_dict(state_dict, strict=True)
model.eval()

def predict_video_bytes(avi_bytes):
    frames = decode_sampled_frames(avi_bytes)
    frames_tensor = rgb_frames_to_tensor(frames, device)
    with torch.inference_mode():
        probabilities = torch.softmax(model(frames_tensor), dim=1)[0].cpu().tolist()
    label = "Violence" if probabilities[1] >= probabilities[0] else "Non-Violence"
    return label, probabilities[0], probabilities[1]

# ---------- STREAMLIT UI ----------

st.set_page_config(
    page_title="Violence Detection App",  # Title in the browser tab
    page_icon="⚠",  # You can use an emoji or a local image file
    layout="centered"  # or "wide"
)

st.title("Violence Detection App")
if not checkpoint_is_validated:
    st.warning(
        "The loaded rwf2000_final_model.pth has no training-label or validation "
        "metadata. Treat its predictions as unverified until corrected training "
        "and validation produce rwf2000_corrected_model.pth."
    )

option = st.radio("Choose mode:", ["Upload Video", "Webcam Real-Time"])

if option == "Upload Video":
    uploaded_file = st.file_uploader("Upload an AVI or MP4 video", type=["avi","mp4"])
    if uploaded_file:
        st.video(uploaded_file)
        bytes_data = uploaded_file.read()
        label, non_violence_probability, violence_probability = predict_video_bytes(bytes_data)
        st.markdown(f"### Prediction: **{label}**")
        probability_columns = st.columns(2)
        probability_columns[0].metric(
            "Non-Violence probability",
            f"{non_violence_probability:.1%}",
        )
        probability_columns[1].metric(
            "Violence probability",
            f"{violence_probability:.1%}",
        )

elif option == "Webcam Real-Time":
    class VideoProcessor(VideoProcessorBase):
        def __init__(self):
            self.frames_buffer = deque(maxlen=SEQUENCE_LENGTH)
            self.frame_index = 0
            self.result_lock = threading.Lock()
            self.latest_result = None

        def recv(self, frame):
            image_bgr = frame.to_ndarray(format="bgr24")
            if self.frame_index % SAMPLE_EVERY_N == 0:
                self.frames_buffer.append(bgr_frame_to_rgb_sample(image_bgr))
                if len(self.frames_buffer) == SEQUENCE_LENGTH:
                    frames_tensor = rgb_frames_to_tensor(
                        np.stack(self.frames_buffer),
                        device,
                    )
                    with torch.inference_mode():
                        probabilities = torch.softmax(
                            model(frames_tensor),
                            dim=1,
                        )[0].cpu().tolist()
                    label = (
                        "Violence"
                        if probabilities[1] >= probabilities[0]
                        else "Non-Violence"
                    )
                    with self.result_lock:
                        self.latest_result = (
                            label,
                            probabilities[0],
                            probabilities[1],
                        )
            self.frame_index += 1

            with self.result_lock:
                result = self.latest_result
            if result is not None:
                label, non_violence_probability, violence_probability = result
                color = (0, 0, 255) if label == "Violence" else (0, 255, 0)
                cv2.putText(
                    image_bgr,
                    f"Prediction: {label}",
                    (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    color,
                    2,
                )
                cv2.putText(
                    image_bgr,
                    f"Non-Violence: {non_violence_probability:.1%}",
                    (10, 58),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.65,
                    (255, 255, 255),
                    2,
                )
                cv2.putText(
                    image_bgr,
                    f"Violence: {violence_probability:.1%}",
                    (10, 84),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.65,
                    (255, 255, 255),
                    2,
                )
            return av.VideoFrame.from_ndarray(image_bgr, format="bgr24")

    webrtc_context = webrtc_streamer(
        key="example",
        video_processor_factory=VideoProcessor,
    )
    probability_placeholder = st.empty()
    if webrtc_context.state.playing:
        while webrtc_context.state.playing:
            processor = webrtc_context.video_processor
            result = None
            if processor is not None:
                with processor.result_lock:
                    result = processor.latest_result
            if result is None:
                probability_placeholder.info(
                    "Waiting for 32 sampled frames before the first prediction."
                )
            else:
                label, non_violence_probability, violence_probability = result
                with probability_placeholder.container():
                    st.markdown(f"### Prediction: **{label}**")
                    probability_columns = st.columns(2)
                    probability_columns[0].metric(
                        "Non-Violence probability",
                        f"{non_violence_probability:.1%}",
                    )
                    probability_columns[1].metric(
                        "Violence probability",
                        f"{violence_probability:.1%}",
                    )
            time.sleep(0.25)
=======
from __future__ import annotations
import asyncio, base64, hashlib, hmac, io, json, os, secrets, sqlite3, threading, time, uuid, zipfile
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
import joblib
import pandas as pd
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parent
DATA=Path(os.environ.get("MOUNA_HOME", ROOT/"runtime"))
DATA.mkdir(parents=True,exist_ok=True)
LOCK=threading.RLock()
METRICS=json.loads((ROOT/"data/metrics.json").read_text())
MODEL=joblib.load(ROOT/"data/sensor_model.joblib")
FEATURES=MODEL["features"]
TERMINAL={"CLOSED","CANCELLED","FAILED"}
TRANSITIONS={"DETECTED":{"CREATED","CANCELLED"},"CREATED":{"DISPATCHED","CANCELLED","FAILED"},"DISPATCHED":{"DELIVERED","FAILED","CANCELLED"},"DELIVERED":{"ACKNOWLEDGED","FAILED","CANCELLED"},"ACKNOWLEDGED":{"RESPONDING","CANCELLED"},"RESPONDING":{"REACHED","CANCELLED"},"REACHED":{"RESOLVED"},"RESOLVED":{"CLOSED"}}
NODES=[{"id":"SL-01","name":"North gate","lat":13.0840,"lon":80.2707,"health":"online"},{"id":"SL-02","name":"Library crossing","lat":13.0828,"lon":80.2720,"health":"online"},{"id":"SL-03","name":"East junction","lat":13.0818,"lon":80.2694,"health":"online"},{"id":"SL-04","name":"South walkway","lat":13.0808,"lon":80.2715,"health":"maintenance"}]
ROUTES=["112 simulator","Kaaval Uthavi simulator","bSafe simulator","Trusted contact simulator"]
def utc(ts=None): return datetime.fromtimestamp(ts if ts is not None else time.time(),timezone.utc).isoformat(timespec="seconds")
def canon(o): return json.dumps(o,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def sha(b): return hashlib.sha256(b).hexdigest()
def b64(b): return base64.b64encode(b).decode()
def un64(s): return base64.b64decode(s)
def local_secret(name,n):
    p=DATA/name
    if not p.exists():
        p.write_bytes(secrets.token_bytes(n)); os.chmod(p,0o600)
    return p.read_bytes()
MASTER=local_secret("master.key",32)
RADIO=local_secret("radio.key",32)
KEYFILE=DATA/"signing.pem"
if not KEYFILE.exists():
    KEYFILE.write_bytes(ec.generate_private_key(ec.SECP256R1()).private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption())); os.chmod(KEYFILE,0o600)
SIGN=serialization.load_pem_private_key(KEYFILE.read_bytes(),password=None)
PUBLIC=SIGN.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo)
def encrypt(key,content,aad):
    nonce=secrets.token_bytes(12); return b64(nonce+AESGCM(key).encrypt(nonce,content,aad))
def decrypt(key,blob,aad):
    raw=un64(blob); return AESGCM(key).decrypt(raw[:12],raw[12:],aad)
DB=sqlite3.connect(DATA/"mouna.sqlite3",check_same_thread=False)
DB.row_factory=sqlite3.Row
DB.executescript("""PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS incidents(id TEXT PRIMARY KEY, trigger TEXT, scenario TEXT, status TEXT, risk REAL, reasons TEXT, path TEXT, lat REAL, lon REAL, accuracy INTEGER, created REAL, updated REAL, cancel_until REAL, auto_ack INTEGER, escalated INTEGER DEFAULT 0, event_key TEXT UNIQUE, secret TEXT, delete_at REAL, legal_hold INTEGER DEFAULT 0, hidden INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS audit(seq INTEGER PRIMARY KEY AUTOINCREMENT, incident TEXT, time TEXT, actor TEXT, event TEXT, detail TEXT, prev TEXT, hash TEXT);
CREATE TRIGGER IF NOT EXISTS no_audit_delete BEFORE DELETE ON audit BEGIN SELECT RAISE(ABORT,'append only'); END;
CREATE TRIGGER IF NOT EXISTS no_audit_update BEFORE UPDATE ON audit BEGIN SELECT RAISE(ABORT,'append only'); END;
CREATE TABLE IF NOT EXISTS chunks(incident TEXT, seq INTEGER, meta TEXT, cipher TEXT, PRIMARY KEY(incident,seq));
CREATE TABLE IF NOT EXISTS reference_pdf(id TEXT PRIMARY KEY, name TEXT, pages INTEGER, bytes INTEGER, uploaded TEXT, cipher TEXT);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT);
CREATE TABLE IF NOT EXISTS radio_seen(counter INTEGER PRIMARY KEY, event_key TEXT UNIQUE);
""")
DB.commit()
def setting(k,default=None):
    row=DB.execute("SELECT value FROM settings WHERE key=?",(k,)).fetchone(); return json.loads(row[0]) if row else default
def set_setting(k,v):
    DB.execute("INSERT OR REPLACE INTO settings VALUES(?,?)",(k,json.dumps(v)))
def audit(i,actor,event,detail):
    prev=DB.execute("SELECT hash FROM audit ORDER BY seq DESC LIMIT 1").fetchone(); prev=prev[0] if prev else "0"*64
    rec={"incident":i,"time":utc(),"actor":actor,"event":event,"detail":detail,"prev":prev}
    DB.execute("INSERT INTO audit(incident,time,actor,event,detail,prev,hash) VALUES(?,?,?,?,?,?,?)",(*rec.values(),sha(canon(rec))))
def get_inc(i):
    r=DB.execute("SELECT * FROM incidents WHERE id=?",(i,)).fetchone()
    if not r: raise HTTPException(404,"Incident not found")
    return dict(r)
def public(r):
    r=dict(r); r.pop("secret",None); r.pop("event_key",None); r["reasons"]=json.loads(r["reasons"]); return r
def inc_key(r):
    if not r["secret"]: raise HTTPException(410,"Evidence key destroyed")
    return decrypt(MASTER,r["secret"],r["id"].encode())
def transition(i,new,actor,detail=""):
    r=get_inc(i)
    if new not in TRANSITIONS.get(r["status"],set()): raise HTTPException(409,f"Illegal transition: {r['status']} → {new}")
    DB.execute("UPDATE incidents SET status=?,updated=? WHERE id=?",(new,time.time(),i))
    audit(i,actor,new,detail or "Simulated state transition")
def chunk(i,content,kind="sensor-snapshot"):
    r=get_inc(i); prev=DB.execute("SELECT seq,meta FROM chunks WHERE incident=? ORDER BY seq DESC LIMIT 1",(i,)).fetchone()
    seq=prev["seq"]+1 if prev else 1; prevhash=json.loads(prev["meta"])["hash"] if prev else "0"*64
    meta={"incident":i,"seq":seq,"capture_time":utc(),"kind":kind,"hash":sha(content),"previous_hash":prevhash}
    meta["signature"]=b64(SIGN.sign(canon(meta),ec.ECDSA(hashes.SHA256())))
    DB.execute("INSERT INTO chunks VALUES(?,?,?,?)",(i,seq,json.dumps(meta),encrypt(inc_key(r),content,canon(meta))))
    audit(i,"Demo device","EVIDENCE_CHUNK",f"Encrypted and signed chunk #{seq}; local clock only")
def dispatch(i):
    transition(i,"CREATED","Incident orchestrator","Incident created")
    transition(i,"DISPATCHED","Routing simulator",f"Simulated alert via {get_inc(i)['path']}")
def tick():
    now=time.time()
    for r in DB.execute("SELECT * FROM incidents").fetchall():
        i=r["id"]; status=r["status"]; elapsed=now-r["updated"]
        if r["delete_at"] and now>=r["delete_at"] and not r["legal_hold"] and r["secret"]:
            DB.execute("DELETE FROM chunks WHERE incident=?",(i,)); DB.execute("UPDATE incidents SET secret=NULL,delete_at=NULL WHERE id=?",(i,)); audit(i,"Vault","KEY_DESTROYED","Evidence ciphertext and wrapped key removed")
        if status=="DETECTED" and r["cancel_until"] and now>=r["cancel_until"]: dispatch(i)
        elif status=="DISPATCHED" and elapsed>=1: transition(i,"DELIVERED","Routing simulator","112 simulator accepted alert; no real dispatch")
        elif status=="DELIVERED" and r["auto_ack"] and elapsed>=2: transition(i,"ACKNOWLEDGED","Routing simulator","Simulated acknowledgement")
        elif status in ("DISPATCHED","DELIVERED") and now-r["created"]>=30 and not r["escalated"]:
            DB.execute("UPDATE incidents SET escalated=1 WHERE id=?",(i,)); audit(i,"Routing simulator","ESCALATED","No acknowledgement within 30s; simulated alternate routes")
        elif status=="ACKNOWLEDGED" and r["auto_ack"] and elapsed>=2: transition(i,"RESPONDING","Routing simulator","Simulated responder en route")
        if status in {"DISPATCHED","DELIVERED","ACKNOWLEDGED","RESPONDING"} and r["secret"] and setting("capture_consent",False):
            last=DB.execute("SELECT meta FROM chunks WHERE incident=? ORDER BY seq DESC LIMIT 1",(i,)).fetchone()
            if not last or now-datetime.fromisoformat(json.loads(last[0])["capture_time"]).timestamp()>=5:
                chunk(i,canon({"simulated":True,"status":status,"path":r["path"],"location":{"lat":r["lat"],"lon":r["lon"]},"time":utc()}))
    journey=setting("journey",None)
    if journey and journey["end"]<=now and not journey.get("expired"):
        journey["expired"]=True; set_setting("journey",journey); audit(None,"Check-in simulator","CHECK_IN_OVERDUE","Journey check-in due; deliberate SOS remains available")
    DB.commit()
async def ticker():
    while True:
        try:
            with LOCK: tick()
        except Exception as exc: print("Tick failed:",exc,flush=True)
        await asyncio.sleep(0.75)
@asynccontextmanager
async def lifespan(app):
    task=asyncio.create_task(ticker())
    yield
    task.cancel()
app=FastAPI(title="MOUNA • Local demo",lifespan=lifespan,docs_url="/docs")
@app.middleware("http")
async def security(request:Request,call_next):
    if request.method not in ("GET","HEAD","OPTIONS"):
        origin=request.headers.get("origin")
        if origin and origin not in {"http://127.0.0.1:8765","http://localhost:8765"} and origin!=f"http://{request.headers.get('host')}":
            return JSONResponse({"detail":"Cross-origin write blocked"},403)
    response=await call_next(request)
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["Referrer-Policy"]="no-referrer"
    response.headers["Cache-Control"]="no-store"
    return response
app.mount("/static",StaticFiles(directory=ROOT/"static"),name="static")
@app.get("/")
def index(): return FileResponse(ROOT/"static/index.html")
@app.get("/api/state")
def state():
    with LOCK:
        tick()
        rows=[public(r) for r in DB.execute("SELECT * FROM incidents WHERE hidden=0 ORDER BY created DESC LIMIT 100")]
        logs=[dict(r) for r in DB.execute("SELECT * FROM audit ORDER BY seq DESC LIMIT 100")]
        refs=[dict(r) for r in DB.execute("SELECT id,name,pages,bytes,uploaded FROM reference_pdf ORDER BY uploaded DESC")]
        counts={r["incident"]:r["n"] for r in DB.execute("SELECT incident,COUNT(*) n FROM chunks GROUP BY incident")}
        for r in rows: r["chunks"]=counts.get(r["id"],0)
        return {"now":time.time(),"incidents":rows,"audit":logs,"references":refs,"nodes":NODES,"routes":ROUTES,"internet":setting("internet",True),"auto_ack":setting("auto_ack",True),"capture_consent":setting("capture_consent",False),"journey":setting("journey"),"pins_set":bool(setting("pins")),"metrics":METRICS}
class Config(BaseModel):
    internet:bool|None=None; auto_ack:bool|None=None; capture_consent:bool|None=None
@app.post("/api/config")
def config(c:Config):
    with LOCK:
        for k,v in c.model_dump(exclude_none=True).items():
            set_setting(k,v); audit(None,"Demo operator","CONFIG",f"{k} = {v}")
        DB.commit()
    return {"ok":True}
class Sensor(BaseModel):
    scenario:str="walking"; values:dict[str,float]|None=None
def evaluate(s):
    if s.scenario not in METRICS["presets"]: raise HTTPException(400,"Unknown scenario")
    raw=dict(METRICS["presets"][s.scenario])
    if s.values:
        for k,v in s.values.items():
            if k not in FEATURES or not -1000<=v<=1000: raise HTTPException(422,"Invalid sensor input")
            raw[k]=v
    p=float(MODEL["model"].predict_proba(pd.DataFrame([[raw[k] for k in FEATURES]],columns=FEATURES))[0,1])
    reasons=[]
    if raw["acc_peak_g"]>=2.5 and raw["gyro_peak_dps"]>=150: reasons.append("Combined acceleration and rotation")
    if raw["mm_range_m"]<1.5 and raw["mm_radial_velocity_mps"]<-.5: reasons.append("Close-range approaching motion")
    if raw["distress_audio"]>=.5: reasons.append("Distress audio flag")
    if raw["gps_fix"]<.5: reasons.append("GPS unavailable (weak signal)")
    if raw["ble_connected"]<.5: reasons.append("BLE disconnect (weak signal)")
    # Motion is one signal family; GPS/BLE losses and audio never dispatch alone.
    strong_motion=raw["acc_peak_g"]>=2.5 and raw["gyro_peak_dps"]>=150
    corroboration=(raw["mm_range_m"]<1.5 and raw["mm_radial_velocity_mps"]<-.5) or raw["distress_audio"]>=.5
    eligible=p>=.70 and strong_motion and corroboration
    return {"scenario":s.scenario,"values":raw,"probability":p,"eligible":eligible,"reasons":reasons or ["No corroborating emergency pattern"]}
@app.post("/api/score")
def score(s:Sensor): return evaluate(s)
class Trigger(BaseModel):
    trigger:Literal["card","gesture","phrase","followed","sensor"]="card"; scenario:str="walking"; values:dict[str,float]|None=None; event_key:str=Field(default_factory=lambda:uuid.uuid4().hex,max_length=100); phrase_repeats:int=0
def radio_packet(event_key):
    counter=setting("radio_counter",0)+1; set_setting("radio_counter",counter)
    p={"device":"CARD-01","counter":counter,"time":int(time.time()),"event_key":event_key}
    tag=hmac.new(RADIO,canon(p),hashlib.sha256).hexdigest()
    return p,tag
def accept_radio(packet,tag):
    if abs(time.time()-packet["time"])>60 or not hmac.compare_digest(tag,hmac.new(RADIO,canon(packet),hashlib.sha256).hexdigest()): return False
    try: DB.execute("INSERT INTO radio_seen VALUES(?,?)",(packet["counter"],packet["event_key"])); return True
    except sqlite3.IntegrityError: return False
@app.post("/api/trigger")
def trigger(t:Trigger):
    with LOCK:
        old=DB.execute("SELECT id FROM incidents WHERE event_key=?",(t.event_key,)).fetchone()
        if old: return {"id":old[0],"deduplicated":True}
        s=evaluate(t)
        if t.trigger=="sensor" and not s["eligible"]: return {"id":None,"score":s,"message":"No alert: insufficient corroboration"}
        if t.trigger=="phrase" and t.phrase_repeats!=2: raise HTTPException(400,"Repeat the simulated phrase twice")
        now=time.time(); i="MN-"+uuid.uuid4().hex[:8].upper(); internet=setting("internet",True)
        path="BLE → Internet → Backend" if internet else "LoRa → SL-02 → Gateway (simulated)"
        if not internet:
            packet,tag=radio_packet(t.event_key)
            if not accept_radio(packet,tag): raise HTTPException(409,"Radio replay rejected")
        loc=s["values"]["gps_fix"]>=.5
        lat,lon=(13.08265,80.27148) if loc else (NODES[1]["lat"],NODES[1]["lon"])
        wrapped=encrypt(MASTER,secrets.token_bytes(32),i.encode())
        DB.execute("INSERT INTO incidents(id,trigger,scenario,status,risk,reasons,path,lat,lon,accuracy,created,updated,cancel_until,auto_ack,event_key,secret) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(i,t.trigger,t.scenario,"DETECTED",s["probability"],json.dumps(s["reasons"]),path,lat,lon,18 if loc else 150,now,now,now+10 if t.trigger=="sensor" else None,int(setting("auto_ack",True)),t.event_key,wrapped))
        audit(i,"Card simulator","DETECTED",("Potential emergency pattern" if t.trigger=="sensor" else "Deliberate trigger; ML bypassed")+" • "+path)
        if not internet: audit(i,"LoRa gateway simulator","RADIO_ACCEPTED","Authenticated packet and unique counter accepted; alert only")
        if setting("capture_consent",False): chunk(i,canon({"simulated":True,"features":s["values"],"time":utc()}))
        if t.trigger!="sensor": dispatch(i)
        DB.commit()
        return {"id":i,"score":s,"deduplicated":False}
class Action(BaseModel):
    status:Literal["ACKNOWLEDGED","RESPONDING","REACHED","RESOLVED","CLOSED"]
    actor:str=Field(min_length=2,max_length=80)
@app.post("/api/incidents/{i}/action")
def action(i:str,a:Action):
    with LOCK:
        transition(i,a.status,a.actor+" (simulated responder)","Explicit operator confirmation; not real rescue")
        DB.commit()
    return {"ok":True}
class Pins(BaseModel):
    cancel:str=Field(pattern=r"^\d{4,8}$"); duress:str=Field(pattern=r"^\d{4,8}$")
def hash_pin(pin,salt): return hashlib.pbkdf2_hmac("sha256",pin.encode(),un64(salt),100000).hex()
@app.post("/api/pins")
def pins(p:Pins):
    if p.cancel==p.duress: raise HTTPException(400,"PINs must differ")
    with LOCK:
        if setting("pins"): raise HTTPException(409,"PINs already configured; reset the demo runtime to change them")
        salt=b64(secrets.token_bytes(16)); set_setting("pins",{"salt":salt,"cancel":hash_pin(p.cancel,salt),"duress":hash_pin(p.duress,salt)}); DB.commit()
    return {"ok":True}
class PinAction(BaseModel):
    pin:str=Field(pattern=r"^\d{4,8}$")
def pin_type(pin):
    p=setting("pins")
    if not p: raise HTTPException(400,"Set up your demo PINs first")
    if setting("pin_block_until",0)>time.time(): raise HTTPException(429,"Too many attempts; wait 30 seconds")
    attempt=hash_pin(pin,p["salt"])
    for k in ["cancel","duress"]:
        if hmac.compare_digest(attempt,p[k]): set_setting("pin_attempts",0); DB.commit(); return k
    tries=setting("pin_attempts",0)+1; set_setting("pin_attempts",tries if tries<5 else 0)
    if tries>=5: set_setting("pin_block_until",time.time()+30)
    DB.commit(); raise HTTPException(403,"Incorrect PIN")
@app.post("/api/incidents/{i}/cancel")
def cancel(i:str,p:PinAction):
    with LOCK:
        r=get_inc(i); kind=pin_type(p.pin)
        if kind=="duress":
            DB.execute("UPDATE incidents SET hidden=1 WHERE id=?",(i,)); audit(i,"Vault","DURESS_CANCEL","Local incident hidden; simulated routing continues")
        else: transition(i,"CANCELLED","User","Normal PIN confirmed cancellation")
        DB.commit()
    return {"message":"Cancelled"}
@app.post("/api/incidents/{i}/delete")
def delete(i:str,p:PinAction):
    with LOCK:
        r=get_inc(i); kind=pin_type(p.pin)
        if kind=="duress":
            DB.execute("UPDATE incidents SET hidden=1 WHERE id=?",(i,)); audit(i,"Vault","DURESS_DELETE","Local incident hidden; evidence retained")
        else:
            if r["legal_hold"]: raise HTTPException(409,"Remove legal hold first")
            DB.execute("UPDATE incidents SET delete_at=? WHERE id=?",(time.time()+72*3600,i)); audit(i,"User","DELETE_SCHEDULED","72-hour delay; then key and ciphertext removed")
        DB.commit()
    return {"message":"Deletion request accepted"}
class Hold(BaseModel): enabled:bool
@app.post("/api/incidents/{i}/hold")
def hold(i:str,h:Hold):
    with LOCK:
        get_inc(i); DB.execute("UPDATE incidents SET legal_hold=?,delete_at=CASE WHEN ? THEN NULL ELSE delete_at END WHERE id=?",(int(h.enabled),int(h.enabled),i)); audit(i,"User","LEGAL_HOLD",str(h.enabled)); DB.commit()
    return {"ok":True}
class Journey(BaseModel): minutes:int=Field(ge=1,le=120)
@app.post("/api/journey")
def journey(j:Journey):
    with LOCK:
        set_setting("journey",{"start":time.time(),"end":time.time()+j.minutes*60}); audit(None,"User","JOURNEY_STARTED",f"{j.minutes} minute check-in"); DB.commit()
    return {"ok":True}
@app.delete("/api/journey")
def checkin():
    with LOCK: set_setting("journey",None); audit(None,"User","CHECK_IN","Journey ended"); DB.commit()
    return {"ok":True}
def evidence(i):
    r=get_inc(i); key=inc_key(r); records=[]
    for row in DB.execute("SELECT meta,cipher FROM chunks WHERE incident=? ORDER BY seq",(i,)):
        meta=json.loads(row["meta"]); content=decrypt(key,row["cipher"],canon(meta)); records.append((meta,content))
    return records
def verify(i,tamper=False):
    records=evidence(i); prev="0"*64
    for index,(meta,content) in enumerate(records,1):
        if tamper and index==1: content=bytes([content[0]^1])+content[1:] if content else b"x"
        unsigned={k:v for k,v in meta.items() if k!="signature"}
        try: SIGN.public_key().verify(un64(meta["signature"]),canon(unsigned),ec.ECDSA(hashes.SHA256()))
        except Exception: return False,len(records),f"Signature mismatch on chunk {index}"
        if meta["seq"]!=index or meta["previous_hash"]!=prev or sha(content)!=meta["hash"]: return False,len(records),f"Hash/chain mismatch on chunk {index}"
        prev=meta["hash"]
    if not records: return False,0,"No evidence chunks captured"
    auditrows=DB.execute("SELECT * FROM audit ORDER BY seq").fetchall(); prev="0"*64
    for row in auditrows:
        rec={k:row[k] for k in ["incident","time","actor","event","detail","prev"]}
        if rec["prev"]!=prev or sha(canon(rec))!=row["hash"]: return False,len(records),"Audit-chain mismatch"
        prev=row["hash"]
    return True,len(records),"Hashes, ECDSA signatures, evidence chain and local audit chain match"
@app.post("/api/incidents/{i}/verify")
def verify_route(i:str,tamper:bool=False):
    with LOCK:
        try: ok,n,message=verify(i,tamper)
        except Exception as exc: ok,n,message=False,0,"Evidence missing, destroyed or authentication failed"
        audit(i,"Demo verifier","TAMPER_COPY_TEST" if tamper else "VERIFY",message); DB.commit()
    return {"valid":ok,"chunks":n,"message":message,"copy_only":tamper}
@app.get("/api/incidents/{i}/export")
def export(i:str):
    with LOCK:
        records=evidence(i)
        if not records: raise HTTPException(400,"No evidence to export")
        ok,_,message=verify(i)
        if not ok: raise HTTPException(409,message)
        audit(i,"Local operator","EXPORT","Demo evidence exported; no responder access")
        DB.commit()
        logs=[dict(r) for r in DB.execute("SELECT * FROM audit ORDER BY seq")]
        out=io.BytesIO()
        with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as z:
            manifest={"incident":i,"simulated":True,"chunks":[],"audit_scope":"whole local demo","timestamp_trust":"local clock only"}
            for m,c in records:
                path=f"chunks/{m['seq']:04d}.json"; z.writestr(path,c); manifest["chunks"].append({**m,"path":path})
            z.writestr("manifest.json",json.dumps(manifest,indent=2)); z.writestr("public_key.pem",PUBLIC); z.writestr("custody_log.json",json.dumps(logs,indent=2)); z.writestr("verify.py",(ROOT/"verify_export.py").read_text()); z.writestr("DRAFT_data_sheet.txt","DEMO ONLY. Incident: "+i+"\nElectronic record description: synthetic sensor snapshots.\nCapture clock: local machine, not trusted timestamp.\nResponsible person and expert review/signing are required for a real certificate. Not legal advice or verified admissibility.")
        return Response(out.getvalue(),media_type="application/zip",headers={"Content-Disposition":f'attachment; filename="{i}-evidence.zip"'})
@app.post("/api/reference")
async def reference(file:UploadFile=File(...),consent:bool=Form(...)):
    if not consent: raise HTTPException(400,"Consent is required")
    raw=await file.read(25*1024*1024+1)
    if len(raw)>25*1024*1024: raise HTTPException(413,"PDF limit is 25 MB")
    if not raw.startswith(b"%PDF-"): raise HTTPException(400,"Only PDF files are accepted")
    try:
        reader=PdfReader(io.BytesIO(raw)); pages=len(reader.pages)
        if not 1<=pages<=200: raise ValueError()
    except Exception: raise HTTPException(400,"Unreadable, locked or oversized PDF (max 200 pages)")
    id=uuid.uuid4().hex; name=Path(file.filename or "photos.pdf").name[:160]
    with LOCK:
        DB.execute("INSERT INTO reference_pdf VALUES(?,?,?,?,?,?)",(id,name,pages,len(raw),utc(),encrypt(MASTER,raw,id.encode()))); audit(None,"User","REFERENCE_UPLOAD",f"Consented reference PDF stored locally ({pages} pages; not used by ML)"); DB.commit()
    return {"id":id,"pages":pages}
@app.get("/api/reference/{i}")
def reference_get(i:str):
    with LOCK:
        r=DB.execute("SELECT * FROM reference_pdf WHERE id=?",(i,)).fetchone()
        if not r: raise HTTPException(404,"PDF not found")
        audit(None,"Local operator","REFERENCE_VIEW","Reference PDF downloaded"); DB.commit()
        raw=decrypt(MASTER,r["cipher"],i.encode())
    return Response(raw,media_type="application/pdf",headers={"Content-Disposition":'attachment; filename="consented-reference.pdf"'})
@app.delete("/api/reference/{i}")
def reference_delete(i:str):
    with LOCK:
        DB.execute("DELETE FROM reference_pdf WHERE id=?",(i,)); audit(None,"User","REFERENCE_REMOVED","Reference PDF removed"); DB.commit()
    return {"ok":True}
if __name__=="__main__":
    import uvicorn
    uvicorn.run(app,host="127.0.0.1",port=8765)
>>>>>>> bf26c1a9c183f3777dd48629ff0ff72077238181
