import unittest, app, threading, urllib.request, urllib.error, json, http.cookiejar
class TestAPI(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler); threading.Thread(target=cls.server.serve_forever,daemon=True).start(); cls.url='http://127.0.0.1:'+str(cls.server.server_port)
 @classmethod
 def tearDownClass(cls): cls.server.shutdown(); cls.server.server_close()
 def setUp(self): self.client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
 def call(self,path,method='GET',data=None):
  r=self.client.open(urllib.request.Request(self.url+path,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json'},method=method)); return json.load(r)
 def test_pages(self):
  for page in ['index','destinations','hotels','tour','weather','map','planner','booking','trips','budget','favorites','profile','about']:
   self.assertEqual(self.client.open(self.url+'/'+page+'.html').status,200)
 def test_destinations(self): self.assertGreaterEqual(len(self.call('/api/destinations')),6)
 def test_ai(self): self.assertEqual(self.call('/api/plan','POST',{'city':'Алматы','days':2,'budget':100000,'interest':'тау табиғат'})['kind'],'nature')
 def test_invalid(self):
  with self.assertRaises(urllib.error.HTTPError) as e: self.call('/api/plan','POST',{'city':'Алматы','days':0,'budget':1})
  self.assertEqual(e.exception.code,400)
 def test_crud(self):
  d={'city':'Алматы','days':2,'budget':100000,'interest':'тау','plan':'Тест'}; i=self.call('/api/trips','POST',d)['id']; self.assertEqual(self.call('/api/trips')[0]['id'],i); d['days']=3; self.call('/api/trips/'+str(i),'PUT',d); self.assertEqual(self.call('/api/trips')[0]['days'],3); self.call('/api/trips/'+str(i),'DELETE'); self.assertEqual(self.call('/api/trips'),[])
 def test_favorites(self):
  self.call('/api/favorites','POST',{'city':'Алматы'}); self.assertEqual(self.call('/api/favorites')[0]['city'],'Алматы'); self.call('/api/favorites','DELETE',{'city':'Алматы'}); self.assertEqual(self.call('/api/favorites'),[])
 def test_private_file(self):
  with self.assertRaises(urllib.error.HTTPError): self.client.open(self.url+'/travel.db')
if __name__=='__main__': unittest.main()
