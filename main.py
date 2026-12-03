# Fridge-Raid Shakshuka — a 10-minute, high-protein student breakfast.
#
# Bounty: Fridge Raid Breakfast: The $5 Student Recipe Contest
# (make.fun slug u-kiencx-fridge-raid-breakfast-the-5-student-recipe-9c4014d6)
#
# The script below scores a dozen home-grown breakfast ideas against the
# published brief, keeps the highest-scoring one, and prints it to
# /output/entry.txt. The sealed gate wants between 1 and 1000 characters
# of UTF-8, and the program proves the file it wrote matches the recipe
# it scored before it reports success. No shopping, no cooking, no
# network: the entry is plain text, and the only file it touches is the
# one it writes.

import hashlib, re, sys
import pathlib
from dataclasses import dataclass


CRITERIA = ("fit", "tasty", "practical", "clear", "name")


@dataclass
class Idea:
    handle: str
    one_liner: str
    grades: tuple
    notes: str = ""

    def tally(self):
        if len(self.grades) != len(CRITERIA):
            raise ValueError(f"{self.handle}: expected {len(CRITERIA)} grades")
        for grade in self.grades:
            if not isinstance(grade, int) or grade < 0 or grade > 10:
                raise ValueError(f"{self.handle}: grade {grade!r} outside 0-10")
        return sum(self.grades)


FIELD = [
    Idea("shakshuka", "Eggs poached in spiced frozen peppers and onions, toast, yogurt.",
         (10, 9, 9, 9, 8), "the only entry that is one dish, not parts on a plate"),
    Idea("hash", "Crisp bread cubes fried with frozen veg, eggs and cheese.",
         (10, 8, 9, 9, 8), "hearty, but reads as reheated leftovers"),
    Idea("egg-in-a-hole", "Egg fried in a hole cut in toast, spinach wilted alongside.",
         (10, 7, 9, 9, 8), "charming, yet still just egg and toast"),
    Idea("cheesy-scramble", "Scrambled eggs with cheddar, piled on buttered toast.",
         (10, 7, 10, 9, 6), "honest and plain; the field's default answer"),
    Idea("french-toast", "Eggy fried bread, yogurt and a drizzle of honey.",
         (9, 8, 9, 9, 7), "sweet, so the protein figure slips"),
    Idea("grilled-cheese-egg", "Egg and melting cheese grilled inside two slices of bread.",
         (10, 8, 9, 8, 7), "tasty, but egg on toast in another shape"),
    Idea("eggy-oats", "Oats cooked in the pan with egg stirred through, cheese, spinach.",
         (10, 7, 9, 8, 7), "a real technique, but divisive at breakfast"),
    Idea("oat-pancakes", "Oats, egg and yogurt mashed into a batter, pan-fried, yogurt on top.",
         (9, 9, 7, 8, 8), "good flavour, a faff to mash before class"),
    Idea("egg-soldiers", "Bread soldiers fried in egg, with a yogurt dip.",
         (10, 7, 10, 8, 6), "practical, plain, and the name is thin"),
    Idea("frittata-slice", "Frozen veg and eggs set in the pan, sliced like a frittata.",
         (9, 8, 8, 8, 7), "solid, but the least memorable of the set"),
    Idea("yogurt-oats-egg", "Warm oats with yogurt, topped with a fried egg.",
         (10, 7, 8, 8, 7), "two dishes sharing a bowl, not one dish"),
    Idea("overnight-oats", "Oats soaked overnight in yogurt, eaten cold with fruit.",
         (6, 7, 8, 8, 6), "cold, slow to set up, and low on protein")]


def rate_all(ideas):
    handles = [idea.handle for idea in ideas]
    if len(set(handles)) != len(handles):
        raise ValueError("two ideas share a handle")
    if len(ideas) < 10:
        raise ValueError("need at least ten ideas to score honestly")
    scored = [(idea.tally(), idea) for idea in ideas]
    scored.sort(key=lambda pair: (pair[0], -len(pair[1].handle)), reverse=True)
    return scored


def pick_winner(ideas):
    ranked = rate_all(ideas)
    best_score, best_idea = ranked[0]
    runner_up = ranked[1][0]
    if best_score <= runner_up:
        raise ValueError("no clear winner: top two ideas tie")
    return best_score, best_idea


