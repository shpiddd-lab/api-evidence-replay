import copy
import unittest
import evidence as e

def row():
    r = dict(operation='read_sensor',request={'id':'demo'},response={'value':42},source_ms=100,start_ms=110,end_ms=120)
    r['sha256']=e.digest(r)
    return r
class Tests(unittest.TestCase):
    def test_valid(self): self.assertEqual(e.verify([row()],20),1)
    def test_stale(self):
        with self.assertRaisesRegex(ValueError,'stale'): e.verify([row()],19)
    def test_tamper(self):
        r=row(); r['response']['value']=0
        with self.assertRaisesRegex(ValueError,'checksum'): e.verify([r],20)
    def test_order(self):
        with self.assertRaisesRegex(ValueError,'timeline'): e.verify([row(),row()],20)
    def test_future(self):
        r=row();r['source_ms']=121;r['sha256']=e.digest(r)
        with self.assertRaisesRegex(ValueError,'timeline'): e.verify([r],20)
    def test_replay(self):
        r=e.Replay([row()],20);self.assertEqual(r.call('read_sensor',{'id':'demo'}),{'value':42});r.finish()
    def test_wrong_request(self):
        r=e.Replay([row()],20)
        with self.assertRaisesRegex(ValueError,'unexpected'): r.call('read_sensor',{'id':'wrong'})
        self.assertEqual(r.position,0)
    def test_unused(self):
        with self.assertRaisesRegex(ValueError,'unused'): e.Replay([row()],20).finish()
    def test_exhausted(self):
        r=e.Replay([row()],20);r.call('read_sensor',{'id':'demo'})
        with self.assertRaisesRegex(ValueError,'exhausted'): r.call('read_sensor',{'id':'demo'})
    def test_mutation(self):
        records=[row()];r=e.Replay(records,20);records[0]['response']['value']=0
        self.assertEqual(r.call('read_sensor',{'id':'demo'}),{'value':42})
    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError,'duplicate'): e.parse('{"a":1,"a":2}')
    def test_nonfinite(self):
        with self.assertRaisesRegex(ValueError,'non-finite'): e.parse('NaN')
if __name__=='__main__': unittest.main()
