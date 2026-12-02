import Complexity.Noisy
import Complexity.Dynamics
import Complexity.Instances.Causal

/-!
# Levels: when a coarse description has a law of its own

The library had coarse-graining (`DescSystem.push`, `Instances/CoarseGraining.lean`,
`Symmetry.micro_eq_macro_add_log`) and dynamics (`Dynamics.lean`, `Noisy.lean`) but nothing
that puts the two together. Most formal accounts of emergence start exactly there: with a
map `π` from microstates to macrostates and a law of motion, and the question whether the
macrostates have a law of their own. This file states that question in the library's terms
and proves the first layer of answers. It does not define "emergent".

A **level** is a map `π : X → Y`.

**Deterministic systems.**

* `Closed f π` – the level is closed under the law `f`: the macrostate now fixes the
  macrostate next. Equivalently there is a law `g` on macrostates with `π ∘ f = g ∘ π`
  (`closed_iff_exists_semiconj`); in Mathlib's words, `π ∘ f` factors through `π`
  (`closed_iff_factorsThrough`). Closed levels stack (`Closed.comp`, `closed_comp_iff`) and
  combine (`Closed.prodMk`).
* `closed_of_injective`, `closed_const` – **closure is not emergence**: the finest and the
  coarsest level are closed under every law.
* `future f π x` – the macrostates `x` will pass through. The futures are a closed level
  (`future_closed`), and the coarsest closed level from which `π` can be read
  (`future_coarsest`).
* `closed_iff_future`, `closed_iff_ncard` – a level is closed exactly when microstates that
  look alike now look alike for ever; with finitely many futures, exactly when the number
  of futures equals the number of values. (Without finiteness the count version is false:
  both counts are then `0`.)
* `Machine`, `machine_K_eq_ncard`, `machine_K_eq_encard` – the least number of states of a
  machine (states, a law, a readout) that reports the observable is its number of futures,
  infinite if there are infinitely many. It is written as a `K` with machines as
  descriptions and states as cost, but the object described is a single point and no law
  of the library applies to it: it is a count. `Instances/Causal.lean` has the same count
  for statistics of the past sufficient for the *whole future*, without a law
  (`machine_K_eq_model_K`). Not proved: that the smallest machine is unique.
* `swap2_xor_semiconj`, `swap2_fst_not_closed`, `swap2_fst_futures`, `flip2_fst_semiconj` –
  witnesses: for two bits that swap, "do they differ" is closed (it is conserved), and "the
  first bit" is not: it takes 2 values and has 4 futures, so the smallest machine for it
  has two more states than it has values, one hidden bit. `flip2` has a closed level whose
  law moves.
* `K_level_iterate_le`, `K_level_iterate_le_micro`, `iterate_push_eq`,
  `swap2_level_bound_fails` – describe the macrostate `t` steps ahead by a microstate and a
  time. In general that costs at most the present microstate plus `log t`; at a closed
  level, at most the cheapest microstate *of the present macrostate* plus `log t`; and the
  second bound fails for the unclosed level of `swap2` (`1` against a true price of at
  least `10`). These are upper bounds. Nothing here bounds the saving from below, and
  `Symmetry.micro_eq_macro_add_log` (about `log₂ W` between a typical microstate and its
  macrostate) is a theorem about the universal prefix machine, for which the iterate bound
  itself is false (`Limits.not_iterate_bound_kolmogorov`). So "a closed level saves about
  `log₂ W` bits" is **not** proved. The level's own law adds no descriptions
  (`iterate_push_eq`).

**Noisy systems** (hops are row-stochastic matrices, as in `Noisy.lean`).

* `Lumpable P π`, `IsLump P π Q`, `lump` – the row-sum criterion of Kemeny and Snell's
  theorem on strong lumpability, taken as the definition: the chance of landing in each
  block is the same from every member of a block. Then the level has a law `Q`
  (`Lumpable.isLump`), which is a hop (`lump_mem`, `IsLump.mem`), and the law of a chain is
  the chain of the laws (`isLump_chain`, `IsLump.pow`). This is about the distribution at
  each depth; that the sequence of macrostates is a Markov chain is not proved. For hops
  that are functions the criterion is `Closed` (`isLump_detHop_iff`,
  `lumpable_detHop_iff`).
* `IsLump.prob_pre`, `IsLump.advantage_eq`, `IsLump.advantage_le`, `IsLump.contracts` –
  **a level tells apart no more than the microstates do**, in the worst case: every test
  at the level is a test of the microstate, so if no test tells two inputs of the hop apart
  with advantage above `c`, none at the level tells their macrostates apart with more.
  When every macrostate occurs this is the one-hop constant of the law; otherwise it is
  not (`lump_not_contracts`).
* `level_survives` – but a level can outlast everything finer: if its law is a function
  `g`, inputs whose macrostates `g` keeps apart are told apart with certainty at every
  depth, whatever the noise inside the blocks.
* `const_of_contracts`, `const_of_pow_contracts` – its contrapositive: under a hop with
  worst one-hop advantage `c < 1`, a deterministic law of a level sends the macrostates of
  any two inputs to one. (The hypothesis already says that nothing whatever is told apart
  with certainty.)
* `detail_dies`, `through_contracts`, `through_contracts_lower`, `advantage_through_le` –
  for a hop that reads its input only at the level (`collect π * R`): two inputs with the
  same macrostate cannot be told apart after one hop; the chain's constant after `n + 1`
  hops is at most its level's after `n`; and, when every macrostate occurs, the level's
  after `n` is at most the chain's after `n`. So the chain forgets no slower than its level
  one hop late and no faster than its level. Both ends occur.
* `coin`, `coin_keeps_level`, `coin_loses_detail`, `coin_le_half`, `coin_not_contracts` –
  a witness for `level_survives` and `detail_dies`: keep the first of two bits and replace
  the second by a fair coin. No input is passed on unchanged more than half the time; the
  first bit is told apart with certainty at every depth; the second cannot be told apart
  at all after one hop; and the worst-case constant of `Noisy.advantage_le_of_contracts`
  is `1`, so that bound says nothing here. (Its level is conserved: the law is the
  identity.)
* `echo`, `echo_not_contracts`, `echo_level_contracts`, `echo_advantage_le` – a witness for
  the bound through the level with a constant below `1`: the hop's own constant is `1`,
  its level's is `4 / 5`, and after `n + 1` hops no test has advantage above `(4 / 5) ^ n`.

**What is known and what is not claimed.** The mathematics is standard and none of it is
new. Closure is semiconjugacy (a factor map; the substitution property of Hartmanis and
Stearns; bisimulation; the commutation condition of Israeli and Goldenfeld for cellular
automata). That the futures are the coarsest closed refinement, with the least number of
states, is two halves of Moore's and Nerode's minimisation for machines without input;
Shalizi and Moore (2003) and Rosas et al. (2024) state the stochastic version and read it
as a statement about emergence. The lumpability criterion is from Kemeny and Snell,
Theorem 6.3.2; that a projection cannot increase total variation is Levin, Peres and
Wilmer, Lemma 7.10. No mechanised strong lumpability was found
in Lean; Isabelle's `Markov_Models` has the corresponding statement on trace measures.