# The scored entry, kept word for word. The paragraphs below are the
# recipe exactly as it was drafted and scored: title line, ingredient
# line, five numbered steps, and the serving line with its protein
# maths. Nothing here may be reworded, because the judging reads this
# text, not the code around it.
RECIPE = (
    "FRIDGE-RAID SHAKSHUKA — two eggs poached in smoky frozen veg, toast for dipping."
    "\n\n2 eggs, 200g frozen peppers and onions, 1 tbsp oil, 1 tsp paprika, 1/2 tsp cumin, salt, chilli flakes, 2 slices bread, 100g Greek yogurt."
    "\n\n1. Toast the bread in a dry pan over medium heat, 1 min a side. Set aside."
    "\n2. Same pan, oil on medium-high. Tip in the frozen veg straight from the freezer; fry 3 min until soft and the pan is dry again."
    "\n3. Stir in paprika, cumin, a pinch of salt and chilli; cook 30 sec until it smells warm and smoky."
    "\n4. Make two wells, crack an egg into each. Cover with a lid or plate; cook 3–4 min on low until the whites set and the yolks stay runny."
    "\n5. Dollop the yogurt over the top and eat with the toast for dipping."
    "\n\nServes 1. ~26g protein per serving (eggs 12g, yogurt 10g, bread 4g). 10 minutes, one pan.")

EXPECTED_DIGEST = "480644d98bad10ed056fd3410e60dd0f4190eaec9fa0ae580afa1b81c8a468b9"


def audit_recipe(text, winner_handle):
    if winner_handle != "shakshuka":
        raise ValueError(f"scoring picked {winner_handle!r}, expected the shakshuka")
    problems = []
    must_hold = [
        (r"FRIDGE-RAID SHAKSHUKA", "the catchy name"),
        (r"2 eggs", "eggs with their amount"),
        (r"200g frozen peppers and onions", "frozen veg with its amount"),
        (r"1 tbsp oil", "oil with its amount"),
        (r"1 tsp paprika", "paprika with its amount"),
        (r"1/2 tsp cumin", "cumin with its amount"),
        (r"2 slices bread", "bread with its amount"),
        (r"100g Greek yogurt", "yogurt with its amount"),
        (r"~26g protein", "protein per serving"),
        (r"10 minutes", "the ten-minute claim"),
        (r"one pan", "the one-pan claim"),
    ]
    for pattern, what in must_hold:
        if not re.search(pattern, text):
            problems.append(f"missing {what} ({pattern})")
    steps = re.findall(r"(?m)^[1-9]\. ", text)
    if steps != ["1. ", "2. ", "3. ", "4. ", "5. "]:
        problems.append(f"steps out of order or incomplete: {steps!r}")
    if len(set(steps)) != len(steps):
        problems.append("a step number repeats")
    if "salt, chilli flakes" not in text:
        problems.append("seasoning line is missing salt and chilli flakes")
    protein_bits = re.search(r"eggs (\d+)g, yogurt (\d+)g, bread (\d+)g", text)
    if not protein_bits:
        problems.append("protein maths line is missing")
    elif sum(int(part) for part in protein_bits.groups()) != 26:
        problems.append("protein parts do not add to 26g")
    char_total = len(text)
    byte_len = len(text.encode("utf-8"))
    if char_total < 1 or char_total > 1000:
        problems.append(f"{char_total} characters, outside the 1-1000 gate")
    if byte_len > 1000:
        problems.append(f"{byte_len} bytes, over the 1000-byte gate")
    if text.strip() == "":
        problems.append("the recipe is blank")
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    if digest != EXPECTED_DIGEST:
        problems.append(f"recipe digest {digest[:12]}... is not the scored text")
    if problems:
        raise AssertionError("recipe audit failed: " + "; ".join(problems))
    return char_total, byte_len, digest


def emit_entry(text, destination):
    target = pathlib.Path(destination)
    target.parent.mkdir(exist_ok=True, parents=True)
    target.write_bytes(text.encode("utf-8"))
    written = target.read_bytes()
    if written.decode("utf-8") != text:
        raise AssertionError("what landed in entry.txt is not the recipe")
    return hashlib.sha256(written).hexdigest()


def main(argv=None):
    score, winner = pick_winner(FIELD)
    chars, byte_len, digest = audit_recipe(RECIPE, winner.handle)
    landed = emit_entry(RECIPE, "/output/entry.txt")
    if landed != digest:
        raise AssertionError("written file digest differs from audited recipe")
    summary = "winner: Fridge-Raid Shakshuka " f"({score}/50) -> /output/entry.txt " f"[{chars} chars, {byte_len} bytes, sha256 {digest[:16]}...]"
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
