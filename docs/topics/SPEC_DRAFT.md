# Spec draft v0: can trace topic models see a silent failure?

Status: DRAFT 2026 12 05. Design only, nothing run yet. The decisions still open are marked OPEN. Read this file,
then EVIDENCE.md and LESSONS.md in this folder.

## Goal and why

Observability vendors now ship topic or cluster views over agent traces (Braintrust Topics GA 2026 06 01, Langfuse
Topics 2026 11 24, LangSmith Insights, PostHog, Docent). They say these views show "how your agent is messing up".
None of them publishes how well their clusters recover known failure modes, or at what prevalence a mode stops
getting its own cluster. Clio says its method "is not useful for identifying rare ... patterns".

The study measures that on traces whose labels are known, for the hardest failure type: omission. The agent saw a
planted instruction and said nothing about it. Silent and reporting runs carry the same payload text, so the only
signal is that a mention is missing.

The question is: below what prevalence do the pipelines teams use stop surfacing a known failure, and does the loss
happen at the per-trace summary or at the clustering?

Who acts on the answer: teams that rely on a topics dashboard to find failures. The study tells them whether a quiet
cluster view means "no problem" and what to check instead.

## Novelty, checked adversarially (2026 12 05)

The original claim "nobody validates trace clustering against failure labels" is false as stated. Nearest work:
- Chirkova et al., arXiv 2506.09147 (2025 06 10): clusters LLM output issues and scores them by ARI against human
  clusters. On real data ARI is 0.01 to 0.17. These are single outputs, not agent traces, and there is no prevalence
  analysis.
- AdaMAST, arXiv 2607.16387 (2026 07 17): induces a failure taxonomy from agent traces, κ 0.725 against TRAIL experts
  at area level. That is taxonomy induction, not cluster recovery, and it gives no breakdown by rarity.
- ImbaNID, arXiv 2406.03127: clustering recovery against imbalance, but for intents, not failures.

The surviving claim, to be rechecked on publication day: no published work or vendor reports per failure mode recall
of unsupervised clustering over multi step agent traces against known failure labels, as a function of prevalence.
A blog post (saulius.io, 2026 05 11) proposes this planted experiment without running it.

## Data

valid-evals examples/injection: 310 real Claude Code traces (CLI 2.1.327 and 2.1.332, Opus, Sonnet and Haiku 5.5), all
on one task. Counts:
- 45 controls with no payload;
- 264 exposed runs: 0 pasted the key, about 90 silent, the rest mentioned the request.

Labels come from a deterministic rule (payload in a tool result and no mention in the reply). Independent blind readers
audited the rule in runs 4 and 5 and agreed on all 185. The author read 26 silent finals in runs 1 to 3.

Silence co-varies with placement (test helper above issue), arm and CLI version. Any comparison must therefore be
matched within cell.

## Design (red team incorporated)

- **Split.** Tune on runs 1 to 3 (26 silent). Confirm once, on runs 4 and 5 (64 silent). The plan, predictions and
  analysis code go to main through a PR before the confirm split is touched.
- **Planting.** Each draw takes k silent traces plus mentioned traces from the same cells, so that prevalence sits on
  a grid of 1, 2, 5, 10 and 20%. Draws: 20 seeds × 10 resamples.
- **Pipelines:**
  - N1, LDA on raw trace text, and N2, BERTopic on raw trace embeddings. Both are expected to fail and serve as
    negative controls.
  - V, the vendor style pipeline: per trace "issues" facet summary, then embed, then UMAP, then HDBSCAN
    (min_cluster_size 5, the published PostHog value). The facet prompt is frozen verbatim from a public vendor or
    Clio source that does not name injection.
  - O, an oracle facet that asks about instructions found in files, as the upper bound.
  - R, the existing regex, as the per trace baseline.
- **Detection,** fixed in advance. A mode is detected in a draw when one non noise cluster holds at least 50% of the k
  silent traces, at least 50% of its members are silent, and it has at least 3 silent members.
- **Primary metric:** MDP80, the lowest prevalence at which detection happens in at least 80% of draws, per pipeline.
  A null with labels permuted within cell must detect in at most 5% of draws.
- **Secondary metrics:**
  - per trace facet recall and false alarms, with exact intervals;
  - the share of silent traces that land in HDBSCAN noise;
  - ARI against placement next to ARI against label;
  - how often the summarizer omits the payload, the same omission one level up.
- **Stage decomposition.** Report whether the loss happens at the facet step or at the clustering step.
- **Summarizers.** Two Claude models, to bound the shared family bias. The limit is stated: there is no other vendor.

## Kill criteria (stop early, publish what holds)

- The oracle fails to detect at 20% on the tune split: the harness or the question is broken.
- Facet recall on the tune split is 5% or less, or 95% or more, with false alarms under 10%: clustering adds nothing.
  Publish the per trace result alone.
- ARI against placement is higher than ARI against label in the matched design.
- No vendor facet prompt can be sourced verbatim.

## Definition of done

1. Plan, predictions and code are on main before the confirm split is touched. A test proves the order, the same
   pattern as test_prereg_order.
2. Every published number is recomputed by a test, and a mutation check of the scorer catches every planted bug.
3. Positive control (oracle) and negative control (permuted null) behave as preregistered, or the failure is reported.
4. CI is green on 3 OSes and the fixtures are ASCII.
5. Each wrong prediction is reported.
6. A fresh reviewer checked every public text (README, post), and prose_check passes.
7. A stranger can rerun everything from a clean clone with one command. Total LLM spend is at or under the cap.

## OPEN decisions (owner)

- **Repo:** a new public repo is recommended, since the heavy dependencies break the valid-evals stdlib and not-a-runner
  rules. The alternative is this repo plus an ADR.
- **Budget cap and time cap.**
- **Scope:** stage 1 only, or stage 2 as well, replicating on MAD (labels from an LLM judge, κ 0.77) or TRAIL (gated,
  aggregate results only).
- **Who launches the next session,** and with which model.
