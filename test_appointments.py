import unittest,tempfile
from pathlib import Path
from datetime import datetime,timezone,timedelta
from brain import Brain
from intake import receive
class AppointmentTests(unittest.TestCase):
    def test_schedule(self):
        with tempfile.TemporaryDirectory() as d:
            b=Brain(str(Path(d)/"db"))
            data=dict(postal="13001",service="clim_neuve",contact="a@example.com",consent=True,availability="morning")
            i=receive(b,data)
            j=receive(b,{**data,"contact":"b@example.com"})
            slot=(datetime.now(timezone.utc)+timedelta(days=1)).replace(hour=10,minute=0,second=0,microsecond=0).isoformat()
            b.schedule(i,slot)
            self.assertEqual(next(x for x in b.appointments() if x["lead_id"]==i)["preference"],"morning")
            with self.assertRaises(ValueError):b.schedule(j,slot)
