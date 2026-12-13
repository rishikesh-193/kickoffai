from http.server import BaseHTTPRequestHandler
import json, hashlib, hmac, os, time, datetime, secrets
SECRET=os.environ.get('WORKFLOW_SECRET','local-development-only')
def stamp(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def log(s,event,**details): s['logs'].append({'time':stamp(),'event':event,**details})
def digest(x): return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def sign(s): return hmac.new(SECRET.encode(),digest(s).encode(),hashlib.sha256).hexdigest()
TEMPLATES={'software':['Design architecture','Implement backend','Implement frontend'],'website':['Design user experience','Build website','Verify accessibility'],'automation':['Map workflow','Implement trigger and validation','Configure mock connector','Test failure recovery'],'analytics':['Validate data sources','Clean data','Analyze data'],'marketing':['Research audience','Plan campaign','Create assets'],'general':['Plan resources','Implement deliverables']}
def process(s,action,p):
 if action=='submit':
  b=p.get('brief',{}); eid=str(b.get('eventId','')).strip(); fingerprint=digest(b)
  if eid in s['events']:
   old=s['events'][eid]; log(s,'Duplicate received' if old['hash']==fingerprint else 'Event ID conflict',eventId=eid); return old['id'] if old['hash']==fingerprint else None
  log(s,'Event received',eventId=eid)
  try:
   assert eid and all(isinstance(b.get(k),str) and b[k].strip() for k in ['name','requirements','deliverables','start','deadline'])
   assert b.get('category') in TEMPLATES
   days=(datetime.date.fromisoformat(b['deadline'])-datetime.date.fromisoformat(b['start'])).days+1; assert days>0
  except (AssertionError,ValueError,TypeError): log(s,'Validation rejected'); return None
  if b.get('approved') is not True: log(s,'Source brief not approved'); return None
  rid=secrets.token_hex(6); titles=['Review requirements','Confirm scope and acceptance criteria','Assign responsibilities']+TEMPLATES[b['category']]+['Quality assurance','Prepare documentation','Final review and handover']; tasks=[]
  for i,title in enumerate(titles): tasks.append({'id':f'T{i+1:02}','title':title,'depends':[f'T{i:02}'] if i else [],'owner':'Project lead' if i<3 else 'Delivery team','priority':'High' if i<3 else 'Normal','reason':f'Standard {b["category"]} kickoff rule {i+1}','effort':1,'status':'Pending'})
  risks=[]
  if days<len(tasks): risks.append(f'Estimated sequential effort {len(tasks)} days exceeds available {days} days.')
  if not b.get('team'): risks.append('Team roles not specified.')
  r={'id':rid,'brief':dict(b),'tasks':tasks,'status':'Awaiting approval','risks':risks,'score':max(0,100-25*(days<len(tasks))-20*(not b.get('team'))),'attempts':[],'outputs':[],'mode':p.get('mode','normal')}; s['runs'][rid]=r;s['events'][eid]={'hash':fingerprint,'id':rid};log(s,'Plan generated',run=rid,tasks=len(tasks));return rid
 rid=p.get('id'); r=s['runs'].get(rid)
 if not r: raise ValueError('Unknown run')
 if action in ('approve','reject'):
  if r['status']!='Awaiting approval': raise ValueError('Plan is not awaiting approval')
  r['status']='Approved' if action=='approve' else 'Rejected';log(s,r['status'],run=rid);return rid
 if action in ('execute','recover'):
  if r['status'] not in ('Approved','Partial failure','Failed') or (action=='execute' and r['status']!='Approved'): raise ValueError('Explicit approval required or use recovery')
  for t in r['tasks']:
   if t['status']=='Created': continue
   if any(next(x for x in r['tasks'] if x['id']==d)['status']!='Created' for d in t['depends']): continue
   for attempt in range(1,4):
    fail=action!='recover' and ((r['mode']=='transient' and attempt<3 and t==r['tasks'][0]) or (r['mode']=='permanent' and t==r['tasks'][0]) or (r['mode']=='partial' and t==r['tasks'][3]))
    entry={'task':t['id'],'attempt':attempt,'result':'Transient failure' if fail else 'Created','time':stamp()};r['attempts'].append(entry);log(s,'Mock connector attempt',run=rid,**{k:v for k,v in entry.items() if k!='time'})
    if not fail:
     t['status']='Created';r['outputs'].append({'id':f'MOCK-{rid}-{t["id"]}','task':t['id'],'simulated':True});break
   else: t['status']='Failed'
  count=len(r['outputs']);r['status']='Completed' if count==len(r['tasks']) else 'Partial failure' if count else 'Failed';log(s,r['status'],run=rid);return rid
 raise ValueError('Unknown action')
class handler(BaseHTTPRequestHandler):
 def do_POST(self):
  try:
   if int(self.headers.get('Content-Length',0))>1000000: raise ValueError('Payload too large')
   q=json.loads(self.rfile.read(int(self.headers.get('Content-Length',0))));s=q.get('state')
   if s is None: s={'runs':{},'events':{},'logs':[]}
   elif not hmac.compare_digest(sign(s),str(q.get('signature',''))): raise ValueError('Invalid session signature')
   rid=process(s,q['action'],q.get('payload',{}));out={'state':s,'signature':sign(s),'selected':rid};code=200
  except Exception as e: out={'error':str(e) if isinstance(e,ValueError) else 'Invalid request'};code=400
  self.send_response(code);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(json.dumps(out).encode())
