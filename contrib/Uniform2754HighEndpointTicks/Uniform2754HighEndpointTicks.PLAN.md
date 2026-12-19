# Plan / report: closed-form replacement for `Uniform2754HighEndpointTicks`

Date: 2026-12-19. Repo: `C:/Temp/vibin/fafo/ringgolf` (read-only; nothing in it was changed or committed).

## 1. The crux: is `used` computable in Lean? **No.**

`usedTicks = 1 + ceil(used * 1025 * 1024)` with `used = min(projected, ordered)`, one value per cell.
I traced both branches:

| branch | cells (of 5,694) | Lean status |
|---|---:|---|
| ordered (`used == ordered`) | 2,433 | **Not in Lean.** `Uniform2754HighEndpointLink.lean` leaves the review's ordered price `O` abstract (`OrderedSound`): "its model, `EndReview.end` with the 79 x 79 `sig` and the `generators` sums, is not transcribed". Bram's open question about the `2^js[-1]` factor is about this term. |
| projected (`used == projected`) | 3,261 | **Formula in Lean, inputs are data.** `Link.reviewProjected` and `WorkerPriceTable.num/den/check` encode the formula, but the moment row `M` comes from `high_extend_mom.cpp` (archived output). It lives in the 24 excluded `Uniform2754WorkerPriceTableRows*` modules (2,939,378 bytes). `WorkerPriceTable.check` only proves `projected-price ≤ (endTicks-1)/2^20`, a bound, not an equation that defines the ticks. |

Counts come from `data/Uniform2754ChainRepairPhysicalCarrierStopEnd.csv`. Every row satisfies
`usedTicks == 1 + ceil(used*1025*1024)` exactly, both on the float and on the exact decimal string
(0 mismatches). Over the contract cells the column sums to **9,449,444**, which matches the importer.

So the per-cell ticks cannot be derived from existing Lean definitions. A tick-free closed form
needs, at minimum:
1. a Lean transcription of the ordered model `O` (`EndReview.end`: the 79x79 `sig`, the `generators` sums, and a decision on `2^js[-1]`), and
2. either the endpoint moments as a closed form (from the true endpoint process, per Link's "intended proof route") or the 2.9 MB moment rows brought back, and
3. exact-rational reproduction of the review's float `min` and `ceil`. The `used` values are doubles, so an exact rational could land on the other side of a `ceil` boundary in some cells. This would have to be checked cell by cell.

That is a formalisation project, not a table rewrite. I did not fabricate any of it.

## 2. What the draft does instead (largest proven fragment)

`Uniform2754HighEndpointTicks.lean` splits the module into a closed-form layer and one irreducible
data literal:

* **Data (only this):** `ticksTable : List (List (List (List ℕ)))`, the published `usedTicks`
  column indexed `[k][n-29][j-26][m]`, with trailing zeros dropped. These are the generator's own
  input numbers; nothing is recomputed or invented.
* **Closed form, independent of the data:**
  * `endTicks k n j m`: guarded lookup; out-of-range indices give 0.
  * `endPrice w k n j m := (endTicks k n j m : ℚ) / (2 ^ 20 * w)`, the generator's relaxed price.
  * `rowTotal k n j := ∑ m : Fin 9, endTicks k n j m.val`.
  * `cells := Icc 0 2 ×ˢ Icc 29 77 ×ˢ Icc 26 35`.
  * `rowPrice (hW : w ≠ 0)`: the weight cancels. The proof (`simp only [...]; field_simp`) never unfolds `endTicks`, so it holds for any tick function.
  * `endTotal : ∑ c ∈ cells, rowTotal c.1 c.2.1 c.2.2 = 9449444`, proved by `decide +kernel` (the same tactic `WorkerPriceTable` already uses; it adds no axiom, unlike `native_decide`).

Size: **19,442 bytes, against 52,306** for the excluded module (−63%). The generator is
`workers/drafts/gen_ticks.py` plus `Ticks.template.lean`; it is deterministic, regenerated
byte-identical, sha256 `1a0f7d12…7bc8`.

### Contract coverage: all four importers

| importer | uses | status |
|---|---|---|
| `Uniform2754HighEndpointGlue` | `endPrice`, `rowTotal`, `cells`, `endTotal`, `rowPrice` | **built against the draft, passes** |
| `Uniform2754HighEndpointFine` | `endPrice`, `rowTotal`, `rowPrice` (as Glue) | not built (closure needs the 128 GiB host, per Glue's docstring) |
| `Uniform2754HighEndpointLink` | `endTicks : ℕ→ℕ→ℕ→ℕ→ℕ`; `unfold EndTable.endPrice` must give `t / (2^20 * w)` | its exact unfold + `le_endPrice_of_weighted` step was reproduced in a probe and passes; the full closure is 2,015 modules, not built |
| `Uniform2754WorkerPriceTable` | computable `endTicks` under `decide +kernel` | kernel evaluation was probed and passes; the full build is blocked by another excluded table, `Uniform2754HighEndpointMarkers` |

## 3. Verification (real runs)

1. Standalone: `lake env lean drafts/Uniform2754HighEndpointTicks.lean` gave **exit 0**, wall 963 s on a cold Mathlib load running alongside a 575 s bare-`import Mathlib` probe, so nearly all of that time is the import. Output:
   `rowPrice depends on axioms: [propext, Classical.choice, Quot.sound]`,
   `endTotal depends on axioms: [propext, Classical.choice, Quot.sound]`.
2. Against the importer: copied to `src/`, ran `lake env python tools/build.py Uniform2754HighEndpointGlue`.
   Result: "2 modules … Checking Uniform2754HighEndpointTicks … Checking Uniform2754HighEndpointGlue",
   `loadTicks` / `endpointTotalBy` depend only on `[propext, Classical.choice, Quot.sound]`, **exit 0, wall 77 s**
   (Mathlib warm). The `src/` copy was then moved back out, and `git status` matches the session start.
3. Probe (`drafts/ProbeTicks.lean`, the draft plus examples), **exit 0, wall 44 s**:
   * `decide +kernel` checks 5 cells against the CSV exactly (`endTicks 0 29 26 0 = 267364`, …, `endTicks 2 77 35 3 = 2`) plus 3 out-of-range zeros;
   * the WorkerPriceTable-style `List.range/all/map … sum` on `endTicks`, and `rowTotal 0 29 26 = 895436`;
   * Link's `unfold endPrice; exact le_endPrice_of_weighted hw h`.
   (A first probe run failed on a bound I had guessed wrong, `≤ 300000`; the kernel correctly
   rejected it because class 8 of that row is 576,999. That was a bug in the probe, not the draft.)

Peak memory was not measured. Side effect: `tools/build.py` left cached oleans for these two modules
in `.build/`, which is gitignored.

## 4. Remaining gap / next steps

* To reach a true closed form: transcribe `O` (the ordered branch, 2,433 cells) and supply the
  endpoint moments (projected branch, 3,261 cells), then prove that the exact-rational `min` and
  `ceil` reproduce the published ticks. Until then the 5,694 tick literals stay as data. This draft
  keeps that data at its minimum and proves everything else in closed form.
* To land the draft: run the full check of `Fine` / `Link` on the 128 GiB host, then remove the
  `Uniform2754HighEndpointTicks` row from `tables/EXCLUDED.csv` and add the module to the lakefile
  globs (`build.py --lake-globs`). This needs a maintainer decision because it re-admits a (smaller)
  literal table; it was not done here.
