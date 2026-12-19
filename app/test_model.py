"""Tes unit tanpa jaringan. Jalankan dari direktori app."""
import unittest
import json
from model import DEV, samples, validate, topic, line, rule, change

class TestPKS(unittest.TestCase):
    def rows(self,scene):
        return list(samples(4,1798000000000,scene))

    def test_six_valid_streams(self):
        rows=self.rows("NORMAL")
        self.assertEqual({r["device_id"] for r in rows},set(DEV))
        for r in rows:
            self.assertEqual(validate(topic(r["device_id"]),json.dumps(r)),r)
            self.assertFalse(r["alert"])
            self.assertEqual(len(line(r).splitlines()),1)

    def test_limits(self):
        for p in (2.5,3.0):
            self.assertFalse(rule("tekanan",p))
        for p in (2.49,3.01):
            self.assertEqual(rule("tekanan",p),"TEKANAN_LUAR")
        self.assertFalse(rule("suhu",135))
        self.assertEqual(rule("suhu",135.01),"SUHU_TINGGI")

    def test_scenes(self):
        for scene,ids in {"PANAS":["T01"],"TINGGI":["P02"],"GANDA":["T01","P02"],"RENDAH":["P02"]}.items():
            rows=[r for r in self.rows(scene) if r["alert"]]
            self.assertEqual([r["device_id"] for r in rows],ids)
            for r in rows:
                self.assertIn("\nalert,",line(r))
        self.assertEqual(set(DEV)-{r["device_id"] for r in self.rows("PUTUS")},{"B02"})

    def test_invalid_topic(self):
        with self.assertRaises(ValueError):
            validate(topic("T02"),json.dumps(self.rows("NORMAL")[0]))

    def test_manual_override(self):
        manual=dict(asal="MANUAL",aksi="OFF")
        auto=dict(asal="AUTO",aksi="ON")
        s=change(("AUTO","ON"),manual)
        self.assertEqual(change(s,manual),s)
        self.assertEqual(change(s,auto),("MANUAL","OFF"))
        s=change(s,dict(asal="MANUAL",aksi="AUTO"))
        self.assertEqual(change(s,auto),("AUTO","ON"))

if __name__=="__main__":
    unittest.main(verbosity=2)
