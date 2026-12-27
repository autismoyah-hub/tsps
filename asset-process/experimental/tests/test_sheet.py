"""Small original fixtures for the standing study. No installed cache needed."""
from contextlib import redirect_stdout
import csv
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
import numpy as np

import sys
HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent / 'kit')]
import run
from osrskit import sheet
from study import brief as study, compare, drawing
from study.source import inspect, reference
from study.materials import PaintedSurface, _rgba


def cli(argv):
    try:
        return run.main(['sheet', *argv]) or 0
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc
from osrskit.model import Model


def save_body(folder, n=1, flat=False, hidden=False):
    folder.mkdir(exist_ok=True)
    v = [[x, y, z] for y in (0, -120) for x, z in ((-20,-15), (20,-15), (20,15), (-20,15))]
    f = []
    for a,b,c,d in ((0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(0,3,2,1),(4,5,6,7)):
        f.extend([[a,b,c], [a,c,d]])
    f *= n
    m = Model.new(v, f, [5402, 5330]*6*n, [0]*8,
                  flat=[int(flat)]*len(f), alpha=[255 if hidden else 0]+[0]*(len(f)-1))
    m.save(folder/'model.bin')
    d = dict(models=['model.bin'], kind='creature', size=2, ambient=20, contrast=20,
             name='Do not reveal', clips={})
    (folder/'asset.json').write_text(json.dumps(d), encoding='utf8')
    return folder/'model.bin'


class SheetBrief(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.artist = self.tmp / 'artist-private'
        self.model = save_body(self.artist)
        self.packet = self.tmp/'maker'
        self.log = StringIO()
        capture = redirect_stdout(self.log)
        capture.__enter__()
        self.addCleanup(capture.__exit__, None, None, None)

    def test_six_views_recover_scale_and_disclose_no_source(self):
        self.assertEqual(cli(['brief', str(self.artist), str(self.packet),
                                     '--size', '3', '--high', '240', '--full']), 0)
        self.assertEqual({p.name for p in self.packet.iterdir()},
                         {'BRIEF.md','sheet.png','above.png','views.json','landmarks.csv'})
        for path in self.packet.iterdir():
            self.assertNotIn(b'artist-private', path.read_bytes())
            self.assertNotIn(b'Do not reveal', path.read_bytes())
        with (self.packet/'landmarks.csv').open(encoding='utf8') as f:
            headings,*rows = list(csv.reader(f))
            self.assertEqual(headings, list(study.HEADINGS))
            self.assertTrue(all(r[0] and not any(r[1:]) for r in rows))
        info = json.loads((self.packet/'views.json').read_text())
        self.assertEqual(info['height'], 240)
        self.assertEqual(info['size'], 3)
        self.assertEqual(info['sheet.png'], [[0,0],[90,0],[180,0],[35,0]])
        self.assertEqual(info['above.png'], [[35,40],[145,30]])
        with Image.open(self.packet/'above.png') as im:
            self.assertEqual(im.size, (1500,700))
            self.assertEqual(im.getpixel((750,340)), (96,100,108))
        with Image.open(self.packet/'sheet.png') as im:
            self.assertEqual(im.size, (4*info['cell_width'],760))
            rgb = np.asarray(im).astype(float)
            mask = np.abs(rgb-np.array(info['ground'])).max(axis=2) > 15
            for cell in np.hsplit(mask, 4):
                y = np.nonzero(cell)[0]
                self.assertAlmostEqual(np.ptp(y)+1, 240*info['pixels_per_unit'], delta=3)
        self.model.unlink()
        views = sheet.read(self.packet/'sheet.png', 4, 240, turns=[0,90,180,35])
        self.assertEqual([x.name for x in views], ['front','side','back','at35'])

    def test_existing_work_is_preserved(self):
        self.packet.mkdir()
        keep = self.packet/'notes.md'
        keep.write_text('mine')
        with self.assertRaises(FileExistsError):
            study.brief(self.model,self.packet)
        self.assertEqual(list(self.packet.iterdir()), [keep])
        for command in ('refs', 'candidates'):
            with self.assertRaises(SystemExit):
                cli([command, str(keep), '1' if command == 'refs' else str(self.model)])
        self.assertEqual(keep.read_text(), 'mine')

    def test_sheet_only_uses_same_drawings_and_withholds_extra_inputs(self):
        detailed = self.tmp/'detailed'
        args = ['--size','4','--high','420','--turn','-30']
        cli(['brief',str(self.artist),str(detailed),*args,'--full'])
        self.assertEqual(cli(['brief',str(self.artist),str(self.packet),*args,'--sheet-only']),0)
        self.assertEqual({p.name for p in self.packet.iterdir()}, {'BRIEF.md','sheet.png','above.png'})
        for name in ('sheet.png', 'above.png'):
            self.assertEqual((self.packet/name).read_bytes(), (detailed/name).read_bytes())
        brief = (self.packet/'BRIEF.md').read_text(encoding='utf8')
        for phrase in ('--high 420','size 4','ambient 20','contrast 20','45 minutes','--tilt 40'):
            self.assertIn(phrase, brief)
        for name in ('artist-private','landmarks.csv','views.json','from-detailed','Do not reveal'):
            self.assertNotIn(name, brief)
        self.assertLess(brief.index('craft/sheet.md'), brief.index('craft/creature.md'))

    def test_dark_painted_shortlist_uses_the_original_exposure_limit(self):
        light = []
        def source(*args):
            v, f, _ = sheet.body_of(self.model)
            ink = PaintedSurface(np.ones((len(f),3,3))*25)
            light.append(ink)
            return (v,f,ink),120
        with patch.object(study,'reference',side_effect=source):
            study.candidates(['dark.glb'],self.tmp/'choose.png')
            study.brief('dark.glb', self.packet, height=120, sheet_only=False)
        self.assertEqual([p.gain for p in light], [2.2,1.8])
        self.assertEqual(json.loads((self.packet/'views.json').read_text())['gain'],1.8)
        bright = PaintedSurface(np.full((1,3,3),200))
        self.assertEqual(bright.selection_gain,1)
        medium = PaintedSurface(np.full((1,3,3),100))
        self.assertAlmostEqual(medium.selection_gain,1.15)

    def test_candidates_have_two_views_and_no_loading_by_number(self):
        dst = self.tmp/'choices.png'
        self.assertEqual(cli(['candidates',str(dst),str(self.artist),str(self.model)]),0)
        with Image.open(dst) as image:
            self.assertEqual(image.size, (928,254))
            cells = np.asarray(image)
            for offset in (0,464):
                for x in (offset,offset+228):
                    self.assertGreater(cells[22:250,x:x+228].std(),10)
        for src in ['1234', 1234]:
            with self.assertRaisesRegex(ValueError, 'original'):
                reference(src)
        for value in [0, -1, float('nan'), float('inf')]:
            with self.assertRaises(ValueError):
                reference(self.model, height=value)
        with self.assertRaises(ValueError):
            study.brief(self.model,self.packet,size=0)
        self.assertFalse(self.packet.exists())

    def test_static_spec_rejects_rig_motion_bad_light_and_flat_faces(self):
        save_body(self.artist,n=120,flat=True,hidden=True)
        manifest = self.artist/'asset.json'
        data = json.loads(manifest.read_text())
        data.update(ambient=23,clips={'idle':'clips/idle'})
        manifest.write_text(json.dumps(data))
        stats = inspect(self.artist)
        self.assertEqual(stats['triangles'],1439)
        self.assertEqual(stats['vertex_groups'],1)
        self.assertFalse(stats['weighted'])
        self.assertGreater(stats['flat'],0)
        self.assertEqual(len(stats['issues']),3)
        self.assertEqual(cli(['inspect',str(self.artist)]),1)
        save_body(self.artist,n=120)
        self.assertEqual(cli(['inspect',str(self.artist)]),0)
        save_body(self.artist)
        self.assertTrue(inspect(self.artist)['issues'])

    def test_uv_stripe_inside_a_single_face_and_corner_tint(self):
        texels = np.full((8,8,3), 255, dtype=np.uint8)
        texels[:,3:5] = [255,0,0]
        uv = np.array([[[0,0],[.99,0],[0,.99]]])
        tint = np.array([[[240,240,240],[120,240,240],[240,240,240]]])
        surface = PaintedSurface(tint,uv,texels)
        self.assertEqual(surface.gain,1)
        sample = surface(0,np.array([0.,.5,.9]),np.zeros(3),.6)
        np.testing.assert_array_equal(sample,[[240,240,240],[180,0,0],[132,240,240]])
        self.assertEqual(PaintedSurface(np.ones((1,3,3))).gain,1.8)
        # Sample a visible triangle through the actual renderer.
        v = np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])
        im,_ = drawing.draw(v,np.array([[0,1,2]]),surface,0,(0,0,1,1),60)
        self.assertEqual(im.getpixel((29,52))[1],0)
        self.assertGreater(im.getpixel((4,52))[1],100)

    def test_fitted_grid_preserves_order_and_maximum(self):
        v,f,c = sheet.body_of(self.model)
        with patch('osrskit.asset.game') as db, patch.object(sheet,'body_of',return_value=(v,f,c)) as fetch:
            db.return_value.npc.return_value = dict(name='Sample',models=[1])
            grid = study.reference_grid([8,3,7,1,10,6,5,2,4,9])
            self.assertEqual([x.args[0] for x in fetch.call_args_list], '8 3 7 1 10 6 5 2 4 9'.split())
            self.assertEqual(grid.size,(1809,446))
            self.assertEqual(grid.getpixel((0,222)),(0,0,0))
            self.assertEqual(grid.getpixel((1,21)),(96,100,108))
            self.assertEqual(grid.getpixel((225,230)),(0,0,0))
        for ids in ([],list(range(73)),['x']):
            with self.assertRaises(ValueError):
                study.reference_grid(ids)

    def _export_glb(self, colour, texels=None, mode='MASK'):
        try:
            import trimesh as tr
        except ImportError:
            self.skipTest('optional trimesh not installed')
        b = tr.creation.box()
        uv = np.repeat([[.5,.25]], len(b.vertices), axis=0)
        mat = tr.visual.material.PBRMaterial(
            baseColorTexture=texels, baseColorFactor=colour, alphaMode=mode)
        b.visual = tr.visual.texture.TextureVisuals(uv=uv,material=mat)
        b.visual.vertex_attributes['color'] = np.repeat(
            [[255,128,255,255]],len(uv),axis=0).astype('u1')
        path = self.artist/'painted.glb'
        path.write_bytes(b.export(file_type='glb'))
        return path

    def test_material_only_and_textured_glb_with_tint(self):
        for material in [None, Image.new('RGBA',(8,8),(255,255,77,255))]:
            path = self._export_glb([1.,.5,1.,1.],material)
            (v,f,surface),height = reference(path,200,35)
            self.assertEqual(height,200)
            self.assertEqual(len(f),12)
            self.assertAlmostEqual(v[f,1].min(),0)
            self.assertAlmostEqual(v[f,1].max(),200)
            rgb,visible = surface(0,np.array([.1]),np.array([.4]),.6)
            self.assertTrue(visible[0])
            np.testing.assert_array_equal(rgb[0], [255,64,77 if material else 255])
        path = self._export_glb([1.,.5,1.,1.],Image.new('RGBA',(8,8),(255,128,77,0)))
        with self.assertRaisesRegex(ValueError,'no visible'):
            reference(path,200)
        with self.assertRaisesRegex(ValueError,'height'):
            reference(path)
        # glTF specifies opaque if alphaMode is not set to MASK or BLEND.
        path = self._export_glb([1.,.5,1.,0.],mode='OPAQUE')
        reference(path,200)

    def test_cutout_does_not_hide_the_paint_behind_it(self):
        v = np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])
        v = np.vstack([v,v+[0,0,1]])
        f = np.array([[0,1,2],[3,4,5]])
        uv = np.array([[[0,0],[.99,0],[0,.99]],[[0,0],[0,0],[0,0]]])
        tex = np.full((8,8,4),255,dtype='u1')
        tex[:,3:5,3] = 0
        tints = np.repeat(np.array([[[255,0,0,255]],[[0,255,0,255]]]),3,axis=1)
        for order in (slice(None),slice(None,None,-1)):
            surface = PaintedSurface(tints[order],uv[order],tex,127.5)
            im,mask = drawing.draw(v,f[order],surface,0,(0,0,1,1),60)
            self.assertEqual(im.getpixel((29,52))[0],0)
            self.assertGreater(im.getpixel((29,52))[1],100)
            self.assertEqual(im.getpixel((4,52))[1],0)
            self.assertGreater(im.getpixel((4,52))[0],100)
            self.assertTrue(mask[52,29])

    def test_normalised_byte_and_word_colours(self):
        for paint in ([1.,0.,1.],[255,0,255],np.array([65535,0,65535],dtype='u2')):
            np.testing.assert_array_equal(_rgba(paint),[255,0,255,255])
        for paint in ([1.,0.],[0,-1,255],[0,0,np.nan]):
            with self.assertRaises(ValueError):
                _rgba(paint)

    def test_maker_packet_rejects_mixed_library_parts(self):
        for models in ([1234],['model.bin',1234],['1234'],'model.bin',{}):
            (self.artist/'asset.json').write_text(json.dumps(dict(models=models)))
            with self.assertRaisesRegex(ValueError, 'original'):
                reference(self.artist)
        for turn in (float('nan'),float('inf')):
            with self.assertRaisesRegex(ValueError,'finite angle'):
                reference(self.model, turn=turn)

    def test_scaled_original_has_common_floor_and_facing(self):
        (v,f,c),height = reference(self.model, height=300,turn=90)
        self.assertEqual(height,300)
        self.assertAlmostEqual(v[f,1].min(),0)
        np.testing.assert_allclose(np.ptp(v,axis=0),[75,300,100])
        self.assertEqual(len(f),12)
        self.assertEqual(len(c),12)


    def test_comparison_keeps_camera_offsets_and_swaps_unchanged_pixels(self):
        blank = Image.new('RGB', (50,40), (99,100,102))
        a,b = blank.copy(), blank.copy()
        a.paste('gold',(3,4,18,21))
        b.paste('maroon',(20,13,31,35))
        top,reverse,boxes = compare.strip([[a,b],[b,a]],[blank,blank],pad=2)
        self.assertEqual(boxes, [(3,4,18,21),(20,13,31,35),(20,13,31,35),(3,4,18,21)])
        self.assertEqual(top.size,(68,74))
        np.testing.assert_array_equal(np.asarray(top)[:35,:32],np.asarray(a)[2:37,1:33])
        np.testing.assert_array_equal(np.asarray(top)[:35,36:],np.asarray(b)[2:37,1:33])
        np.testing.assert_array_equal(np.asarray(reverse)[:35],np.asarray(top)[39:])
        np.testing.assert_array_equal(np.asarray(reverse)[39:],np.asarray(top)[:35])

    def test_unusable_comparisons_fail_before_write(self):
        blank = Image.new('RGB', (30,20), (90,90,90))
        a = blank.copy()
        a.paste('white',(1,1,17,19))
        for edge in [(0,5),(25,0),(29,8),(8,19)]:
            clipped = a.copy()
            clipped.putpixel(edge,(20,30,40))
            with self.assertRaisesRegex(ValueError,'clipped'):
                compare.strip([[a],[clipped]],[blank])
        with self.assertRaisesRegex(ValueError,'missing'):
            compare.strip([[a],[blank]],[blank])
        with self.assertRaisesRegex(ValueError,'canvas'):
            compare.strip([[a],[a.resize((25,20))]],[blank])
        with self.assertRaisesRegex(ValueError,'two rows'):
            compare.strip([[a],[]],[blank])
        with self.assertRaisesRegex(ValueError,'different'):
            compare.compare(self.packet,[self.artist,self.artist])
        with self.assertRaisesRegex(ValueError,'different'):
            compare.compare(self.packet,[self.artist,self.artist/'asset.json'])
        self.assertFalse(self.packet.exists())
        self.packet.mkdir()
        keep = self.packet/'play.png'
        keep.write_bytes(b'keep')
        with self.assertRaisesRegex(FileExistsError,'fresh'):
            compare.compare(self.packet,[self.artist,self.tmp/'second'])
        self.assertEqual(keep.read_bytes(),b'keep')

    def test_normalised_scale_and_static_contract(self):
        body = Model.load(self.model)
        self.assertEqual(compare.measure(body), ((40,120,30),245))
        body.V = body.V * [10,1,1]
        self.assertEqual(compare.measure(body), ((400,120,30),119))
        with self.assertRaisesRegex(ValueError,'triangle count'):
            compare.compare(self.packet,[self.artist,self.tmp/'missing'])
        save_body(self.artist,n=120)
        other = self.tmp/'other'
        save_body(other,n=120)
        data = json.loads((other/'asset.json').read_text())
        data['size'] = 3
        (other/'asset.json').write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError,'footprint'):
            compare.compare(self.packet,[self.artist,other])
        self.assertFalse(self.packet.exists())


if __name__ == '__main__':
    unittest.main()
