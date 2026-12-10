import sqlite3, json, os, re, secrets
from http.cookies import SimpleCookie
from contextlib import closing
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse
from pathlib import Path
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
CAT=[('Алматы','Қазақстан','Тау, табиғат және қала',18000,'🏔️'),('Астана','Қазақстан','Сәулет және мәдениет',20000,'🏙️'),('Ыстамбұл','Түркия','Тарих және теңіз',35000,'🕌'),('Дубай','БАӘ','Заманауи қала және жағажай',55000,'🌇'),('Париж','Франция','Өнер және романтика',65000,'🗼'),('Бали','Индонезия','Тропикалық табиғат',40000,'🌴')]
# Naive Bayes text classifier, trained on labeled examples; no external API needed.
TRAIN={'nature':['тау табиғат орман көл жаяу','табиғат серуен парк жасыл','mountain nature hiking','горы природа озеро'],'culture':['тарих музей өнер мәдениет','сәулет тарихи ескерткіш','museum art history','музей история культура'],'relax':['теңіз жағажай демалыс тыныш','спа жағалау бассейн','beach relax sea','море пляж отдых'],'city':['қала сауда мейрамхана түнгі','қала шопинг кафе','city shopping food','город покупки кафе']}
def classify(s):
 from collections import Counter
 import math
 words=re.findall(r'\w+',s.lower()); counts={k:Counter(re.findall(r'\w+',' '.join(v))) for k,v in TRAIN.items()}; vocab=set().union(*(set(c) for c in counts.values())); scores={k:sum(math.log((c[w]+1)/(sum(c.values())+len(vocab))) for w in words if w in vocab) for k,c in counts.items()}; return max(scores,key=scores.get) if any(w in vocab for w in words) else 'general'
def db():
 c=sqlite3.connect(ROOT/'travel.db'); c.row_factory=sqlite3.Row; c.execute('CREATE TABLE IF NOT EXISTS trips(id INTEGER PRIMARY KEY, city TEXT NOT NULL, days INTEGER NOT NULL CHECK(days BETWEEN 1 AND 30), budget INTEGER NOT NULL CHECK(budget>0), interest TEXT, plan TEXT)'); c.execute('CREATE TABLE IF NOT EXISTS favorites(city TEXT PRIMARY KEY)'); return c
with db() as c:
 c.execute('CREATE TABLE IF NOT EXISTS personal_trips(id INTEGER PRIMARY KEY, owner TEXT NOT NULL, city TEXT NOT NULL, days INTEGER NOT NULL CHECK(days BETWEEN 1 AND 30), budget INTEGER NOT NULL CHECK(budget>0), interest TEXT, plan TEXT)')
 c.execute('CREATE TABLE IF NOT EXISTS personal_favorites(owner TEXT NOT NULL, city TEXT NOT NULL, PRIMARY KEY(owner,city))')
class Handler(SimpleHTTPRequestHandler):
 def session(self):
  if not hasattr(self, '_sid'):
   cookie=SimpleCookie(); cookie.load(self.headers.get('Cookie','')); item=cookie.get('travel_session'); value=item.value if item else ''; self._new_sid=not bool(re.fullmatch(r'[a-f0-9]{48}',value)); self._sid=secrets.token_hex(24) if self._new_sid else value
  return self._sid
 def end_headers(self):
  if getattr(self,'_new_sid',False): self.send_header('Set-Cookie','travel_session='+self._sid+'; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000'+('; Secure' if os.getenv('RENDER') else ''))
  self.send_header('Cache-Control','no-store'); super().end_headers()
 def do_HEAD(self):
  p=urlparse(self.path).path
  if p!='/' and not re.fullmatch(r'/[a-z]+\.(html|js|css)',p): self.send_error(404); return
  super().do_HEAD()
 def sendj(self,x,status=200):
  b=json.dumps(x,ensure_ascii=False).encode(); self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
 def do_GET(self):
  p=urlparse(self.path).path
  self.session()
  if p=='/api/trips' or p=='/api/favorites':
   with db() as c: self.sendj([dict(r) for r in c.execute('SELECT '+('id,city,days,budget,interest,plan FROM personal_trips' if p.endswith('trips') else 'city FROM personal_favorites')+' WHERE owner=?',(self.session(),))]); return
  if p=='/api/destinations': self.sendj(CAT); return
  if p=='/': self.path='/index.html'
  elif not re.fullmatch(r'/[a-z]+\.(html|js|css)',p): self.send_error(404); return
  super().do_GET()
 def mutate(self):
  p=urlparse(self.path).path
  self.session()
  try:
   d=json.loads(self.rfile.read(int(self.headers.get('Content-Length',0))) or b'{}')
   if p=='/api/plan':
    city=str(d['city']); days=int(d['days']); budget=int(d['budget']); interest=str(d.get('interest','')); assert city.strip() and 1<=days<=30 and budget>0
    kind=classify(interest); activities={'nature':['Табиғат саябағын зерттеу','Көрініс алаңында серуен','Жаяу экскурсия'],'culture':['Музейге бару','Тарихи орталықпен танысу','Жергілікті өнер көрмесі'],'relax':['Тыныш демалыс','Спа немесе саябақ','Жергілікті дәмдер'],'city':['Қала орталығында серуен','Кафелер мен дүкендер','Қалалық экскурсия'],'general':['Қала орталығымен танысу','Мәдени орындар','Еркін серуен']}; rate=next((r[3] for r in CAT if r[0]==city),25000); self.sendj({'kind':kind,'estimate':rate*days,'plan':'\n'.join(f'{i+1}-күн: {city} — {activities[kind][i%3]}' for i in range(days)),'warning':'Бюджет болжамнан төмен' if budget<rate*days else 'Бюджет болжамға сәйкес'}); return
   with db() as c:
    if p=='/api/trips' and self.command=='POST':
     cur=c.execute('INSERT INTO personal_trips(owner,city,days,budget,interest,plan) VALUES(?,?,?,?,?,?)',(self.session(),d['city'],int(d['days']),int(d['budget']),d.get('interest',''),d.get('plan',''))); result={'id':cur.lastrowid}
    elif re.fullmatch(r'/api/trips/\d+',p):
     id=int(p.split('/')[-1]); result={'ok':True}
     if self.command=='DELETE': c.execute('DELETE FROM personal_trips WHERE id=? AND owner=?',(id,self.session()))
     elif self.command=='PUT': c.execute('UPDATE personal_trips SET city=?,days=?,budget=?,interest=?,plan=? WHERE id=? AND owner=?',(d['city'],int(d['days']),int(d['budget']),d.get('interest',''),d.get('plan',''),id,self.session()))
     else: raise ValueError()
    elif p=='/api/favorites':
     city=d['city']; c.execute('DELETE FROM personal_favorites WHERE owner=? AND city=?' if self.command=='DELETE' else 'INSERT OR IGNORE INTO personal_favorites VALUES(?,?)',(self.session(),city)); result={'ok':True}
    else: self.sendj({'error':'Not found'},404); return
   self.sendj(result)
  except Exception: self.sendj({'error':'Деректерді дұрыс толтырыңыз'},400)
 do_POST=do_PUT=do_DELETE=mutate
if __name__=='__main__':
 import webbrowser, threading
 server=ThreadingHTTPServer(('127.0.0.1',8000),Handler)
 print('TravelAI: http://localhost:8000',flush=True)
 threading.Timer(0.5,lambda:webbrowser.open('http://localhost:8000')).start()
 server.serve_forever()
