from pathlib import Path
import json
import sys
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from refresh import validate, clip, ottawa_context
from build import ROOT, build

class ViewTests(unittest.TestCase):
    def test_source_snapshot_validates(self):
        data=json.loads((ROOT/'web/data/views.json').read_text())
        for city in data['cities'].values():
            validate(city)
        self.assertTrue(all(r['url'].startswith('https://vancouver.ca/') for r in data['cities']['vancouver']['records']))
        ottawa={r['id']:r for r in data['cities']['ottawa']['records']}
        self.assertEqual(ottawa['C6A-4']['origins'][0][0],'Kìwekì Point')
        self.assertEqual({point[0] for point in ottawa['BEECHWOOD-1']['origins']},{"Poet's Hill",'Tommy Douglas Memorial'})
        self.assertIn('/MapServer/17/query?',ottawa['C6A-4']['url'])
        self.assertIn('/MapServer/25/query?',ottawa['BEECHWOOD-1']['url'])

    def test_context_clips_without_moving_an_internal_point(self):
        ring=[[0,0],[4,0],[4,4],[1,1],[0,4],[0,0]]
        result=clip(ring,[.5,.5,3,3])
        self.assertIn([1,1],result)
        self.assertTrue(all(.5<=x<=3 and .5<=y<=3 for x,y in result))

    def test_ottawa_context_keeps_last_water_date_on_timeout(self):
        city=json.loads((ROOT/'web/data/views.json').read_text())['cities']['ottawa']
        with patch('refresh.fetch',side_effect=TimeoutError):
            self.assertEqual(ottawa_context(city['bounds'],'2099-12-31'),(city['coast'],city['context_retrieved']))
            with self.assertRaises(TimeoutError):
                ottawa_context([-76,45,-75,46],'2099-12-31')

    def test_static_guide_urls_and_entries(self):
        build()
        output=ROOT/'dist'
        paths=[e.text.removeprefix('https://coolcode.ca/sightlines/') for e in ET.parse(output/'sitemap.xml').findall('.//{*}loc')]
        self.assertEqual(set(paths),{'','results/','results/vancouver/','results/ottawa/','results/halifax-citadel/','results/dartmouth-common/'})
        for path in paths:
            page=(output/path/'index.html').read_text()
            self.assertIn('rel="canonical" href="https://coolcode.ca/sightlines/'+path+'"',page)
        self.assertIn('city=halifax&amp;view=DART_VP5',(output/'results/dartmouth-common/index.html').read_text())
        self.assertIn('city=ottawa&amp;view=BEECHWOOD-1',(output/'results/ottawa/index.html').read_text())
        metadata=json.loads((output/'data/refresh.json').read_text())
        snapshot=json.loads((output/'data/views.json').read_text())
        self.assertEqual(metadata,{'retrieved':snapshot['retrieved']})
