import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from services.pricing import weight_fee, suggest

class T(unittest.TestCase):
    def test_weight(self):
        for kg, fee in [(0, 0), (0.5, 17000), (1, 33000), (1.2, 40000), (1.5, 50000), (2, 66000)]:
            self.assertEqual(weight_fee(kg), fee, kg)
    def test_example(self):  # 100.000đ + 0,5kg => 117.000đ
        self.assertEqual(suggest(25, 4000, 0.5)["price"], 117000)
    def test_zero_kg_default_fee(self):
        self.assertEqual(suggest(25, 4000, 0)["price"], 104000)
    def test_no_double_fee(self):  # tính lại nhiều lần vẫn ra đúng 1 kết quả
        a = suggest(25, 4000, 1); b = suggest(25, 4000, 1)
        self.assertEqual(a, b)
if __name__ == "__main__":
    unittest.main()
