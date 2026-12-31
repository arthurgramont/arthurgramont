import sys
import unittest
import xml.dom.minidom
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import race
import update


def issue(n, who, title="race: next km", **extra):
    return {"number": n, "title": title, "user": {"login": who}, **extra}


def pr(n, title, day):
    return {"number": n, "title": title, "closed_at": f"2026-12-{day:02d}T10:00:00Z"}


class Race(unittest.TestCase):
    def test_every_kilometre_draws_valid_svg(self):
        for weeks in ([], [0] * 53, [3, 40, 0, 12] * 13 + [5]):
            for km in range(race.TOTAL + 1):
                for theme in race.THEMES:
                    xml.dom.minidom.parseString(race.render(km, theme, weeks))
                xml.dom.minidom.parseString(race.button(km))

    def test_one_kilometre_per_person(self):
        state = {"km": 0, "finished": 0}
        replies = update.play(state, [issue(1, "a"), issue(2, "a"), issue(3, "b")])
        self.assertEqual(state["km"], 2)
        self.assertEqual([r["number"] for r in replies], [1, 2, 3])

    def test_other_issues_are_left_alone(self):
        state = {"km": 5, "finished": 0}
        others = [issue(1, "a", "Bug"), issue(2, "b", "race: next km; rm -rf"), issue(3, "c", pull_request={})]
        self.assertEqual(update.play(state, others), [])
        self.assertEqual(state["km"], 5)

    def test_finish_then_new_race(self):
        state = {"km": race.TOTAL - 1, "finished": 0}
        update.advance(state)
        self.assertEqual((state["km"], state["finished"]), (race.TOTAL, 1))
        update.advance(state)
        self.assertEqual((state["km"], state["finished"]), (0, 1))


class Seego(unittest.TestCase):
    def test_ops_first_without_releases(self):
        prs = [pr(9, "Release - Mise en production", 30), pr(8, "Feat/a - Bouton", 29), pr(7, "Feat/b - Page", 28),
               pr(6, "Chore/1 - Alléger l'image Docker", 9), pr(5, "Fix/2 - Proxy", 8), pr(4, "Fix/3 - Failles (pnpm)", 7)]
        self.assertEqual([p["number"] for p in update.pick(prs)], [8, 6, 5, 4])
        self.assertIn("- [Failles](https://github.com/loucabaigneres/seego/pull/4), Dec 7", update.seego_list(prs))

    def test_titles_cannot_inject_markup(self):
        self.assertEqual(update.clean("Fix/1 - x](http://evil) <img>"), r"x\](http://evil) \<img\>")

    def test_fill_replaces_only_the_block(self):
        md = "a\n<!-- seego:start -->\nold\n<!-- seego:end -->\nb"
        self.assertEqual(update.fill(md, r"- \1 new"), "a\n<!-- seego:start -->\n- \\1 new\n<!-- seego:end -->\nb")


if __name__ == "__main__":
    unittest.main()
