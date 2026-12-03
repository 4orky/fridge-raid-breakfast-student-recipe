#!/usr/bin/env python3
"""Fridge-Raid Shakshuka: the winning student breakfast.

make.fun bounty: Fridge Raid Breakfast: The $5 Student Recipe Contest
slug: u-kiencx-fridge-raid-breakfast-the-5-student-recipe-9c4014d6

What this program does: it weighs twelve hand-written breakfast
directions against the judge's brief, assembles the winning recipe,
and writes it to /output/entry.txt, where the sealed gate wants
1-1000 characters of UTF-8 text. Nothing is cooked, nothing is
bought; the entry is text only.

The winning direction: two eggs poached in spiced frozen veg. The
bread is toasted first in the same dry pan, so the recipe stays
honestly one-pan; the frozen peppers and onions go straight from the
freezer into the pan; paprika, cumin and chilli build the flavour in
the pan; the eggs cook covered on low until the whites set and the
yolks stay runny; a dollop of cold yogurt finishes it and the toast
is the dipping tool. Full reasoning lives in CANDIDATES.md.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Twelve directions, each marked 0-10 on the judge's five criteria, in
# the judge's own order: fit, tasty, practical, clear, name.
# ---------------------------------------------------------------------------

DIRECTIONS = [
    {
        "label": "Fridge-Raid Shakshuka",
        "sketch": "Eggs poached in spiced frozen peppers and onions, toast, yogurt.",
        "marks": {"fit": 10, "tasty": 9, "practical": 9, "clear": 9, "name": 8},
    },
    {
        "label": "Fridge-Raid Hash",
        "sketch": "Crisp bread cubes fried with frozen veg, eggs and cheese.",
        "marks": {"fit": 10, "tasty": 8, "practical": 9, "clear": 9, "name": 8},
    },
    {
        "label": "Egg-in-a-Hole with Wilted Spinach",
        "sketch": "Egg fried in a hole cut in toast, spinach wilted alongside.",
        "marks": {"fit": 10, "tasty": 7, "practical": 9, "clear": 9, "name": 8},
    },
    {
        "label": "Cheesy Scramble on Toast",
        "sketch": "Scrambled eggs with cheddar, piled on buttered toast.",
        "marks": {"fit": 10, "tasty": 7, "practical": 10, "clear": 9, "name": 6},
    },
    {
        "label": "Golden French Toast with Yogurt",
        "sketch": "Eggy fried bread, yogurt and a drizzle of honey.",
        "marks": {"fit": 9, "tasty": 8, "practical": 9, "clear": 9, "name": 7},
    },
    {
        "label": "One-Pan Grilled Cheese & Egg",
        "sketch": "Egg and melting cheese grilled inside two slices of bread.",
        "marks": {"fit": 10, "tasty": 8, "practical": 9, "clear": 8, "name": 7},
    },
    {
        "label": "Savoury Eggy Oats",
        "sketch": "Oats cooked in the pan with egg stirred through, cheese, spinach.",
        "marks": {"fit": 10, "tasty": 7, "practical": 9, "clear": 8, "name": 7},
    },
    {
        "label": "Oat Pancakes with Yogurt",
        "sketch": "Oats, egg and yogurt mashed into a batter, pan-fried, yogurt on top.",
        "marks": {"fit": 9, "tasty": 9, "practical": 7, "clear": 8, "name": 8},
    },
    {
        "label": "Egg Fried Bread Soldiers",
        "sketch": "Bread soldiers fried in egg, with a yogurt dip.",
        "marks": {"fit": 10, "tasty": 7, "practical": 10, "clear": 8, "name": 6},
    },
    {
        "label": "Veggie Frittata Slice",
        "sketch": "Frozen veg and eggs set in the pan, sliced like a frittata.",
        "marks": {"fit": 9, "tasty": 8, "practical": 8, "clear": 8, "name": 7},
    },
    {
        "label": "Savoury Yogurt Oats + Fried Egg",
        "sketch": "Warm oats with yogurt, topped with a fried egg.",
        "marks": {"fit": 10, "tasty": 7, "practical": 8, "clear": 8, "name": 7},
    },
    {
        "label": "Overnight Yogurt Oats",
        "sketch": "Oats soaked overnight in yogurt, eaten cold with fruit.",
        "marks": {"fit": 6, "tasty": 7, "practical": 8, "clear": 8, "name": 6},
    },
]


def total_of(direction):
    """Add up one direction's five criterion marks."""
    marks = direction["marks"]
    if sorted(marks) != ["clear", "fit", "name", "practical", "tasty"]:
        raise ValueError(f"marks must cover all five criteria: {direction['label']}")
    for value in marks.values():
        if not 0 <= value <= 10:
            raise ValueError(f"mark out of range in {direction['label']}: {value}")
    return sum(marks.values())


