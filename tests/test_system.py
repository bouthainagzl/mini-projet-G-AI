"""Run with:  python -m unittest tests.test_system -v   (from the project folder)"""
import json, os, unittest
from src.assistant import Assistant
from src.pricing import compute_totals
from src.validation import validate_ticket
from src.retrieval import load_restaurants
from src import evaluation

ROOT = os.path.join(os.path.dirname(__file__), "..")
A = Assistant()

def run(rid, msgs):
    s = A.new_session(rid)
    return s, [A.chat(s, m) for m in msgs]

class TestData(unittest.TestCase):
    def test_three_restaurants_with_15_items(self):
        R = load_restaurants(); self.assertEqual(len(R), 3)
        for r in R.values():
            self.assertGreaterEqual(len(r["menu"]), 15)
            self.assertEqual(len({m["id"] for m in r["menu"]}), len(r["menu"]))   # unique IDs
    def test_test_set_size(self):
        T = json.load(open(os.path.join(ROOT, "tests", "test_set.json"), encoding="utf-8"))
        self.assertGreaterEqual(len(T), 30)
        self.assertEqual(sum(t["type"] == "menu_question" for t in T), 15)
        self.assertEqual(sum(t["type"] == "order_conversation" for t in T), 15)
        mods = [t for t in T if "MODIFICATION" in t.get("note", "")]
        self.assertGreaterEqual(len(mods), 5)

class TestPricing(unittest.TestCase):
    def test_python_totals(self):
        r = load_restaurants()["R2"]
        t = compute_totals(r, [dict(product_id="TIM-02", size="large", quantity=2)], "Bouakal")
        self.assertEqual((t["subtotal"], t["discount"], t["delivery_charge"], t["total"]), (2500, 250, 100, 2350))
    def test_free_delivery(self):
        r = load_restaurants()["R3"]
        t = compute_totals(r, [dict(product_id="BEL-06", size="large", quantity=2)], "Tamechit")
        self.assertEqual((t["delivery_charge"], t["total"]), (0, 3300))

class TestValidation(unittest.TestCase):
    def test_bad_phone_rejected(self):
        r = load_restaurants()["R1"]
        d = dict(restaurant_id="R1", items=[dict(product_id="AUR-01", size="large", quantity=1)], customer=dict(zone="Bouakal", phone="123"),
                 status="confirmed", subtotal=1200, discount=0, delivery_charge=200, total=1400)
        self.assertIsNone(validate_ticket(r, d)[0])
    def test_unknown_product_rejected(self):
        r = load_restaurants()["R1"]
        d = dict(restaurant_id="R1", items=[dict(product_id="AUR-99", size="large", quantity=1)], customer=dict(zone="Bouakal", phone="0555123456"),
                 status="confirmed", subtotal=0, discount=0, delivery_charge=200, total=200)
        self.assertIsNone(validate_ticket(r, d)[0])

class TestOrdering(unittest.TestCase):
    def test_unsupported_item_refused(self):
        s, out = run("R2", ["Une pizza hawaïenne grande"])
        self.assertIn("refused_item", out[0]["flags"]); self.assertEqual(s.lines, [])
    def test_unsupported_ingredient_refused(self):
        s, out = run("R3", ["Une Reine moyenne avec de l'ananas"])
        self.assertIn("refused_ingredient", out[0]["flags"])
    def test_removing_ingredient_not_in_recipe_refused(self):
        s, out = run("R1", ["Une Margherita grande", "sans oignon"])
        self.assertIn("refused_ingredient", out[1]["flags"]); self.assertEqual(s.lines[0]["removed_ingredients"], [])
    def test_confirmation_required(self):
        s, out = run("R1", ["Une Reine grande", "Bouakal", "0555123456"])
        self.assertEqual(out[-1]["ticket"]["status"], "awaiting_confirmation")   # not confirmed yet
        self.assertEqual(out[-1]["awaiting"], "confirm")
        out.append(A.chat(s, "oui")); self.assertEqual(out[-1]["ticket"]["status"], "confirmed")
    def test_refusal_cancels(self):
        s, out = run("R1", ["Une Reine grande", "Bouakal", "0555123456", "non"])
        self.assertEqual(out[-1]["ticket"]["status"], "cancelled")
    def test_missing_info_requested(self):
        s, out = run("R1", ["Je veux la pizza Thon"])
        self.assertEqual(out[0]["awaiting"], "size")
    def test_out_of_zone(self):
        s, out = run("R3", ["Une Reine grande", "Hamla"])
        self.assertIn("out_of_zone", out[1]["flags"])

class TestFullEvaluation(unittest.TestCase):
    def test_no_invented_prices(self):
        m = evaluation.main("auto")
        self.assertEqual(m["invented_prices_total"], 0)
        self.assertEqual(m["answer_accuracy_rag"]["invented_prices"], 0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
