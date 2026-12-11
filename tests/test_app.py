import os,tempfile,unittest
import app
class TestApp(unittest.TestCase):
 def test_flow(self):
  with tempfile.TemporaryDirectory() as d:
   app.DB=os.path.join(d,'test.db'); app.table=None
   c=app.app.test_client(); self.assertEqual(c.get('/').status_code,200)
   self.assertEqual(c.post('/api/reports',json={}).status_code,400)
   r=c.post('/api/reports',json=dict(title='Waste',description='Public bin full',area='Town park',category='Waste')).get_json(); rid=r['id']
   self.assertEqual(c.post(f'/api/reports/{rid}/volunteer').status_code,200)
   self.assertEqual(c.patch(f'/api/reports/{rid}',json={'status':'Resolved'}).status_code,403)
   os.environ['ADMIN_KEY']='test-key'
   self.assertEqual(c.patch(f'/api/reports/{rid}',json={'status':'Resolved'},headers={'X-Admin-Key':'test-key'}).status_code,200)
   self.assertEqual(c.get('/api/reports').get_json()[0]['status'],'Resolved')
if __name__=='__main__': unittest.main()
