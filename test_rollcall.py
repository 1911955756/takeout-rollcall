from rollcall import check
import tempfile,zipfile,unittest
from pathlib import Path

class Checks(unittest.TestCase):
    def test_cases(self):
        name="takeout-20260607T000000Z-00"
        a,b,c=[name+str(i)+".zip" for i in (1,2,3)]
        for files,n,code in [([a,b,c],3,0),([a,c],3,1),([a,b],3,1),([a,b],None,2),([a,a[:-4]+" (1).zip"],1,1),([a,b.replace('0607','0608')],2,1),([a,b+'.crdownload'],2,1),(['takeout-export.zip'],1,1),([],1,1),([a,'cut'],2,1),([a,'flip'],2,1),([a,'other'],2,1),([a,b],1,1)]:
            with self.subTest(files=files,n=n),tempfile.TemporaryDirectory() as d:
                for f in files:
                    p=Path(d)/(f if f.startswith('takeout') else b)
                    with zipfile.ZipFile(p,'w') as z:
                        z.writestr('Takeout/demo.txt' if f!='other' else 'other','payload')
                    if f=='cut': p.write_bytes(p.read_bytes()[:-12])
                    if f=='flip': p.write_bytes(p.read_bytes().replace(b'payload',b'PayLoad'))
                snapshot=lambda:{x.name:x.read_bytes() for x in Path(d).iterdir()}
                before=snapshot()
                self.assertEqual(check(d,n,lambda _:None),code)
                self.assertEqual(snapshot(),before)
