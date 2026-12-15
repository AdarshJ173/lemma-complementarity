# Phase 1 handoffs

The owner relays messages between tools. Codex owns integration, milestone commits and checking every delivery. No agent needs credentials in chat.

1. **Now · Neon reviews the draft.** Send only the protocol and the review brief below. Return the full response to Codex. No experiments or branch changes by the reviewer.
2. **After review · Codex resolves objections and freezes the protocol.** Record feedback and decisions, identify the dated Git commit and prepare the input/output format for a blind checker. Keep any unresolved decisions explicit.
3. **After freeze · Opus 5.5 builds the independent checker while Codex builds the main experiment.** Codex supplies a separate message with the exact commit, schema, fixtures, verification branch and acceptance checks. Opus works from its Python reference with no expected results. Return the checker commit and test log to Codex. Codex runs the checker locally on blinded inputs. This avoids repeated relays of numerical tables.
4. **Execution · Codex runs the approved protocol.** Verify fixtures and manifests, score selection, verify selected rows, then score confirmation and audit caps. Stop on mismatches or additional resource needs. No phase transition follows from another agent's endorsement alone.
5. **Results · Neon audits the evidence.** Codex supplies the frozen commit, raw tables, exclusions, failure cases and reproducible checks for the owner to relay. Codex reports the decision and limitations.

## Neon review brief

Please audit the attached PREREGISTRATION.md once before we run Phase 1. Return READY or REVISE. For each blocker give the section, a concrete failure case, the smallest replacement wording and whether it changes the decision. Separate optional improvements. Check whether two independent implementations would select identical pools, targets, winners and controls. Stress-test subsumption, ties, global exclusions, selection versus confirmation, cap stability and the two-family decision. In particular, could very few targets drive a pass, or could one deterministic sample of 32 hide a real effect? Distinguish evidence about these fixed pools from claims about whole theories. Treat the 5% margin, 15% share, 80% retention and sample sizes as design choices. Do not run benchmark pairs or inspect confirmation outcomes.
