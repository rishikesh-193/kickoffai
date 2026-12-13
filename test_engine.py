import unittest
from api.index import process
class Engine(unittest.TestCase):
 def test_workflow(self):
  s={'runs':{},'events':{},'logs':[]}; b={'eventId':'1','name':'Demo','category':'automation','requirements':'test','deliverables':'prototype','start':'2026-12-14','deadline':'2026-12-28','approved':True};p={'brief':b,'mode':'transient'};rid=process(s,'submit',p);self.assertEqual(process(s,'submit',p),rid)
  with self.assertRaises(ValueError):process(s,'execute',{'id':rid})
  process(s,'approve',{'id':rid});process(s,'execute',{'id':rid});self.assertEqual(s['runs'][rid]['status'],'Completed');self.assertEqual(len(s['runs'][rid]['attempts']),len(s['runs'][rid]['tasks'])+2)
  b['name']='';b['eventId']='2';self.assertIsNone(process(s,'submit',p))
 def test_recovery(self):
  s={'runs':{},'events':{},'logs':[]};b={'eventId':'2','name':'Demo','category':'general','requirements':'test','deliverables':'prototype','start':'2026-12-14','deadline':'2026-12-28','approved':True};rid=process(s,'submit',{'brief':b,'mode':'partial'});process(s,'approve',{'id':rid});process(s,'execute',{'id':rid});self.assertEqual(s['runs'][rid]['status'],'Partial failure');process(s,'recover',{'id':rid});r=s['runs'][rid];self.assertEqual(r['status'],'Completed');self.assertEqual(len(r['outputs']),len(r['tasks']))
if __name__=='__main__':unittest.main()
