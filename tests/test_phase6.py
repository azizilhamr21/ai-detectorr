import sys
import tempfile
import unittest
from pathlib import Path
from io import BytesIO
from unittest.mock import patch
import torch
from PIL import Image
from local_client import local_client
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from app import main
from app.detector import Detector
from ml.baseline import LightweightCNN, ARCH, LABELS

class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name); self.path=root/'best.pt'
        self.state={'architecture':ARCH,'labels':LABELS,'smoke':False,'input':{'size':32,'color':'RGB','layout':'CHW','range':[0,1]},'best_epoch':4,'model_state':LightweightCNN().state_dict()}
        torch.save(self.state,self.path)
        self.det=Detector(self.path,'cpu'); self.client=local_client(self, main.app)
        for name,value in [('detector',self.det),('HISTORY_DB',root/'history.db')]:
            p=patch.object(main,name,value); p.start(); self.addCleanup(p.stop)
        b=BytesIO(); Image.new('RGB',(32,32)).save(b,format='PNG'); self.data=b.getvalue()
    def upload(self,data=None):
        return self.client.post('/api/predict',files={'file':('test.png',self.data if data is None else data,'image/png')})
    def test_prediction_history(self):
        r=self.upload(); self.assertEqual(r.status_code,200,r.text); d=r.json(); self.assertAlmostEqual(sum(d['detection']['scores'].values()),1,places=5); self.assertFalse(d['image_stored']); self.assertEqual(self.client.get('/api/history').json()['items'][0]['id'],d['id']); self.assertEqual(self.client.get('/api/health').json()['model'],'loaded')
    def test_invalid_image(self):
        self.assertEqual(self.upload(b'bad').status_code,415); self.assertIsNone(self.det.model)
    def test_missing_model(self):
        self.path.unlink(); self.assertEqual(self.upload().status_code,503)
    def test_smoke_rejected(self):
        self.state['smoke']=True; torch.save(self.state,self.path); self.assertEqual(self.upload().status_code,503)
    def test_body_limit(self):
        self.assertEqual(self.client.post('/api/predict',content=b'x'*(main.MAX_REQUEST_BYTES+1)).status_code,413)
    def test_auto_cpu(self):
        with patch('torch.cuda.is_available',return_value=False):
            self.assertEqual(Detector(self.path,'auto').predict(self.data)['device'],'cpu')
    def test_retention(self):
        with main.history_connection() as db:
            db.executemany("INSERT INTO account_history VALUES (?,?,?,?)",
                           [(str(i), "alice", str(1000+i), "{}") for i in range(100)])
            db.execute("INSERT INTO account_history VALUES ('other','bob','0000','{}')")
        self.assertEqual(self.upload().status_code, 200)
        with main.history_connection() as db:
            ids = {r[0] for r in db.execute("SELECT id FROM account_history")}
            self.assertEqual(len(ids), 101)
            self.assertIn("other", ids)
            self.assertNotIn("0", ids)
