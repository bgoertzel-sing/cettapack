"""jsg-integrate Do 1: observe_items (structured evidence) answers as observe(lines)."""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pln  # noqa: E402
from fixtures import randpln  # noqa: E402


def hard_items(g):
    """The case's hard flat facts as (pred, subj, value) items, their lines,
    and a render that gives back exactly those lines."""
    items, lines, text = [], [], {}
    for ln in g["case_facts"]:
        m = pln._FLAT_LINE.match(ln)
        if not m or not m.group(1) or m.group(4) != g["case"] or m.group(6) != "1" or m.group(5) not in ("0", "1"):
            continue
        k = (m.group(2), m.group(3))
        if k in text:
            continue
        text[k] = ln
        items.append((k[0], k[1], m.group(5) == "1")); lines.append(ln)
    return items, lines, (lambda p, a, case, v: text[(p, a)] if v == (text[(p, a)].endswith("(STV 1 1))")) else None)


class TestObserveItems(unittest.TestCase):
    def test_items_equal_lines_random(self):
        n = 0
        for s in range(150):
            g = randpln.generate(s)
            items, lines, render = hard_items(g)
            if not items:
                continue
            n += 1
            a = pln.Kernel(); a.add_rules(g["rules"]); a.tell(g["told"])
            b = pln.Kernel(); b.add_rules(g["rules"]); b.tell(g["told"])
            a.observe(g["case"], lines)
            b.observe_items(g["case"], items, render)
            self.assertEqual(b.ask(None, g["queries"], case=g["case"]), a.ask(None, g["queries"], case=g["case"]), s)
            a.close(); b.close()
        self.assertGreater(n, 50)

    def test_ask_list_after_items_rebuilds(self):
        for s in range(40):
            g = randpln.generate(s)
            items, lines, render = hard_items(g)
            if not items:
                continue
            k = pln.Kernel(); k.add_rules(g["rules"]); k.tell(g["told"])
            k.observe_items(g["case"], items, render)
            f = list(g["case_facts"])
            fresh = pln.Kernel(); fresh.add_rules(g["rules"]); fresh.tell(g["told"])
            self.assertEqual(k.ask(f, g["queries"], case=g["case"]), fresh.ask(f, g["queries"], case=g["case"]), s)
            k.close(); fresh.close()

    def test_flip_and_reobserve(self):
        rng = random.Random(7)
        for s in range(60):
            g = randpln.generate(s)
            items, lines, render = hard_items(g)
            if not items:
                continue
            k = pln.Kernel(); k.add_rules(g["rules"]); k.tell(g["told"])
            k.observe_items(g["case"], items, render)
            k.ask(None, g["queries"], case=g["case"])
            i = rng.randrange(len(items))
            p, a, v = items[i]
            items2 = items[:i] + [(p, a, not v)] + items[i + 1:]
            flipped = lines[i].replace("(STV 1 1)", "(STV 0 1)") if v else lines[i].replace("(STV 0 1)", "(STV 1 1)")
            lines2 = lines[:i] + [flipped] + lines[i + 1:]
            r2 = lambda p_, a_, c_, v_: lines2[[x[:2] for x in items2].index((p_, a_))]
            k.observe_items(g["case"], items2, r2)
            fresh = pln.Kernel(); fresh.add_rules(g["rules"]); fresh.tell(g["told"])
            self.assertEqual(k.ask(None, g["queries"], case=g["case"]), fresh.ask(lines2, g["queries"], case=g["case"]), s)
            k.close(); fresh.close()


if __name__ == "__main__":
    unittest.main()
