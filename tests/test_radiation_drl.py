import unittest
from nbrain_radiation_drl import audit_ct_dose, audit_cxr_esak


class TestRadiationDrl(unittest.TestCase):
    def test_adult_and_pediatric_ct_drl(self) -> None:
        ok = audit_ct_dose(region="CHEST", age_years=45, ctdi_vol_mgy="9.5", dlp_mgy_cm="320")
        self.assertEqual(ok["status"], "PASS")
        self.assertEqual(ok["effective_dose_msv"], "4.480")
        ped_alert = audit_ct_dose(region="CHEST", age_years=3, ctdi_vol_mgy="14.0", dlp_mgy_cm="480")
        self.assertEqual(ped_alert["status"], "SENTINEL_DOSE_ALERT")
        cxr = audit_cxr_esak(projection="PA", esak_mgy="0.22")
        self.assertEqual(cxr["status"], "PASS")


if __name__ == "__main__":
    unittest.main()