def choose_best(directions):
    """Highest total wins; a tie goes to the shorter label."""
    ranked = sorted(
        directions, key=lambda d: (total_of(d), -len(d["label"])), reverse=True
    )
    return ranked[0]


# ---------------------------------------------------------------------------
# The winning recipe, assembled from short fragments. Joining them must
# reproduce the scored entry byte for byte; the checks below prove it.
# ---------------------------------------------------------------------------

FRAGMENTS = [
    "FRIDGE-RAID SHAKSHUKA — two eggs poached in smoky frozen veg, ",
    "toast for dipping.\n\n2 eggs, 200g frozen peppers and onions, ",
    "1 tbsp oil, 1 tsp paprika, 1/2 tsp cumin, salt, chilli flakes, ",
    "2 slices bread, 100g Greek yogurt.",
    "\n\n1. Toast the bread in a dry pan over medium heat, 1 min a side. ",
    "Set aside.\n2. Same pan, oil on medium-high. Tip in the frozen veg ",
    "straight from the freezer; fry 3 min until soft and the pan is dry ",
    "again.\n3. Stir in paprika, cumin, a pinch of salt and chilli; ",
    "cook 30 sec until it smells warm and smoky.",
    "\n4. Make two wells, crack an egg into each. Cover with a lid or ",
    "plate; cook 3–4 min on low until the whites set and the yolks stay ",
    "runny.\n5. Dollop the yogurt over the top and eat with the toast ",
    "for dipping.\n\nServes 1. ~26g protein per serving (eggs 12g, yogurt ",
    "10g, bread 4g). 10 minutes, one pan."]

MUST_APPEAR = [
    "FRIDGE-RAID SHAKSHUKA",  # catchy name, fits the dish
    "2 eggs",                  # eggs, with their exact amount
    "200g frozen peppers",     # frozen veg, with its exact amount
    "1 tbsp oil",              # oil, with its exact amount
    "1 tsp paprika",           # seasoning, with its exact amount
    "1/2 tsp cumin",           # seasoning, with its exact amount
    "2 slices bread",          # bread, with its exact amount
    "100g Greek yogurt",       # yogurt, with its exact amount
    "1. ", "2. ", "3. ", "4. ", "5. ",  # five steps, in order
    "~26g protein",            # protein figure per serving
    "10 minutes",              # the time claim, in the text itself
    "one pan", ]               # the practicality claim


def build_entry():
    """Join the fragments into the winning recipe text."""
    return "".join(FRAGMENTS)


def guard_entry(text):
    """Fail loudly unless the entry is complete and inside the gate."""
    lowered = text.lower()
    for bit in MUST_APPEAR:
        if bit.lower() not in lowered:
            raise AssertionError(f"entry is missing a required bit: {bit!r}")
    chars = len(text)
    byte_count = len(text.encode("utf-8"))
    if not 1 <= chars <= 1000:
        raise AssertionError(f"entry is {chars} characters, gate is 1-1000")
    if byte_count > 1000:
        raise AssertionError(f"entry is {byte_count} bytes, gate is 1000 bytes")
    if not text.strip():
        raise AssertionError("entry is blank")
    return chars, byte_count


def write_and_prove(text, target):
    """Write the entry, then read it back and prove it landed intact."""
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    landed = target.read_bytes()
    if landed.decode("utf-8") != text:
        raise AssertionError("entry.txt differs from the assembled entry")
    digest = hashlib.sha256(landed).hexdigest()
    return digest


def run():
    winner = choose_best(DIRECTIONS)
    if winner["label"] != "Fridge-Raid Shakshuka":
        sys.exit(f"unexpected winner: {winner['label']!r}")
    text = build_entry()
    chars, byte_count = guard_entry(text)
    digest = write_and_prove(text, Path("/output/entry.txt"))
    print(
        f"winner: {winner['label']} "
        f"({total_of(winner)}/50) -> /output/entry.txt "
        f"[{chars} chars, {byte_count} bytes, sha256 {digest[:16]}...]"
    )


run() if __name__ == "__main__" else None
