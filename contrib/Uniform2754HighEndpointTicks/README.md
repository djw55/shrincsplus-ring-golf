# Uniform2754HighEndpointTicks (proposal)

A verified, minimal split of the high-endpoint tick table for `Uniform2754`.

## What this is

`Uniform2754HighEndpointTicks.lean` shrinks the published `usedTicks` literal from
52,306 bytes to 19,442 bytes (-63%). It splits the module into a closed-form layer
plus one irreducible data literal.

It is NOT a tick-free closed form. See "The crux" below.

## The crux

`usedTicks = 1 + ceil(used * 1025 * 1024)` with `used = min(projected, ordered)`,
one value per cell. The two branches are not both derivable in Lean today:

- ordered branch (2,433 of 5,694 cells): the review's ordered price `O` is left
  abstract in Lean (79 x 79 `sig` plus the generator sums are not transcribed).
  Bram's open question about the `2^js[-1]` factor is about this term.
- projected branch (3,261 cells): the formula is in Lean, but the moment row comes
  from archived `high_extend_mom.cpp` output, not a closed form.

A tick-free closed form needs, at minimum: (1) the ordered price transcribed as
Lean, (2) endpoint moments as a closed form (or the 2.9 MB moment rows), and
(3) exact-rational reproduction of the review's float `min` and `ceil`, checked
cell by cell.

So this draft keeps the 5,694 tick literals at their minimum and proves everything
else in closed form. Re-admitting a literal (even a smaller one) is a maintainer
decision.

## What is proved

- `endTicks : Nat -> Nat -> Nat -> Nat -> Nat`, a guarded lookup; out-of-range
  indices give 0.
- `endPrice w k n j m = (endTicks k n j m : Rat) / (2 ^ 20 * w)`.
- `rowPrice (hW : w != 0)`: the weight cancels; the proof never unfolds `endTicks`,
  so it holds for any tick function.
- `endTotal : sum over cells of rowTotal = 9449444`, by `decide +kernel` (adds no
  axiom, unlike `native_decide`).

Both theorems depend only on [propext, Classical.choice, Quot.sound]. No `sorry`.

## Verification (independent)

1. Data: `verify_ticks.py` rebuilds the table two ways (assert-unique map vs the
   original generator's `Counter +=` aggregation). Result: 5,694 unique cells, zero
   duplicates, 0 diffs, total 9,449,444 ticks, valid index ranges, byte-identical
   regeneration (sha256 `1a0f7d12...7bc8`).
2. Build: `lake env lean Uniform2754HighEndpointTicks.lean` exits 0; both theorems
   carry exactly [propext, Classical.choice, Quot.sound].

Regenerate the table:

    python -I gen_ticks.py <CarrierStopEnd.csv> Uniform2754HighEndpointTicks.lean

## Integration

The module is namespace-compatible with the repo's `Uniform2754HighEndpoint*`
family. To integrate, move `Uniform2754HighEndpointTicks.lean` into `src/`; the
importer `Uniform2754HighEndpointGlue` picks up `endTicks` (probed, exit 0). The
full closure is 2,015 modules and was not rebuilt here.

`Uniform2754HighEndpointTicks.PLAN.md` is the working report behind this package.

## Status

Proposal for review. Pull request held pending maintainer direction on re-admitting
the (smaller) literal.
