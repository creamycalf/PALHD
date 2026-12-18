"""Local deterministic checks. No game manifests or reference images are changed."""
import copy
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image

import ext_import as ext
import hero_book as book
import layer_check as layers
import palette_check as palette


class Tools(unittest.TestCase):
    def test_palette(self):
        self.assertTrue(np.allclose(palette.lab([255,0,0]),[53.24,80.09,67.20],atol=.02))
        white=Image.new('RGB',(12,6),'white')
        boxes={'木作':[[0,0,3,3],[4,0,3,3]]}
        card=dict(regions=boxes,samples=palette.sample(white,boxes),size=[12,6])
        self.assertTrue(palette.compare(white,card)['passed'])
        white.paste('black',(4,0,7,3))
        self.assertFalse(palette.compare(white,card)['passed'])
        self.assertRaises(ValueError,palette.sample,white,{'墙':[[0,0,13,1]]})
        self.assertRaises(ValueError,palette.sample,Image.new('RGBA',(12,6)),boxes)
        self.assertRaises(ValueError,palette.compare,white,card,float('nan'))

    def test_layers(self):
        base=Image.new('RGB',(6,6),'black')
        fg=Image.new('RGBA',base.size)
        fg.putpixel((0,0),(255,0,0,255))
        final=Image.alpha_composite(base.convert('RGBA'),fg)
        dyn=Image.new('RGB',base.size)
        glow=Image.new('L',base.size)
        mask=glow.copy()
        mask.putpixel((5,5),255)
        def check():
            return layers.inspect(base,fg,final,glow,dyn,mask)
        self.assertTrue(check()['passed'])
        dyn.putpixel((0,0),(1,255,0))
        self.assertEqual(check()['unknownColors'],1)
        dyn.putpixel((0,0),(0,255,0))
        self.assertTrue(check()['passed'])
        glow.putpixel((5,5),1)
        self.assertEqual(check()['protectedPixelsCovered'],1)
        glow.putpixel((5,5),0)
        dyn.putpixel((5,5),(0,0,255))
        self.assertEqual(check()['protectedPixelsCovered'],1)
        final.putpixel((0,0),(255,255,255,255))
        self.assertEqual(check()['compositeErrors'],1)
        self.assertRaises(ValueError,layers.inspect,base,fg,final,glow,dyn,mask.resize((2,2)))

    def test_map(self):
        row=dict(id='ext-map1-0_0',map=1,active=False)
        report=dict(map=1,segments=[row],check=dict(verdict='pass'))
        manifest=dict(segments=[dict(map=1,id='old',active=True),dict(map=2,id='foreign',active=True)])
        self.assertRaises(ValueError,ext.update_map,report,manifest,True,True)
        ext.update_map(report,manifest)
        ext.update_map(report,manifest)
        self.assertEqual([r['active'] for r in manifest['segments']],[True,True,False])
        self.assertRaises(ValueError,ext.update_map,report,manifest,True,False)
        ext.update_map(report,manifest,True,True)
        self.assertEqual([r['active'] for r in manifest['segments']],[False,True,True])
        before=copy.deepcopy(manifest)
        for verdict in ('fail','unknown','warn'):
            report['check']['verdict']=verdict
            self.assertRaises(ValueError,ext.update_map,report,manifest,True,True)
        report['check']['verdict']='pass'
        report['segments']*=65
        self.assertRaises(ValueError,ext.update_map,report,manifest,True,True)
        self.assertEqual(before,manifest)

    def test_npc(self):
        q=[dict(target=dict(mgo=n),category='npc-plain') for n in (100,129,443)]
        ext.allow_npc(443,q,{},True)
        for n in (2,3,100,129):
            self.assertRaises(ValueError,ext.allow_npc,n,q,{},True)
        self.assertRaises(ValueError,ext.allow_npc,443,q,{'mgo:443:5':{}},True)
        self.assertRaises(ValueError,ext.allow_npc,443,q,{},False)

    def test_lock(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
            p=Path(d)
            manifest=p/'manifest.json'
            ext.write(manifest,b'{}')
            with patch.object(ext,'LOCK',p/'lock'),patch.object(ext,'EXT',p):
                with ext.locked(manifest,'test') as m:
                    self.assertRaises(FileExistsError,ext.locked(manifest,'second').__enter__)
                    m['version']=1
                self.assertEqual(json.loads(manifest.read_bytes()),dict(version=1))
                with self.assertRaises(ValueError):
                    with ext.locked(manifest,'test') as m:
                        m['version']=2
                        raise ValueError('abort')
                self.assertEqual(json.loads(manifest.read_bytes()),dict(version=1))
                self.assertFalse(ext.LOCK.exists())

    def test_incomplete(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
            with zipfile.ZipFile(io.BytesIO(),'w') as z:
                z.writestr('hd2d_pack/map/0001/../skip.txt','skip')
                self.assertRaises(ValueError,ext.unpack,z,1,Path(d)/'map')
                self.assertFalse((Path(d)/'skip.txt').exists())

    def test_alpha(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
            with zipfile.ZipFile(io.BytesIO(),'w') as z:
                prefix='hd2d_pack/map/0225/'
                for name,mode,size,value,kind in [
                        ('1_2.avif','RGB',512,'red','AVIF'),('1_2.a.png','L',512,87,'PNG'),
                        ('g/1_2.webp','RGBA',128,'white','WEBP')]:
                    buf=io.BytesIO()
                    Image.new(mode,(size,size),value).save(buf,kind)
                    z.writestr(prefix+name,buf.getvalue())
                z.writestr(prefix+'lights.txt','test')
                files,tiles=ext.unpack(z,225,Path(d))
                self.assertEqual(tiles,['1_2'])
                self.assertEqual(ext.position('1_2',dict(axis='xy',offset=(0,0))),(128,256))
                with Image.open(Path(d)/'1_2.png') as im:
                    self.assertEqual(im.getchannel('A').getextrema(),(87,87))
                self.assertIn('1_2.a.png',files)

    def test_sources(self):
        people,q=book.sources()
        self.assertEqual(people[235],'赵灵儿')
        self.assertEqual(people[529],'李逍遥')
        for n in (528,569):
            self.assertEqual(people[n],'赵灵儿')
        for n in (429,430,527,576):
            self.assertNotIn(n,people)
        self.assertEqual({n for n,name in people.items() if name=='待核'},book.PENDING)
        expected=book.read(book.INV/'hero-51-status-2026-12-07.json')['rows']
        # The original list included 429, used for multiple corpses in scene 110.
        self.assertEqual({r['mgo'] for r in expected}-set(people),{429})
        use,dialogue=book.evidence(q)
        self.assertIn('端去给楼上的客官',''.join(book.lines_for(use[208],dialogue)))
        self.assertIn('对象3425',''.join(book.lines_for(use[529],dialogue)))
        self.assertEqual(book.label(208,15),'收酒入怀')


if __name__=='__main__':
    unittest.main()
