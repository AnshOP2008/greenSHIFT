import unittest
import waste_model


class ManualRoutes(unittest.TestCase):
    def test_mixed_materials_are_not_a_recyclability_claim(self):
        result=waste_model.guidance('mixed')
        self.assertEqual(result['material'],'mixed')
        self.assertTrue(result['needsClarification'])
        self.assertIn('do not assume',' '.join(result['advice']))

    def test_special_care_is_separate_from_ordinary_dry_waste(self):
        result=waste_model.guidance('special-care')
        self.assertTrue(result['needsClarification'])
        self.assertIn('separate collection',result['stream'])
        self.assertIn('Do not puncture',' '.join(result['advice']))
        self.assertNotIn('special-care',waste_model.LABELS)
