import unittest
from unittest.mock import patch
import organizer_feeds as feeds

class Feed(unittest.TestCase):
    def test_public_table(self):
        url='https://example.org/tournament/'
        header='Game #,Date,Home,Away,Status,Home Score,Away Score,Division'
        lines=[header,'G1,2027-01-02,Jets,Stars,Final,2,4,U11','G2,2027-01-02,Stars,Bears,Final,1,2,U11']
        html='<h1>Winter Classic</h1><table>'+''.join('<tr><td>'+line.replace(',','</td><td>')+'</td></tr>' for line in lines)+'</table>'
        event=['U11','Winter Classic','2027-01-01','2027-01-03']
        with patch.object(feeds,'LINKS',{'a':url,'b':url}),patch.object(feeds,'EVENTS',{'a':event}):
            rows=feeds.extract('a',url,html)
            self.assertEqual(len(rows),2)
            result={}
            for score in (4,5):
                rows=feeds.extract('a',url,html.replace('>4<',f'>{score}<'))
                feeds.merge(result,'a',url,rows,'2027-01-02',1)
                self.assertEqual(result['a']['G1']['score'],[score,2])
                self.assertEqual(len(result['a']),2)
            self.assertFalse(feeds.extract('a',url+'?private',html))
            self.assertFalse(feeds.extract('a',url.replace('org','net'),html))
            feeds.EVENTS['b']=event
            self.assertFalse(feeds.extract('a',url,html))
