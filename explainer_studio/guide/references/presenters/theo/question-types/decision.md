# Theo's decision playbook: Find where the choice flips

Contents: [Skeleton](#skeleton) · [Short version](#short-version-6-minutes-or-less) · [Quality bar](#quality-bar) ·
[Self-check](#self-check)

**The question it answers:** decision, "Which option should we choose, and when would the choice change?"
([teaching/question-types.md](../../../teaching/question-types.md)). Afterwards the viewer can, given their own
conditions, choose among the options, name the criterion that decides, and say what change in the conditions would flip
the choice.

**How it meets the must-haves:**

- **The options and the conditions first:** the options side by side as columns, and the conditions on a card that
  stays on screen (how many reads to each write; how many years you will stay). The viewer guesses the winner before
  any comparison.
- **Every option on the same criteria, with what each costs:** one row per criterion, each cell built on screen from
  one concrete case (one read and one write; one year of payments), never a score handed over. Each column shows what
  the option costs, not only what it gains.
- **The criterion that decides, and the choice:** under these conditions most rows come out even or barely matter, and
  one decides. Say which, and why the others do not move the choice; then give the choice for the stated conditions.
- **Where the choice flips:** slide the condition the deciding row depends on along a number line. Each option's cost
  becomes a line, and where the lines cross is the answer to "when would the choice change?". The viewer guesses where
  first, then it is drawn.

**Use it for:** choices whose trade-off makes sense by reasoning alone: a cost that grows faster on one side, a fixed
cost against a running one, a break-even point. For example "Should this table get an index?", "Rent or buy?", "An
array or a linked list for this job?".

**Not this one:** a named tool the viewer will apply to any choice (expected value, opportunity cost) is concept with
the goal of use ([concept.md](concept.md)). One claim put to the test ("an index makes a database faster") is argument
([argument.md](argument.md)). A choice that still divides people once all the facts and their conditions are known,
because they weigh what matters differently, is perspectives, which Theo has no playbook for
([presenter.md](../presenter.md)).

**Versus other presenters:** Theo is the only presenter with a decision playbook. When which option wins only shows
when run (a cache policy on a real workload), Mason could be tried with a draft playbook; when what each option brings
depends on how other actors respond (cutting prices when a rival may follow), Fabian could
([presenters/README.md](../../README.md#the-same-question-type-several-presenters-playbooks)).

**The core idea of this playbook is "the answer is a line, not a winner".** "It depends" is true and useless; "B wins"
is useful, and wrong for someone whose conditions differ. The episode rebuilds the comparison until the choice looks
almost inevitable for the stated conditions, then moves one condition until it is not. A viewer who takes away only the
winner chooses wrong as soon as their own conditions differ; one who takes away the deciding criterion and the point
where the choice flips can choose for themselves.

**The foil is the rule of thumb:** "always index the columns you search", "renting is throwing money away". Say fairly
where it comes from (under the most common conditions it is right), then show a condition under which it chooses wrong
([craft.md](../craft.md#i-motivation), technique 3).

---

## Skeleton

| Share | Section | Content |
|---|---|---|
| 0–7% | A choice to make | The first 5 seconds are concrete: one real situation with its conditions (a table read a million times a day and written ten times); the rule of thumb stated fairly; the viewer guesses the winner |
| 7–15% | The options and the conditions | The options as columns; the conditions card, which stays on screen from here on; say what this episode wants the viewer to be able to do: choose for their own conditions |
| 15–50% | Rebuild each criterion | One row per criterion, each built from one concrete case; each option's cost said with its gain; each row is a beat that ends in its conclusion, which stays on screen (principle 15 in [teaching/rules.md](../../../teaching/rules.md#principles-every-presenter-follows)) |
| 50–62% | The criterion that decides | Point at the one row that decides under these conditions; say why the others do not move the choice; give the choice |
| 62–80% | Where it flips | Slide the condition the deciding row depends on along a number line; guess where the lines cross, pause, reveal; name the point where the choice flips |
| 80–90% | The rule of thumb, placed | The foil lands on one side of that point: right there, wrong past it |
| 90–100% | Your turn | Other conditions, near the point or past it: the viewer chooses and names the deciding criterion, pause, reveal; the table and the crossing lines are the last picture |

Other visual rhythm is in the style ([style.md](../style.md)).

---

## Short version (6 minutes or less)

As a short passage inside another episode, or when the plan's length is 6 minutes or less:

| Share | Section | Content |
|---|---|---|
| 0–8% | A choice | One situation, its conditions, a guess at the winner |
| 8–45% | The criteria | Every option on the same criteria; only the row that decides is built in full, the others one sentence each |
| 45–60% | The criterion that decides | Name it; give the choice |
| 60–90% | Where it flips | Guess, pause, reveal |
| 90–100% | One sentence | When to choose the other option |

**Leave out:** placing the rule of thumb, your turn.
**Keep:** the options and the conditions on screen, the same criteria for every option, what each costs, the deciding
criterion named, the point where the choice flips.
**Word count:** convert with the language reference's speaking rate.

---

## Quality bar

After watching, given conditions not in the video, the viewer can:

- choose an option and say which criterion decided it;
- say roughly where the choice would flip, and which side of it they are on;
- say what the chosen option costs.

Remembering only "B is better" does not count.

## Self-check

- [ ] The options and the conditions were on screen before any comparison, and the viewer guessed first.
- [ ] Every option was compared on the same criteria, each row built from a concrete case, with costs as well as gains.
- [ ] One criterion was named as the one that decides, with why the others do not move the choice; the choice for the
      stated conditions was given.
- [ ] One condition was moved until the choice flipped; the viewer guessed where first, and the point was named.
- [ ] The close has other conditions for the viewer to choose under, revealed.
- [ ] The boundary was checked: the trade-off makes sense by reasoning alone; if which option wins only shows when run,
      or depends on how other actors respond, this episode should go to Mason or Fabian.
