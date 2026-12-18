import io, os, sys, tempfile, time, unittest, zipfile, subprocess
from pathlib import Path
from pypdf import PdfWriter
from fastapi.testclient import TestClient
temp=tempfile.TemporaryDirectory()
os.environ["MOUNA_HOME"]=temp.name
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app
class Acceptance(unittest.TestCase):
 def test_full_demo(self):
  with TestClient(app.app) as c:
   def post(path,data=None):
    r=c.post("/api"+path,json=data)
    self.assertEqual(r.status_code,200,r.text);return r.json()
   def state():return c.get("/api/state").json()
   def incident(i):return next(r for r in state()["incidents"] if r["id"]==i)
   post("/config",{"capture_consent":True,"auto_ack":True})
   post("/pins",{"cancel":"1357","duress":"2468"})
   s=post("/score",{"scenario":"walking"});self.assertFalse(s["eligible"])
   s=post("/trigger",{"trigger":"sensor","scenario":"walking","event_key":"weak"}); self.assertIsNone(s["id"])
   started=time.monotonic();i=post("/trigger",{"trigger":"card","event_key":"case1"})["id"];self.assertLess(time.monotonic()-started,5)
   self.assertEqual(incident(i)["status"],"DISPATCHED")
   self.assertEqual(c.post("/api/incidents/"+i+"/action",json={"status":"REACHED","actor":"Demo"}).status_code,409)
   time.sleep(6.5);self.assertEqual(incident(i)["status"],"RESPONDING")
   post("/incidents/"+i+"/action",{"status":"REACHED","actor":"Demo responder"})
   post("/incidents/"+i+"/action",{"status":"RESOLVED","actor":"Demo responder"})
   self.assertTrue(post("/incidents/"+i+"/verify")["valid"])
   self.assertFalse(post("/incidents/"+i+"/verify?tamper=true")["valid"])
   self.assertTrue(post("/incidents/"+i+"/verify")["valid"])
   exp=c.get("/api/incidents/"+i+"/export");self.assertEqual(exp.status_code,200)
   with tempfile.TemporaryDirectory() as d:
    zipfile.ZipFile(io.BytesIO(exp.content)).extractall(d)
    run=subprocess.run([sys.executable,str(Path(d)/"verify.py")],capture_output=True,text=True);self.assertEqual(run.returncode,0,run.stdout+run.stderr)
    f=next((Path(d)/"chunks").glob("*.json"));f.write_bytes(f.read_bytes()+b"!")
    run=subprocess.run([sys.executable,str(Path(d)/"verify.py")],capture_output=True,text=True);self.assertNotEqual(run.returncode,0)
   post("/config",{"internet":False})
   j=post("/trigger",{"trigger":"card","event_key":"offline"})["id"];self.assertIn("LoRa",incident(j)["path"])
   post("/config",{"internet":True})
   again=post("/trigger",{"trigger":"card","event_key":"offline"});self.assertTrue(again["deduplicated"]);self.assertEqual(again["id"],j)
   post("/incidents/"+j+"/cancel",{"pin":"1357"});self.assertEqual(incident(j)["status"],"CANCELLED")
   k=post("/trigger",{"trigger":"gesture","event_key":"duress"})["id"];post("/incidents/"+k+"/cancel",{"pin":"2468"})
   self.assertFalse(any(r["id"]==k for r in state()["incidents"]));self.assertNotEqual(app.get_inc(k)["status"],"CANCELLED")
   eligible=next((n for n in app.METRICS["presets"] if post("/score",{"scenario":n})["eligible"]),None);self.assertIsNotNone(eligible)
   ai=post("/trigger",{"trigger":"sensor","scenario":eligible,"event_key":"ai"})["id"];self.assertEqual(incident(ai)["status"],"DETECTED")
   post("/incidents/"+ai+"/cancel",{"pin":"1357"});self.assertEqual(incident(ai)["status"],"CANCELLED")
   writer=PdfWriter();writer.add_blank_page(width=100,height=100);pdf=io.BytesIO();writer.write(pdf)
   r=c.post("/api/reference",files={"file":("test.pdf",pdf.getvalue(),"application/pdf")},data={"consent":"false"});self.assertEqual(r.status_code,400)
   r=c.post("/api/reference",files={"file":("test.pdf",pdf.getvalue(),"application/pdf")},data={"consent":"true"});self.assertEqual(r.status_code,200,r.text);ref=r.json()["id"];self.assertEqual(c.get("/api/reference/"+ref).content,pdf.getvalue());self.assertEqual(c.delete("/api/reference/"+ref).status_code,200);self.assertEqual(c.get("/api/reference/"+ref).status_code,404)
   print("PASS: online alert, legal transitions, responder confirmation, cryptographic verification, tampered copy, offline LoRa simulation, dedupe, normal+duress PIN, AI countdown, consented PDF upload.")
if __name__=="__main__":unittest.main(verbosity=2)
