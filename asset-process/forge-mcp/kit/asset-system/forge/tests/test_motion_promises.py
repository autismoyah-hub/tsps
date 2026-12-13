import unittest

from asset_forge.motion_promises import review


class PromiseTests(unittest.TestCase):
    def entrance(self, heights, **changes):
        values={"tip":[[0,0,x] for x in heights]}
        rule=dict(kind="entrance",probe="tip",window=[0,len(heights)-1],
                  target=2,direction=1,axis=2,level=3,dwell=2,tolerance=.5)
        return review(values,[dict(rule,**changes)])["reports"][0]

    def test_timed_entrance(self):
        self.assertEqual(self.entrance([0,0,3,4,1])["outcome"],"within")
        hit=self.entrance([0,0,1,3,4])
        self.assertEqual((hit["outcome"],hit["sample"],hit["value"]),("broken",3,1))
        self.assertEqual(self.entrance([0,0,-3,-4,0],direction=-1,level=-3)["outcome"],"within")
        hit=self.entrance([0,0,4,0,0,4,4,0])
        self.assertEqual(hit["short_excursion"],[2,1])
        self.assertTrue(hit["missing_entrance"])
        self.assertIsNone(hit["value"])
        self.assertEqual(hit["sample"],2)
        self.assertEqual(self.entrance([0,0,4,0,4,4],tolerance=2)["outcome"],"within")

    def test_entrance_boundaries(self):
        self.assertEqual(self.entrance([4,4,0,4,4],target=0)["outcome"],"uncertain")
        self.assertEqual(self.entrance([0,0,4])["outcome"],"uncertain")
        self.assertEqual(self.entrance([3,3,3,3],loop=True)["outcome"],"broken")
        hit=self.entrance([99,4,0,0,3,99],window=[1,4],target=1,loop=True,tolerance=1)
        self.assertEqual(hit["entrances"],[[4,2]])
        self.assertEqual((hit["value"],hit["outcome"]),(1,"within"))
        for bad in (dict(level=float("nan")),dict(loop=1),dict(dwell=4),dict(dwell=0),
                    dict(axis=True),dict(direction=0),dict(target=4)):
            with self.assertRaises(ValueError):
                self.entrance([0,0,3,4],**bad)

    def test_plateau_windows(self):
        v={"tip":[[0,1,x] for x in [0,3,3,1,0,3,2]]}
        rule=dict(kind="cue",probe="tip",window=[0,6],direction=1,axis=2,target=4,tolerance=.1)
        result=review(v,[rule])
        self.assertEqual(result["first"]["peak_windows"],[[1,2],[5,5]])
        self.assertEqual(result["first"]["sample"],5)
        rule["target"]=2
        self.assertIsNone(review(v,[rule])["first"])
        z=review({"tip":[[0,0,0]]*7},[rule])
        self.assertEqual(z["uncertain"],1)

    def test_contact_and_attachment(self):
        a=[[0,2*x,3]for x in range(4)]
        v={"toe":a,"ankle":[[0,y,8] for _,y,_ in a]}
        roles=[dict(kind="plant",probe="toe",window=[0,3],tolerance=.01,velocity=[0,2,0]),
               dict(kind="seat",probe="ankle",parent="toe",window=[0,3],tolerance=.01,target=[0,0,5])]
        self.assertEqual(review(v,roles)["broken"],0)
        a[2][1]=3
        self.assertEqual(review(v,roles)["broken"],2)
        self.assertEqual(review(v,roles)["first"]["sample"],2)

    def test_hold(self):
        x={"lip":[[3,0,1],[4,1,1],[4,1,1],[4,1,1]]}
        rule=dict(kind="hold",probe="lip",window=[1,3],tolerance=.25)
        self.assertEqual(review(x,[rule])["broken"],0)
        x["lip"][-1]=[3,0,1]
        self.assertEqual(review(x,[rule])["first"]["sample"],3)
        rule["window"]=[-1,0]
        with self.assertRaises(ValueError):
            review(x,[rule])
