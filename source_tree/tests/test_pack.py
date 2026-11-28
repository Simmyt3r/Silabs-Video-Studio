import json,tempfile,unittest
from pathlib import Path
from build_tools.pack import pack,install,safe
class PackageTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name); self.src=self.root/'source'; self.src.mkdir(); (self.src/'nested').mkdir(); (self.src/'nested/a.bin').write_bytes(bytes(range(256))*3); (self.src/'empty').touch(); self.bundle=self.root/'bundle'; self.dest=self.root/'installed'
    def tearDown(self):self.tmp.cleanup()
    def test_roundtrip_multi_part(self):
        m=pack(self.src,self.bundle,limit=100);self.assertGreater(len(m['parts']),1);self.assertTrue(all(p['size']<=100 for p in m['parts']));install(self.bundle,self.dest);self.assertEqual((self.dest/'nested/a.bin').read_bytes(),(self.src/'nested/a.bin').read_bytes());self.assertEqual((self.dest/'empty').stat().st_size,0)
    def test_corruption(self):
        m=pack(self.src,self.bundle,limit=100);p=self.bundle/m['parts'][0]['name'];p.write_bytes(b'x'*100);self.assertRaises(OSError,install,self.bundle,self.dest);self.assertFalse(self.dest.exists())
    def test_missing_part(self):
        m=pack(self.src,self.bundle,limit=100);(self.bundle/m['parts'][0]['name']).unlink();self.assertRaises(OSError,install,self.bundle,self.dest);self.assertFalse(self.dest.exists())
    def test_traversal(self):
        pack(self.src,self.bundle,limit=100);p=self.bundle/'manifest.json';m=json.loads(p.read_text());m['files'][0]['path']='../escape';p.write_text(json.dumps(m));self.assertRaises(ValueError,install,self.bundle,self.dest);self.assertFalse(self.dest.exists())
    def test_existing_destination(self):
        pack(self.src,self.bundle);self.dest.mkdir();self.assertRaises(FileExistsError,install,self.bundle,self.dest)
if __name__=='__main__':unittest.main()