Not here: any measure of *how much* a level gains (Shalizi's predictive efficiency, Hoel's
effective information, the information-decomposition criteria of Rosas et al.); weak
lumpability; approximate closure, which is the generic case, exact lumpability being rare
(Gurvits and Ledoux); the coarsest lumpable refinement; which functions of the start remain
distinguishable for ever in a general finite chain (the cyclic classes); and anything
about systems of many parts. `Contracts` bounds a difference of probabilities of one set,
which is half of Mathlib's `MeasureTheory.tvDist`.
-/

namespace Complexity

namespace Emergence

open Function

/-! ### Closed levels of a deterministic system -/

section Deterministic

variable {X Y Z S T : Type*}

/-- The level `π` is **closed** under the law `f`: the macrostate now determines the
macrostate next. Two microstates that look the same at this level still look the same one
step later. -/
def Closed (f : X → X) (π : X → Y) : Prop := ∀ ⦃x x'⦄, π x = π x' → π (f x) = π (f x')

/-- In Mathlib's vocabulary: the next macrostate factors through the present one. -/
theorem closed_iff_factorsThrough {f : X → X} {π : X → Y} :
    Closed f π ↔ FactorsThrough (π ∘ f) π := Iff.rfl

/-- …or: the partition into macrostates is finer than its own pull-back along the law. -/
theorem closed_iff_ker_le {f : X → X} {π : X → Y} :
    Closed f π ↔ Setoid.ker π ≤ Setoid.comap f (Setoid.ker π) :=
  ⟨fun h _ _ hx => h hx, fun h _ _ hx => h hx⟩

/-- A level with a law of its own is closed. -/
theorem Closed.of_semiconj {f : X → X} {π : X → Y} {g : Y → Y} (h : Semiconj π f g) :
    Closed f π := fun x x' hx => by rw [h.eq, h.eq, hx]

/-- **A closed level has a law of its own**: a map `g` on macrostates with
`π (f x) = g (π x)`. -/
theorem Closed.exists_semiconj {f : X → X} {π : X → Y} (h : Closed f π) :
    ∃ g : Y → Y, Semiconj π f g := by
  classical
  refine ⟨fun y => if hy : ∃ x, π x = y then π (f hy.choose) else y, fun x => ?_⟩
  have hy : ∃ x', π x' = π x := ⟨x, rfl⟩
  show π (f x) = if hy : ∃ x', π x' = π x then π (f hy.choose) else π x
  rw [dite_eq_left hy]
  exact (h hy.choose_spec).symm

theorem closed_iff_exists_semiconj {f : X → X} {π : X → Y} :
    Closed f π ↔ ∃ g : Y → Y, Semiconj π f g :=
  ⟨Closed.exists_semiconj, fun ⟨_, h⟩ => Closed.of_semiconj h⟩

/-- The law of a level is unique on the macrostates that occur. -/
theorem semiconj_unique {f : X → X} {π : X → Y} {g g' : Y → Y} (h : Semiconj π f g)
    (h' : Semiconj π f g') (x : X) : g (π x) = g' (π x) := by rw [← h.eq, ← h'.eq]

/-- The macro-law run for `t` steps is the micro-law run for `t` steps, seen at the level. -/
theorem level_iterate {f : X → X} {π : X → Y} {g : Y → Y} (h : Semiconj π f g) (t : ℕ)
    (x : X) : π (f^[t] x) = g^[t] (π x) := (h.iterate_right t).eq x

/-- A closed level stays closed over any number of steps. -/
theorem Closed.iterate {f : X → X} {π : X → Y} (h : Closed f π) (t : ℕ) : Closed f^[t] π := by
  induction t with
  | zero => exact fun _ _ hx => hx
  | succ t ih =>
    intro x x' hx
    rw [iterate_succ_apply, iterate_succ_apply]
    exact ih (h hx)

/-- **Levels stack.** A closed level of the law of a closed level is a closed level of the
original system. -/
theorem Closed.comp {f : X → X} {π : X → Y} {g : Y → Y} {ρ : Y → Z} (hπ : Semiconj π f g)
    (hρ : Closed g ρ) : Closed f (ρ ∘ π) := fun x x' hx => by
  show ρ (π (f x)) = ρ (π (f x'))
  rw [hπ.eq, hπ.eq]
  exact hρ hx

/-- Exactly: a level of a level is closed for the original system iff it is closed under
the law of the lower level *on the macrostates that occur*. (`Closed.comp` asks for more:
closure on all of `Y`, including macrostates no microstate has.) -/
theorem closed_comp_iff {f : X → X} {π : X → Y} {g : Y → Y} {ρ : Y → Z} (hπ : Semiconj π f g) :
    Closed f (ρ ∘ π) ↔ ∀ x x', ρ (π x) = ρ (π x') → ρ (g (π x)) = ρ (g (π x')) := by
  constructor
  · intro h x x' hx
    have := h (x := x) (x' := x') hx
    simpa [hπ.eq] using this
  · intro h x x' hx
    show ρ (π (f x)) = ρ (π (f x'))
    rw [hπ.eq, hπ.eq]
    exact h x x' hx

/-- Two closed levels taken together are a closed level. -/
theorem Closed.prodMk {f : X → X} {π : X → Y} {ρ : X → Z} (hπ : Closed f π) (hρ : Closed f ρ) :
    Closed f fun x => (π x, ρ x) := fun x x' hx => by
  have h1 : π x = π x' := congrArg Prod.fst hx
  have h2 : ρ x = ρ x' := congrArg Prod.snd hx
  show (π (f x), ρ (f x)) = (π (f x'), ρ (f x'))
  rw [hπ h1, hρ h2]

/-- **Closure alone is not emergence.** The finest level is closed under every law. -/
theorem closed_of_injective (f : X → X) {π : X → Y} (hπ : Injective π) : Closed f π :=
  fun x x' hx => by rw [hπ hx]

/-- And so is the coarsest. -/
theorem closed_const (f : X → X) (y : Y) : Closed f fun _ : X => y := fun _ _ _ => rfl

/-! ### What an observable has to remember -/

/-- The **future** of the microstate `x` as seen at the level `π`: the macrostates it will
pass through. -/
def future (f : X → X) (π : X → Y) (x : X) : ℕ → Y := fun t => π (f^[t] x)

@[simp] theorem future_zero (f : X → X) (π : X → Y) (x : X) : future f π x 0 = π x := rfl

theorem future_step (f : X → X) (π : X → Y) (x : X) :
    future f π (f x) = fun t => future f π x (t + 1) := by
  funext t
  show π (f^[t] (f x)) = π (f^[t + 1] x)
  rw [iterate_succ_apply]

/-- Futures form a closed level: its law drops the first entry. -/
theorem future_semiconj (f : X → X) (π : X → Y) :
    Semiconj (future f π) f fun u t => u (t + 1) := future_step f π

theorem future_closed (f : X → X) (π : X → Y) : Closed f (future f π) :=
  Closed.of_semiconj (future_semiconj f π)

/-- **The futures are the coarsest closed level from which `π` can be read.** Any closed
level `ρ` that determines `π` determines the whole future of `π`. -/
theorem future_coarsest {f : X → X} {π : X → Y} {ρ : X → Z} (hρ : Closed f ρ)
    (hπ : ∀ x x', ρ x = ρ x' → π x = π x') {x x' : X} (h : ρ x = ρ x') :
    future f π x = future f π x' := funext fun t => hπ _ _ (hρ.iterate t h)

/-- **A level is closed exactly when it is its own memory**: microstates that look the
same now look the same for ever. -/
theorem closed_iff_future {f : X → X} {π : X → Y} :
    Closed f π ↔ ∀ x x', π x = π x' → future f π x = future f π x' := by
  refine ⟨fun h x x' hx => future_coarsest h (fun _ _ => id) hx, fun h x x' hx => ?_⟩
  have := congrFun (h x x' hx) 1
  simpa [future] using this

/-- A **machine** for the observable `π` of the law `f`: a set of states with a law of its
own, tracking the system, from which `π` can be read at every time. -/
structure Machine (f : X → X) (π : X → Y) (S : Type*) where
  /-- The state the machine is in when the system is in `x`. -/
  state : X → S
  /-- The machine's own law. -/
  step : S → S
  /-- What the machine reports. -/
  out : S → Y
  /-- The machine keeps track of the system. -/
  state_step : ∀ x, state (f x) = step (state x)
  /-- Its report is the observable. -/
  out_state : ∀ x, out (state x) = π x

/-- The futures, with the shift as their law, are a machine. -/
def futureMachine (f : X → X) (π : X → Y) : Machine f π (Set.range (future f π)) where
  state x := ⟨future f π x, x, rfl⟩
  step u := ⟨fun t => u.1 (t + 1), by
    obtain ⟨x, hx⟩ := u.2
    exact ⟨f x, by rw [future_step, hx]⟩⟩
  out u := u.1 0
  state_step x := Subtype.ext (future_step f π x)
  out_state _ := rfl

/-- Rename the states of a machine. -/
def Machine.congr {f : X → X} {π : X → Y} (M : Machine f π S) (e : S ≃ T) : Machine f π T where
  state x := e (M.state x)
  step s := e (M.step (e.symm s))
  out s := M.out (e.symm s)
  state_step x := by simp [M.state_step]
  out_state x := by simp [M.out_state]

/-- What a machine will report is fixed by its state. -/
theorem Machine.future_eq {f : X → X} {π : X → Y} (M : Machine f π S) (x : X) :
    future f π x = fun t => M.out (M.step^[t] (M.state x)) := by
  funext t
  have h : Semiconj M.state f M.step := M.state_step
  show π (f^[t] x) = _
  rw [← (h.iterate_right t).eq x, M.out_state]

/-- Every machine tells apart microstates with different futures. -/
theorem Machine.refines {f : X → X} {π : X → Y} (M : Machine f π S) {x x' : X}
    (h : M.state x = M.state x') : future f π x = future f π x' := by
  rw [M.future_eq, M.future_eq, h]

/-- So a machine has at least as many states as the observable has futures. -/
theorem Machine.ncard_future_le {f : X → X} {π : X → Y} [Finite S] (M : Machine f π S) :
    (Set.range (future f π)).ncard ≤ Nat.card S := by
  have hsub : Set.range (future f π) ⊆
      Set.range fun s : S => fun t => M.out (M.step^[t] s) := by
    rintro _ ⟨x, rfl⟩
    exact ⟨M.state x, (M.future_eq x).symm⟩
  calc (Set.range (future f π)).ncard
      ≤ (Set.range fun s : S => fun t => M.out (M.step^[t] s)).ncard :=
        Set.ncard_le_ncard hsub (Set.finite_range _)
    _ = ((fun s : S => fun t => M.out (M.step^[t] s)) '' Set.univ).ncard := by
        rw [Set.image_univ]
    _ ≤ (Set.univ : Set S).ncard := Set.ncard_image_le Set.finite_univ
    _ = Nat.card S := Set.ncard_univ S

/-- Machines as descriptions of an observable; the cost of a machine is its number of
states. -/
def machineSystem (f : X → X) (π : X → Y) : DescSystem (Σ n : ℕ, Machine f π (Fin n)) Unit ℕ∞ where
  cost d := d.1
  realizes _ _ := True

/-- **The smallest machine for an observable has one state per future.** With machines as
descriptions and states as cost, the complexity of an observable of a deterministic system
is the number of distinct futures it has. -/
theorem machine_K_eq_ncard (f : X → X) (π : X → Y) (hfin : (Set.range (future f π)).Finite) :
    (machineSystem f π).K () = (Set.range (future f π)).ncard := by
  apply le_antisymm
  · have : Finite (Set.range (future f π)) := hfin
    let e : Set.range (future f π) ≃ Fin (Set.range (future f π)).ncard :=
      Finite.equivFin (Set.range (future f π))
    exact (machineSystem f π).K_le_cost (d := ⟨_, (futureMachine f π).congr e⟩) trivial
  · refine (machineSystem f π).le_K_iff.2 fun d _ => ?_
    show ((Set.range (future f π)).ncard : ℕ∞) ≤ (d.1 : ℕ∞)
    have := d.2.ncard_future_le
    rw [Nat.card_fin] at this
    exact_mod_cast this

/-- An observable has at least as many futures as values. -/
theorem ncard_range_le_future (f : X → X) (π : X → Y)
    (hfin : (Set.range (future f π)).Finite) :
    (Set.range π).ncard ≤ (Set.range (future f π)).ncard := by
  have : Set.range π = (fun u : ℕ → Y => u 0) '' Set.range (future f π) := by
    rw [← Set.range_comp]
    rfl
  rw [this]
  exact Set.ncard_image_le hfin

/-- **Closed means no hidden memory.** An observable with finitely many futures is a closed
level exactly when it has as many futures as values: when the smallest machine that reports
it needs no state beyond the report itself. -/
theorem closed_iff_ncard {f : X → X} {π : X → Y} (hfin : (Set.range (future f π)).Finite) :
    Closed f π ↔ (Set.range (future f π)).ncard = (Set.range π).ncard := by
  have hr : Set.range π = (fun u : ℕ → Y => u 0) '' Set.range (future f π) := by
    rw [← Set.range_comp]
    rfl
  constructor
  · intro h
    rw [hr]
    refine (Set.InjOn.ncard_image ?_).symm
    rintro _ ⟨x, rfl⟩ _ ⟨x', rfl⟩ hx
    exact closed_iff_future.1 h x x' hx
  · intro h
    rw [hr] at h
    have hinj := Set.injOn_of_ncard_image_eq h.symm hfin
    exact closed_iff_future.2 fun x x' hx => hinj ⟨x, rfl⟩ ⟨x', rfl⟩ hx

/-- A machine is in particular a sufficient statistic for the future, in the sense of
`Instances/Causal.lean`; the machine adds the law that the review note there says a model
lacks. -/
def Machine.toModel {f : X → X} {π : X → Y} {n : ℕ} (M : Machine f π (Fin n)) :
    Causal.Model (future f π) n where
  state := M.state
  readout s := fun t => M.out (M.step^[t] s)
  sound x := (M.future_eq x).symm

/-- With infinitely many futures no finite machine reports the observable. -/
theorem machine_K_eq_top (f : X → X) (π : X → Y) (hinf : ¬ (Set.range (future f π)).Finite) :
    (machineSystem f π).K () = ⊤ := by
  refine top_unique ((machineSystem f π).le_K_iff.2 fun d _ => ?_)
  exfalso
  apply hinf
  refine (Set.finite_range fun s : Fin d.1 => fun t => d.2.out (d.2.step^[t] s)).subset ?_
  rintro _ ⟨x, rfl⟩
  exact ⟨d.2.state x, (d.2.future_eq x).symm⟩

/-- The same with no finiteness hypothesis: the least number of states is the number of
futures, infinite if there are infinitely many. -/
theorem machine_K_eq_encard (f : X → X) (π : X → Y) :
    (machineSystem f π).K () = (Set.range (future f π)).encard := by
  by_cases hfin : (Set.range (future f π)).Finite
  · rw [machine_K_eq_ncard f π hfin, hfin.cast_ncard_eq]
  · rw [machine_K_eq_top f π hfin, Set.Infinite.encard_eq hfin]

/-- The smallest machine is no larger than the smallest sufficient statistic *for the whole
future*. That statistic already determines every later macrostate, which is why asking for
a law costs no states; a statistic sufficient for `π` alone can be smaller
(`swap2_fst_futures`). -/
theorem machine_K_eq_model_K (f : X → X) (π : X → Y) :
    (machineSystem f π).K () = (Causal.modelSystem (future f π)).K () := by
  by_cases hfin : (Set.range (future f π)).Finite
  · rw [machine_K_eq_ncard f π hfin, Causal.K_eq_ncard _ hfin]
  · have h2 : (Causal.modelSystem (future f π)).K () = ⊤ := by
      refine top_unique ((Causal.modelSystem (future f π)).le_K_iff.2 fun d _ => ?_)
      exfalso
      apply hfin
      refine (Set.finite_range d.2.readout).subset ?_
      rintro _ ⟨x, rfl⟩
      exact ⟨d.2.state x, d.2.sound x⟩
    rw [machine_K_eq_top f π hfin, h2]

/-! ### A witness: one conserved level, one observable with hidden memory -/

/-- Swap two bits. -/
def swap2 : Bool × Bool → Bool × Bool := fun x => (x.2, x.1)

/-- Whether the two bits differ is a closed level of the swap; its law is "stay". -/
theorem swap2_xor_semiconj : Semiconj (fun x : Bool × Bool => xor x.1 x.2) swap2 id := by
  rintro ⟨a, b⟩
  cases a <;> cases b <;> rfl

/-- The first bit is not: what it will be next is not fixed by what it is now. -/
theorem swap2_fst_not_closed : ¬ Closed swap2 (Prod.fst : Bool × Bool → Bool) := fun h => by
  have := h (x := (true, true)) (x' := (true, false)) rfl
  simp [swap2] at this

/-- The first bit takes two values and has four futures: a machine that reports it must
carry one more bit than it reports. -/
theorem swap2_fst_futures :
    (Set.range (future swap2 (Prod.fst : Bool × Bool → Bool))).ncard = 4 ∧
      (Set.range (Prod.fst : Bool × Bool → Bool)).ncard = 2 := by
  constructor
  · have hinj : Injective (future swap2 (Prod.fst : Bool × Bool → Bool)) := by
      intro x x' h
      have h0 := congrFun h 0
      have h1 := congrFun h 1
      exact Prod.ext h0 h1
    rw [← Set.image_univ, Set.ncard_image_of_injective _ hinj, Set.ncard_univ]
    simp
  · rw [Set.range_eq_univ.2 Prod.fst_surjective, Set.ncard_univ]
    simp

/-- A level that is neither the finest nor the coarsest and whose law moves: flip the
first bit, and keep the second only if the first was set. The first bit is a closed level
with law "flip". -/
def flip2 : Bool × Bool → Bool × Bool := fun x => (!x.1, x.1 && x.2)

theorem flip2_fst_semiconj : Semiconj (Prod.fst : Bool × Bool → Bool) flip2 not := fun _ => rfl

/-! ### What closure does to the price of prediction -/

/-- Describing a macrostate by a present macrostate and a time, with the level's own law,
is the same description system as describing a microstate and a time with the micro-law and
then reading off the level. The law of a level buys no new descriptions. -/
theorem iterate_push_eq {D : Type*} (S : DescSystem D X ℕ∞) {f : X → X} {π : X → Y}
    {g : Y → Y} (h : Semiconj π f g) :
    Dynamics.iterate (S.push π) g = (Dynamics.iterate S f).push π := by
  have hr : (Dynamics.iterate (S.push π) g).realizes =
      ((Dynamics.iterate S f).push π).realizes := by
    funext d y
    refine propext ⟨?_, ?_⟩
    · rintro ⟨y0, ⟨x, hx, rfl⟩, rfl⟩
      exact ⟨f^[d.2] x, ⟨x, hx, rfl⟩, level_iterate h d.2 x⟩
    · rintro ⟨z, ⟨x, hx, rfl⟩, rfl⟩
      exact ⟨π x, ⟨x, hx, rfl⟩, (level_iterate h d.2 x).symm⟩
  have hc : (Dynamics.iterate (S.push π) g).cost = ((Dynamics.iterate S f).push π).cost := rfl
  cases h1 : Dynamics.iterate (S.push π) g
  cases h2 : (Dynamics.iterate S f).push π
  rw [h1, h2] at hr hc
  simp only at hr hc
  subst hr hc
  rfl

/-- **At a closed level the upper bound on the price of prediction drops to the
macrostate.** The macrostate `t` steps ahead, described by a microstate and a time, costs
at most the cheapest microstate *of the present macrostate* plus the time; without closure
the bound is the present microstate itself (`K_level_iterate_le_micro`). An upper bound
only: nothing here says the cheaper description is needed. -/
theorem K_level_iterate_le {D : Type*} (S : DescSystem D X ℕ∞) {f : X → X} {π : X → Y}
    (h : Closed f π) (x : X) (t : ℕ) :
    ((Dynamics.iterate S f).push π).K (π (f^[t] x)) ≤ (S.push π).K (π x) + Nat.size t := by
  rcases eq_or_ne ((S.push π).K (π x)) ⊤ with htop | htop
  · simp [htop]
  obtain ⟨d, ⟨x', hd, hx'⟩, hc⟩ := (S.push π).exists_cost_eq_K htop
  rw [← hc]
  exact ((Dynamics.iterate S f).push π).K_le_cost (d := (d, t))
    ⟨f^[t] x', ⟨x', hd, rfl⟩, h.iterate t hx'⟩

/-- Without closure: the present microstate and the time. -/
theorem K_level_iterate_le_micro {D : Type*} (S : DescSystem D X ℕ∞) (f : X → X) (π : X → Y)
    (x : X) (t : ℕ) :
    ((Dynamics.iterate S f).push π).K (π (f^[t] x)) ≤ S.K x + Nat.size t :=
  ((Dynamics.iterate S f).K_push_le π (f^[t] x)).trans (Dynamics.K_iterate_le S f x t)

/-- Name each pair of bits by itself; `(true, true)` is free and every other pair costs
`10`. -/
def swapCost : DescSystem (Bool × Bool) (Bool × Bool) ℕ∞ where
  cost d := if d = (true, true) then 0 else 10
  realizes d x := d = x

/-- **The drop needs closure.** For two bits that swap and the level "first bit", which is
not closed, the macrostate-priced bound is `1` and the true price is at least `10`. -/
theorem swap2_level_bound_fails :
    (swapCost.push Prod.fst).K ((true, false) : Bool × Bool).1 + Nat.size 1
      < ((Dynamics.iterate swapCost swap2).push Prod.fst).K (swap2^[1] (true, false)).1 := by
  have h1 : (swapCost.push Prod.fst).K ((true, false) : Bool × Bool).1 + Nat.size 1 ≤ 1 := by
    have : (swapCost.push Prod.fst).K ((true, false) : Bool × Bool).1 ≤ 0 :=
      (swapCost.push Prod.fst).K_le_cost (d := (true, true)) ⟨(true, true), rfl, rfl⟩
    have hs : Nat.size 1 = 1 := by decide
    rw [hs]
    calc _ ≤ (0 : ℕ∞) + ((1 : ℕ) : ℕ∞) := add_le_add this le_rfl
      _ = 1 := by simp
  have h2 : (10 : ℕ∞) ≤
      ((Dynamics.iterate swapCost swap2).push Prod.fst).K (swap2^[1] (true, false)).1 := by
    refine ((Dynamics.iterate swapCost swap2).push Prod.fst).le_K_iff.2 ?_
    rintro ⟨d, t⟩ ⟨z, ⟨x, hdx, hz⟩, hzf⟩
    have hd : d ≠ (true, true) := by
      rintro rfl
      have hx : x = (true, true) := hdx.symm
      subst hx
      have hfix : swap2^[t] (true, true) = (true, true) := Function.iterate_fixed rfl t
      have hz' : z = (true, true) := by rw [← hz]; exact hfix
      rw [hz'] at hzf
      simp [swap2] at hzf
    show (10 : ℕ∞) ≤ (if d = (true, true) then 0 else 10) + (Nat.size t : ℕ∞)
    rw [ite_eq_right hd]
    exact le_self_add
  exact lt_of_le_of_lt h1 (lt_of_lt_of_le (by norm_num) h2)

end Deterministic

/-! ### Levels of a noisy system -/

section Stochastic

open Matrix Finset Noisy

variable {α β γ : Type*} [Fintype α] [DecidableEq α] [Fintype β] [DecidableEq β]

/-- The matrix of the level `π`: row `x` puts all its weight on the macrostate of `x`. -/
def collect (π : α → β) : Matrix α β ℝ := of fun x b => if π x = b then 1 else 0

/-- The block of the macrostate `b`: the microstates the level sends to it. -/
def block (π : α → β) (b : β) : Finset α := univ.filter fun z => π z = b

/-- The microstates whose macrostate lies in `B`: a test at the level, read as a test of
the microstate. -/
def pre (π : α → β) (B : Finset β) : Finset α := univ.filter fun z => π z ∈ B

omit [DecidableEq α] [Fintype β] in
theorem mul_collect_apply (R : Matrix γ α ℝ) (π : α → β) (x : γ) (b : β) :
    (R * collect π) x b = ∑ z ∈ block π b, R x z := by
  simp [Matrix.mul_apply, collect, block, Finset.sum_filter]

omit [Fintype α] [DecidableEq α] in
theorem collect_mul_apply (π : α → β) (Q : Matrix β γ ℝ) (x : α) (c : γ) :
    (collect π * Q) x c = Q (π x) c := by
  simp [Matrix.mul_apply, collect]

omit [Fintype α] [DecidableEq α] in
theorem collect_mulVec (π : α → β) (g : β → ℝ) : collect π *ᵥ g = g ∘ π := by
  funext x
  simp [collect, mulVec, dotProduct]

/-- `Q` is **the law of the level `π`** under the hop `P`: the chance of landing in each
block depends only on the block one starts in, and is given by `Q`. In matrix form, first
`P` then the level is the same as first the level then `Q`. -/
def IsLump (P : Matrix α α ℝ) (π : α → β) (Q : Matrix β β ℝ) : Prop :=
  P * collect π = collect π * Q

omit [DecidableEq α] in
theorem isLump_iff {P : Matrix α α ℝ} {π : α → β} {Q : Matrix β β ℝ} :
    IsLump P π Q ↔ ∀ x b, prob P x (block π b) = Q (π x) b := by
  constructor
  · intro h x b
    have h' : P * collect π = collect π * Q := h
    rw [← collect_mul_apply π Q, ← h', mul_collect_apply]
    rfl
  · intro h
    show P * collect π = collect π * Q
    ext x b
    rw [mul_collect_apply, collect_mul_apply, ← h]
    rfl

/-- The hop `P` is **lumpable** along `π` (Kemeny and Snell's condition for strong
lumpability): two microstates in the same block have the same chance of landing in each
block. -/
def Lumpable (P : Matrix α α ℝ) (π : α → β) : Prop :=
  ∀ ⦃x x'⦄, π x = π x' → ∀ b, prob P x (block π b) = prob P x' (block π b)

omit [DecidableEq α] in
theorem IsLump.lumpable {P : Matrix α α ℝ} {π : α → β} {Q : Matrix β β ℝ} (h : IsLump P π Q) :
    Lumpable P π := fun x x' hx b => by rw [isLump_iff.1 h, isLump_iff.1 h, hx]

/-- The law of the level: block-to-block probabilities read off any member of the block.
Macrostates that do not occur stay put. -/
noncomputable def lump (P : Matrix α α ℝ) (π : α → β) : Matrix β β ℝ :=
  of fun b c => if h : ∃ x, π x = b then prob P h.choose (block π c) else if b = c then 1 else 0

omit [DecidableEq α] in
/-- **A lumpable hop has a law at the level.** -/
theorem Lumpable.isLump {P : Matrix α α ℝ} {π : α → β} (h : Lumpable P π) :
    IsLump P π (lump P π) := by
  refine isLump_iff.2 fun x b => ?_
  have hy : ∃ x', π x' = π x := ⟨x, rfl⟩
  show _ = if h : ∃ x', π x' = π x then prob P h.choose (block π b) else _
  rw [dite_eq_left hy]
  exact (h hy.choose_spec b).symm

omit [DecidableEq α] in
theorem lumpable_iff_exists_isLump {P : Matrix α α ℝ} {π : α → β} :
    Lumpable P π ↔ ∃ Q : Matrix β β ℝ, IsLump P π Q :=
  ⟨fun h => ⟨_, h.isLump⟩, fun ⟨_, h⟩ => h.lumpable⟩

omit [DecidableEq α] in
theorem sum_block (π : α → β) (v : α → ℝ) : ∑ b, ∑ z ∈ block π b, v z = ∑ z, v z :=
  Finset.sum_fiberwise univ π v

/-- The law of a level is again a hop. -/
theorem lump_mem {P : Matrix α α ℝ} (hP : P ∈ rowStochastic ℝ α) (π : α → β) :
    lump P π ∈ rowStochastic ℝ β := by
  have h0 := (mem_rowStochastic_iff_sum.1 hP).1
  have h1 := (mem_rowStochastic_iff_sum.1 hP).2
  refine mem_rowStochastic_iff_sum.2 ⟨fun b c => ?_, fun b => ?_⟩
  · simp only [lump, of_apply]
    split_ifs
    · exact Finset.sum_nonneg fun z _ => h0 _ z
    · norm_num
    · norm_num
  · simp only [lump, of_apply]
    split_ifs with h
    · exact (sum_block π fun z => P h.choose z).trans (h1 _)
    · simp

/-- The law of a level, when every macrostate occurs, is a hop whichever way it is given. -/
theorem IsLump.mem {P : Matrix α α ℝ} {π : α → β} {Q : Matrix β β ℝ} (h : IsLump P π Q)
    (hπ : Surjective π) (hP : P ∈ rowStochastic ℝ α) : Q ∈ rowStochastic ℝ β := by
  have h0 := (mem_rowStochastic_iff_sum.1 hP).1
  have h1 := (mem_rowStochastic_iff_sum.1 hP).2
  refine mem_rowStochastic_iff_sum.2 ⟨fun b c => ?_, fun b => ?_⟩
  · obtain ⟨x, rfl⟩ := hπ b
    rw [← isLump_iff.1 h]
    exact Finset.sum_nonneg fun z _ => h0 _ z
  · obtain ⟨x, rfl⟩ := hπ b
    simp only [← isLump_iff.1 h]
    exact (sum_block π fun z => P x z).trans (h1 _)

omit [DecidableEq α] in
/-- A test at the level, averaged after the hop, is the same test averaged after the law of
the level. -/
theorem IsLump.mulVec {P : Matrix α α ℝ} {π : α → β} {Q : Matrix β β ℝ} (h : IsLump P π Q)
    (g : β → ℝ) : P *ᵥ (g ∘ π) = (Q *ᵥ g) ∘ π := by
  have h' : P * collect π = collect π * Q := h
  rw [← collect_mulVec, mulVec_mulVec, h', ← mulVec_mulVec, collect_mulVec]

/-- **A test at the level is a test of the microstate.** The chance that the macrostate
lands in `B` is the chance that the microstate lands in one of the blocks of `B`. -/
theorem IsLump.prob_pre {P : Matrix α α ℝ} {π : α → β} {Q : Matrix β β ℝ} (h : IsLump P π Q)
    (x : α) (B : Finset β) : prob P x (pre π B) = prob Q (π x) B := by
  rw [prob_eq_mulVec, prob_eq_mulVec]
  have e : (fun z => if z ∈ pre π B then (1 : ℝ) else 0) =
      (fun b => if b ∈ B then (1 : ℝ) else 0) ∘ π := by
    funext z
    simp [pre]
  rw [e, h.mulVec]
  rfl

/-- **A level tells apart no more than the microstates do.** If no test tells two inputs of
the hop apart with advantage more than `c`, then no test at the level tells the macrostates
of two inputs apart with advantage more than `c`. A worst-case statement, about macrostates
that occur. -/
theorem IsLump.advantage_le {P : Matrix α α ℝ} {π : α → β} {Q : Matrix β β ℝ}
    (h : IsLump P π Q) {c : ℝ} (hc : Contracts c P) (x x' : α) (B : Finset β) :
    prob Q (π x) B - prob Q (π x') B ≤ c := by
  rw [← h.prob_pre, ← h.prob_pre]
  exact hc x x' _

/-- When every macrostate occurs, that is the one-hop constant of the law of the level. -/
theorem IsLump.contracts {P : Matrix α α ℝ} {π : α → β} {Q : Matrix β β ℝ} (h : IsLump P π Q)
    (hπ : Surjective π) {c : ℝ} (hc : Contracts c P) : Contracts c Q := by
  intro b b' B
  obtain ⟨x, rfl⟩ := hπ b
  obtain ⟨x', rfl⟩ := hπ b'
  exact h.advantage_le hc x x' B

/-- **"Every macrostate occurs" cannot be dropped** from `IsLump.contracts`: the rows that
`lump` gives to macrostates no microstate has are states of their own. A one-point system
contracts with `0`; seen through a level with an unused second value, its law does not
contract below `1`. -/
theorem lump_not_contracts : ∃ (P : Matrix Unit Unit ℝ) (π : Unit → Bool),
    P ∈ rowStochastic ℝ Unit ∧ Contracts 0 P ∧ IsLump P π (lump P π) ∧
      lump P π ∈ rowStochastic ℝ Bool ∧ ∀ c, Contracts c (lump P π) → 1 ≤ c := by
  have hP : (1 : Matrix Unit Unit ℝ) ∈ rowStochastic ℝ Unit := Submonoid.one_mem _
  refine ⟨1, fun _ => true, hP, ?_, Lumpable.isLump ?_, lump_mem hP _, ?_⟩
  · intro x x' A
    simp [prob]
  · intro x x' _ b
    rfl
  · intro c hc
    have := hc false true {false}
    simp [prob, lump, block] at this
    linarith

/-- **Levels survive chains.** If each hop has a law at the level, the chain of the hops
has the chain of the laws. -/
theorem isLump_chain {P : ℕ → Matrix α α ℝ} {π : α → β} {Q : ℕ → Matrix β β ℝ} (n : ℕ)
    (h : ∀ k < n, IsLump (P k) π (Q k)) : IsLump (chain P n) π (chain Q n) := by
  induction n with
  | zero =>
    show (1 : Matrix α α ℝ) * collect π = collect π * 1
    rw [Matrix.one_mul, Matrix.mul_one]
  | succ n ih =>
    have h1 : P n * collect π = collect π * Q n := h n (by omega)
    have h2 : chain P n * collect π = collect π * chain Q n := ih fun k hk => h k (by omega)
    show chain P n * P n * collect π = collect π * (chain Q n * Q n)
    rw [Matrix.mul_assoc, h1, ← Matrix.mul_assoc, h2, Matrix.mul_assoc]

omit [Fintype β] [DecidableEq β] in
theorem chain_const (P : Matrix α α ℝ) (n : ℕ) : chain (fun _ => P) n = P ^ n := by
  induction n with
  | zero => rfl
  | succ n ih =>
    show chain (fun _ => P) n * P = _
    rw [ih, pow_succ]

theorem IsLump.pow {P : Matrix α α ℝ} {π : α → β} {Q : Matrix β β ℝ} (h : IsLump P π Q)
    (n : ℕ) : IsLump (P ^ n) π (Q ^ n) := by
  rw [← chain_const, ← chain_const]
  exact isLump_chain n fun _ _ => h

/-- After any number of hops, the advantage of a test at the level is the advantage of a
test of the microstate. -/
theorem IsLump.advantage_eq {P : Matrix α α ℝ} {π : α → β} {Q : Matrix β β ℝ}
    (h : IsLump P π Q) (n : ℕ) (x x' : α) (B : Finset β) :
    prob (Q ^ n) (π x) B - prob (Q ^ n) (π x') B
      = prob (P ^ n) x (pre π B) - prob (P ^ n) x' (pre π B) := by
  rw [(h.pow n).prob_pre, (h.pow n).prob_pre]

/-! ### The deterministic case -/

omit [Fintype α] in
theorem prob_detHop (f : α → α) (x : α) (A : Finset α) :
    prob (detHop f) x A = if f x ∈ A then 1 else 0 := by
  simp [prob, detHop]

/-- For hops that are functions, having the law `g` at the level is the semiconjugacy
`π ∘ f = g ∘ π`. -/
theorem isLump_detHop_iff {f : α → α} {π : α → β} {g : β → β} :
    IsLump (detHop f) π (detHop g) ↔ Semiconj π f g := by
  rw [isLump_iff]
  constructor
  · intro h x
    have := h x (g (π x))
    rw [prob_detHop] at this
    by_contra hne
    simp [block, detHop, hne] at this
  · intro h x b
    rw [prob_detHop]
    simp [block, detHop, h.eq x]

omit [Fintype β] in
/-- And lumpable is closed. -/
theorem lumpable_detHop_iff {f : α → α} {π : α → β} : Lumpable (detHop f) π ↔ Closed f π := by
  constructor
  · intro h x x' hx
    have := h hx (π (f x))
    rw [prob_detHop, prob_detHop] at this
    by_contra hne
    simp [block, Ne.symm hne] at this
  · intro h x x' hx b
    rw [prob_detHop, prob_detHop]
    simp [block, h hx]

theorem detHop_pow (g : β → β) (n : ℕ) : detHop g ^ n = detHop g^[n] := by
  induction n with
  | zero =>
    rw [pow_zero]
    ext x z
    show (1 : Matrix β β ℝ) x z = if id x = z then 1 else 0
    rw [Matrix.one_apply]
    rfl
  | succ n ih => rw [pow_succ, ih, detHop_mul, ← iterate_succ']

/-- **A level with a deterministic law is never forgotten.** Whatever noise the hop has
inside the blocks, if its law at the level is the function `g` then two inputs whose
macrostates `g` keeps apart for `n` steps are told apart with certainty after `n` hops, by
the test "which block did it land in". -/
theorem level_survives {P : Matrix α α ℝ} {π : α → β} {g : β → β} (h : IsLump P π (detHop g))
    (n : ℕ) {x x' : α} (hx : g^[n] (π x) ≠ g^[n] (π x')) :
    prob (P ^ n) x (block π (g^[n] (π x))) - prob (P ^ n) x' (block π (g^[n] (π x))) = 1 := by
  have hn := h.pow n
  rw [detHop_pow] at hn
  rw [isLump_iff.1 hn, isLump_iff.1 hn]
  simp [detHop, Ne.symm hx]

/-- **The contrapositive of `level_survives`.** If no test tells two inputs of `P` apart
with advantage more than `c < 1`, and a level of `P` has a deterministic law `g`, then `g`
sends the macrostates of any two inputs to the same one. This is a special case of what the
hypothesis says outright (nothing at all is told apart with certainty), stated for levels. -/
theorem const_of_contracts {P : Matrix α α ℝ} {π : α → β} {g : β → β}
    (h : IsLump P π (detHop g)) {c : ℝ} (hc : Contracts c P) (hc1 : c < 1) (x x' : α) :
    g (π x) = g (π x') := by
  by_contra hne
  have h1 := level_survives h 1 (x := x) (x' := x') (by simpa using hne)
  have h2 := hc x x' (block π (g (π x)))
  simp only [pow_one, Function.iterate_one] at h1
  linarith

/-- The same when it takes `m` hops to contract. -/
theorem const_of_pow_contracts {P : Matrix α α ℝ} {π : α → β} {g : β → β}
    (h : IsLump P π (detHop g)) {c : ℝ} {m : ℕ} (hc : Contracts c (P ^ m)) (hc1 : c < 1)
    (x x' : α) : g^[m] (π x) = g^[m] (π x') := by
  have hm := h.pow m
  rw [detHop_pow] at hm
  exact const_of_contracts hm hc hc1 x x'

/-! ### Hops that read only the level -/

omit [Fintype α] [DecidableEq α] in
/-- A hop that reads its input only at the level `π`: told `x`, it passes on a draw from
the row `R (π x)`. -/
theorem through_apply (π : α → β) (R : Matrix β α ℝ) (x z : α) :
    (collect π * R) x z = R (π x) z := collect_mul_apply π R x z

omit [DecidableEq α] in
/-- Its law at the level is `R` followed by the level. -/
theorem isLump_through (π : α → β) (R : Matrix β α ℝ) :
    IsLump (collect π * R) π (R * collect π) := by
  show collect π * R * collect π = collect π * (R * collect π)
  rw [Matrix.mul_assoc]

theorem through_pow (π : α → β) (R : Matrix β α ℝ) (n : ℕ) :
    (collect π * R) ^ (n + 1) = collect π * (R * collect π) ^ n * R := by
  induction n with
  | zero => simp
  | succ n ih =>
    rw [pow_succ, ih, pow_succ]
    simp only [Matrix.mul_assoc]

omit [DecidableEq α] in
theorem mul_collect_mem {R : Matrix β α ℝ} (h0 : ∀ b z, 0 ≤ R b z) (h1 : ∀ b, ∑ z, R b z = 1)
    (π : α → β) : R * collect π ∈ rowStochastic ℝ β := by
  refine mem_rowStochastic_iff_sum.2 ⟨fun b c => ?_, fun b => ?_⟩
  · rw [mul_collect_apply]
    exact Finset.sum_nonneg fun z _ => h0 b z
  · simp only [mul_collect_apply]
    exact (sum_block π fun z => R b z).trans (h1 b)

/-- **Detail dies in one hop.** Through a hop that reads only the level, two inputs with
the same macrostate cannot be told apart by any test, after one hop or more. -/
theorem detail_dies (π : α → β) (R : Matrix β α ℝ) (n : ℕ) {x x' : α} (hx : π x = π x')
    (A : Finset α) :
    prob ((collect π * R) ^ (n + 1)) x A = prob ((collect π * R) ^ (n + 1)) x' A := by
  rw [pow_succ', Matrix.mul_assoc]
  simp only [prob, collect_mul_apply, hx]

/-- **A hop that reads only the level forgets no slower than its level, one hop late.** If
`n` steps of the law of the level have one-hop constant `c`, so do `n + 1` hops of the
chain, for tests of the *microstate*. -/
theorem through_contracts {R : Matrix β α ℝ} (h0 : ∀ b z, 0 ≤ R b z)
    (h1 : ∀ b, ∑ z, R b z = 1) (π : α → β) {c : ℝ} (n : ℕ)
    (hc : Contracts c ((R * collect π) ^ n)) : Contracts c ((collect π * R) ^ (n + 1)) := by
  intro x x' A
  set Q : Matrix β β ℝ := R * collect π with hQ
  set g : β → ℝ := fun b => ∑ z ∈ A, R b z with hg
  have key : ∀ y : α, prob ((collect π * R) ^ (n + 1)) y A = (Q ^ n *ᵥ g) (π y) := by
    intro y
    have e : (R *ᵥ fun z => if z ∈ A then (1 : ℝ) else 0) = g := by
      funext b
      simp [hg, mulVec, dotProduct, Finset.sum_ite_mem]
    rw [prob_eq_mulVec, through_pow, ← mulVec_mulVec, ← mulVec_mulVec, e, collect_mulVec]
    rfl
  have hspread : ∀ b b' : β, g b - g b' ≤ 1 := by
    intro b b'
    have a : g b ≤ 1 := by
      rw [← h1 b]
      exact Finset.sum_le_sum_of_subset_of_nonneg (Finset.subset_univ _) fun z _ _ => h0 b z
    have a' : 0 ≤ g b' := Finset.sum_nonneg fun z _ => h0 b' z
    linarith
  have hmem : Q ^ n ∈ rowStochastic ℝ β := Submonoid.pow_mem _ (mul_collect_mem h0 h1 π) n
  have := spread_mulVec_le_of_contracts hmem hc hspread (π x) (π x')
  rw [key, key]
  linarith

/-- **…and no faster than its level** (when every macrostate occurs): `n` steps of the law
of the level contract at least as well as `n` hops of the chain. Together with
`through_contracts` the chain's constants are sandwiched between those of its level at the
same depth and one hop earlier. Both ends occur: with the finest level the chain *is* its
level; `echo` is one hop late. -/
theorem through_contracts_lower (π : α → β) (R : Matrix β α ℝ) (hπ : Surjective π) {c : ℝ}
    (n : ℕ) (hc : Contracts c ((collect π * R) ^ n)) : Contracts c ((R * collect π) ^ n) :=
  ((isLump_through π R).pow n).contracts hπ hc

/-- In particular, if the law of the level has one-hop constant `c`, no test of the
microstate after `n + 1` hops has advantage more than `c ^ n`. -/
theorem advantage_through_le {R : Matrix β α ℝ} (h0 : ∀ b z, 0 ≤ R b z)
    (h1 : ∀ b, ∑ z, R b z = 1) (π : α → β) {c : ℝ} (hc : Contracts c (R * collect π)) (n : ℕ)
    (x x' : α) (A : Finset α) :
    prob ((collect π * R) ^ (n + 1)) x A - prob ((collect π * R) ^ (n + 1)) x' A ≤ c ^ n := by
  refine through_contracts h0 h1 π n ?_ x x' A
  intro b b' B
  have hQ := mul_collect_mem h0 h1 π
  have h := advantage_le_pow_of_contracts (P := fun _ => R * collect π) n (fun _ _ => hQ)
    (fun _ _ => hc) b b' B
  rw [chain_const] at h
  exact (le_abs_self _).trans h

/-! ### A witness: the level kept for ever, the detail lost at once -/

/-- Told a pair `(b, w)`, pass on `b` and a fresh fair coin in place of `w`. -/
noncomputable def coinRow : Matrix Bool (Bool × Bool) ℝ :=
  of fun b z => if z.1 = b then 1 / 2 else 0

/-- The hop on pairs of bits that keeps the first bit and replaces the second by a fair
coin. No input is passed on unchanged with certainty. -/
noncomputable def coin : Matrix (Bool × Bool) (Bool × Bool) ℝ :=
  collect (Prod.fst : Bool × Bool → Bool) * coinRow

theorem coin_apply (x z : Bool × Bool) : coin x z = if z.1 = x.1 then 1 / 2 else 0 :=
  through_apply _ _ x z

theorem coinRow_nonneg (b : Bool) (z : Bool × Bool) : 0 ≤ coinRow b z := by
  simp only [coinRow, of_apply]
  split_ifs <;> norm_num

theorem coinRow_sum (b : Bool) : ∑ z, coinRow b z = 1 := by
  cases b <;> simp [coinRow, Fintype.sum_prod_type] <;> norm_num

theorem coin_mem : coin ∈ rowStochastic ℝ (Bool × Bool) := by
  refine mem_rowStochastic_iff_sum.2 ⟨fun x z => ?_, fun x => ?_⟩
  · rw [coin, through_apply]
    exact coinRow_nonneg _ _
  · simp only [coin, through_apply]
    exact coinRow_sum _

/-- Its law at the level "first bit" is the identity: the first bit is kept. -/
theorem coin_isLump : IsLump coin (Prod.fst : Bool × Bool → Bool) (detHop id) := by
  have h := isLump_through (Prod.fst : Bool × Bool → Bool) coinRow
  have e : coinRow * collect (Prod.fst : Bool × Bool → Bool) = detHop id := by
    ext b c
    rw [mul_collect_apply]
    cases b <;> cases c <;>
      simp [coinRow, block, detHop, Finset.sum_filter, Fintype.sum_prod_type] <;> norm_num
  rwa [e] at h

/-- **The first bit is told apart with certainty at every depth.** -/
theorem coin_keeps_level (n : ℕ) (w w' : Bool) :
    prob (coin ^ n) (true, w) (block Prod.fst true)
      - prob (coin ^ n) (false, w') (block Prod.fst true) = 1 := by
  have h := level_survives coin_isLump n (x := (true, w)) (x' := (false, w')) (by simp)
  simpa using h

/-- **The second bit cannot be told apart at all after one hop.** -/
theorem coin_loses_detail (n : ℕ) (b w w' : Bool) (A : Finset (Bool × Bool)) :
    prob (coin ^ (n + 1)) (b, w) A = prob (coin ^ (n + 1)) (b, w') A :=
  detail_dies Prod.fst coinRow n (x := (b, w)) (x' := (b, w')) rfl A

/-- No input is passed on unchanged more than half the time. -/
theorem coin_le_half (x z : Bool × Bool) : coin x z ≤ 1 / 2 := by
  rw [coin_apply]
  split_ifs <;> norm_num

/-- The worst-case one-hop constant of this hop is `1`: the bound `c ^ n` of
`Noisy.advantage_le_of_contracts` says nothing about it, though it destroys half of what it
is told in one hop. -/
theorem coin_not_contracts {c : ℝ} (h : Contracts c coin) : 1 ≤ c := by
  have h1 := coin_keeps_level 1 true true
  rw [pow_one] at h1
  have := h (true, true) (false, true) (block Prod.fst true)
  linarith

/-! ### A witness: the chain's own constant is empty, its level's is not -/

/-- Told the bit `b`, pass on a pair: a copy of `b` that is wrong one time in ten, and an
exact copy of `b`. -/
noncomputable def echoRow : Matrix Bool (Bool × Bool) ℝ :=
  of fun b z => if z.2 = b then (if z.1 = b then 9 / 10 else 1 / 10) else 0

/-- The hop on pairs of bits that reads only the first bit `b` and passes on (a noisy copy
of `b`, an exact copy of `b`). The next hop reads only the noisy copy. -/
noncomputable def echo : Matrix (Bool × Bool) (Bool × Bool) ℝ :=
  collect (Prod.fst : Bool × Bool → Bool) * echoRow

theorem echoRow_nonneg (b : Bool) (z : Bool × Bool) : 0 ≤ echoRow b z := by
  simp only [echoRow, of_apply]
  split_ifs <;> norm_num

theorem echoRow_sum (b : Bool) : ∑ z, echoRow b z = 1 := by
  cases b <;> simp [echoRow, Fintype.sum_prod_type] <;> norm_num

/-- The law of the level "first bit" flips the bit one time in ten: one-hop constant
`4 / 5`. -/
theorem echo_level_contracts :
    Contracts (4 / 5) (echoRow * collect (Prod.fst : Bool × Bool → Bool)) := by
  intro b b' B
  refine (prob_sub_le_sum_max _ b b' B).trans ?_
  simp only [mul_collect_apply]
  cases b <;> cases b' <;>
    simp [echoRow, block, Finset.sum_filter, Fintype.sum_prod_type] <;> norm_num

/-- One hop of `echo` tells the first bit apart with certainty (it is copied exactly into
the second place), so the hop's own one-hop constant is `1` and
`Noisy.advantage_le_of_contracts` gives no bound for it. -/
theorem echo_not_contracts {c : ℝ} (h : Contracts c echo) : 1 ≤ c := by
  have := h (true, true) (false, true) (univ.filter fun z : Bool × Bool => z.2 = true)
  simp [prob, echo, through_apply, echoRow, Finset.sum_filter, Fintype.sum_prod_type] at this
  norm_num at this
  linarith

/-- Yet after `n + 1` hops no test has advantage more than `(4 / 5) ^ n`: the chain forgets
at the rate of its level, one hop late. -/
theorem echo_advantage_le (n : ℕ) (x x' : Bool × Bool) (A : Finset (Bool × Bool)) :
    prob (echo ^ (n + 1)) x A - prob (echo ^ (n + 1)) x' A ≤ (4 / 5) ^ n :=
  advantage_through_le echoRow_nonneg echoRow_sum Prod.fst echo_level_contracts n x x' A

end Stochastic

end Emergence

end Complexity
