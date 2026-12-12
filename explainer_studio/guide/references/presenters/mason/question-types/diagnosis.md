# Mason's diagnosis playbook: Narrow down the cause

**The question it answers:** diagnosis, "Something goes wrong: what is causing it, and how do we find out?"
([teaching/question-types.md](../../../teaching/question-types.md)). Afterwards the viewer can, given a new symptom,
list the causes that could produce it and choose the test that best splits them, until one remains.

**How it meets the must-haves:**

- **One concrete symptom first:** the real thing goes wrong on screen, then the toy reproduces the same fault on an
  input small enough to do in your head. No cause is named before the fault is seen.
- **The candidate causes laid out before any test:** one card per candidate beside the toy, each pointing at the block
  it would be in. A cause found without the others on screen teaches the viewer to guess, not to narrow down.
- **Each test splits the candidates:** a test is one run with one thing changed (a smaller input, one block swapped for
  a version known to work, a value shown halfway through). Before it runs, the viewer guesses which cards it will
  cross out; after it, they are crossed out. The narration says why this test was chosen: whichever way it comes out,
  it crosses out more of the cards still standing than the others would.
- **One misleading symptom:** the place the fault shows points at a wrong card (the error appears in the last block,
  but the bad value was made two blocks earlier). The viewer is let to suspect it, and a run clears it. Without it, the
  viewer learns to blame wherever a symptom shows, the mistake a diagnosis exists to undo.
- **The cause confirmed:** remove it and run again, and the symptom is gone; the answer card gets its tick.

**Use it for:** faults in something that runs by rules, where every test is a run: a bug in a program, a training run
that diverges or stalls, a calculation whose answer is off, a data pipeline whose totals do not add up. For example
"This training run's loss became NaN at step 3,000: why, and how do you find out?", "Why is this query slow only for
some users?".

**Versus other presenters:** Mason is the only presenter with a diagnosis playbook. When the candidates are told apart
by reasoning about what each would produce, with nothing to run (a car that will not start, read from its signs), Theo
could be tried with a draft playbook
([presenters/README.md](../../README.md#the-same-question-type-several-presenters-playbooks)).

**Not this one:**

- The viewer wants how it works, going forward from a cause: that is mechanism ([mechanism.md](mechanism.md)), where a
  mismatch traced back to its cause is one beat, not the episode.
- A fixed checklist for finding faults, the same steps whatever happens: that is procedure
  ([procedure.md](procedure.md)).
- The disputed causes of one past event, with the record of that time as evidence: that is argument, and its shape is
  Clio's ([presenters/README.md](../../README.md)).

How to build the toy, the beat of a run, laying it out and stepping down, honesty and language are in his script craft
([craft.md](../craft.md)); the picture is in the style ([style.md](../style.md)).

---

## Skeleton

| Share | Section | Content |
|---|---|---|
| 0–8% | The real thing goes wrong | The symptom on the real thing, concrete and strange; the main question in one sentence; say the hunt takes only a few runs |
| 8–18% | The smallest version that fails the same way | The toy, built just far enough to reproduce the fault on a small input; the answer card says what it should produce; one run, and the same symptom appears |
| 18–28% | The candidates | Before any test, one card per candidate cause, each pointing at its block; the misleading symptom makes one card look guilty; the viewer guesses which it is |
| 28–75% | Three to five tests | Each a beat as in [craft.md](../craft.md#b-the-beat-of-a-run): what this test can tell apart and why it beats the other tests; change one thing; guess which cards it crosses out; run; cross them out |
| Once among them | The obvious suspect cleared | A run clears the card the misleading symptom pointed at; say in one sentence why the symptom showed far from its cause |
| 75–85% | Confirm | Remove the cause and run: the symptom is gone; the real thing, fixed the same way, behaves too |
| 85–100% | Close | All the tests laid out with the cards each crossed out ([craft.md](../craft.md#c-lay-it-out-then-step-down)); map the toy's words back onto the sources' terms; your turn: a new symptom, the viewer names the candidates and the first test, pause, reveal |

## Short version (6 minutes or less)

Two or three tests; the candidate cards, the misleading symptom and the confirming run can never be cut; laying out
the tests shrinks to one sentence; your turn shrinks to choosing the first test.

## Quality bar

After watching, given a symptom not in the video, the viewer can say:

- which causes could produce it;
- which test to run first, and which candidates each result would cross out;
- why the place a symptom shows is not always where its cause is.

Remembering only the cause found in the video, or "keep trying things until it works", does not count.

## Self-check (in addition to the craft self-check)

- [ ] The symptom was seen on the real thing and reproduced by the toy before any cause was named.
- [ ] Every candidate cause was on screen before the first test.
- [ ] Every test said, before it ran, which cards it could cross out and why it splits those left better than the
      other tests, with a pause for the viewer's guess; no card was crossed out by narration alone.
- [ ] One misleading symptom pointed at a wrong card, and a run cleared it.
- [ ] The cause was confirmed by removing it and running again.
- [ ] The close has a new symptom for which the viewer chooses the first test, revealed.
