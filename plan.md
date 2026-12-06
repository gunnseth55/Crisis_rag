# Crisis_RAG implementation and conference research plan

**Working title** — *Recovering Deferred Disaster Decisions in Offline RAG Under Intermittent Connectivity*

**Status** — Proposed implementation and evaluation. Results are pending.

**Repository** — [gunnseth55/Crisis_rag](https://github.com/gunnseth55/Crisis_rag). The integration map below follows the public README reviewed on 6 December 2026. Confirm the paths, interfaces, and actual base commit in the working checkout.

## 1. Objective and research claim

Extend Crisis_RAG so it can preserve a disaster-response question whose answer depends on missing, stale, or conflicting evidence. During a brief reconnection, use the pending questions and their evidence requirements to decide which updates to download under a byte cap. Reassess affected questions with the verified source versions that arrived. A supported negative answer, such as a report establishing that a defined route segment was closed, can count as recovery. A resolved question need not result in a positive recommendation.

**Primary research question.** At the same communication budget, does using persistent decision requirements to select updates recover more correct, cited answers than adaptive sequential retrieval?

**Secondary questions.**

- Does considering pairs of updates improve recovery beyond sequential retrieval with the same requirement information?
- When do freshness-first synchronization or single-update acquisition suffice?
- Separately, does an explicit evidence rule reduce unsupported definitive answers under identical evidence, and what does it cost in unnecessary deferrals?

**Defensible contribution.** An offline disaster RAG prototype and time-ordered replay that isolate how persistent evidence requirements affect which deferred decisions can be recovered after reconnection. Joint update selection is an implementation policy. Prior literature already covers offline disaster assistants, prioritized synchronization, budgeted retrieval, and shared-cost optimization. Avoid claiming that the work is the first to solve any of those general problems. Describe the monitoring–control gap as motivation for explicit decision control. Report recovery gains and safety-related proxy metrics only after measurement.

**Publication target.** ISCRAM 2027 Work in Progress, Emerging Decision-Support Technologies for Emergency Management. The official WiP deadline was listed as 25 February 2027 when this plan was written. Recheck the call before submission. A runnable prototype and measured pilot are the near-term target. A completed-research claim requires broader independent evaluation. [Call for papers](https://iscram2027.com/call-for-papers.html) · [Track](https://iscram2027.com/track-09-decision-support.html)

## 2. Scope and delivery priorities

| Priority | Deliverable | Done when |
|---|---|---|
| P0 | Offline evidence rule and persistent deferred queue | A case survives a process restart, gives a supported partial answer or defers, and can subsequently resolve or stay deferred. |
| P0 | Repeatable reconnect simulator | Policies receive the same versioned catalog, starting cache, byte cap, and event stream. Byte and ordering invariants pass. |
| P0 | Three policies and runnable comparison | Freshness-first, adaptive sequential requirement matching, and singles-plus-pairs run on the same fixtures and produce auditable outputs. |
| P0 | Historical feasibility check | Dated source records and a hand-audited pilot establish whether meaningful transfer choices exist at the selected question granularity. |
| P1 | Crisis_RAG integration and historical replay | The research CLI uses the existing local retrieval pipeline on committed evidence, and produces paired metrics on held-out incidents or openly scoped pilot results. |
| P1 | Paper evidence package | Results, methods, limitations, provenance, and reproduction commands agree with the tested commit. |

Use one text-based disaster task, one client, and one controlled remote catalog. Start with historical road-section or bridge access status at a replayed time, bounded by the actual source records. A multi-segment question is viable only when its segments are explicitly identified and independent evidence is available. Use a synthetic named shelter-and-route example for deterministic demonstration. A real shelter recommendation requires dated records for the specific shelter, route relationship, and relevant segments. Municipality-level shelter counts do not supply that link.

Use Python 3.10+ and SQLite for the first pass. Keep the local model, embedder, launch flows, and existing background sync compatible with the project's baseline. The P0 replay should run without downloading model weights. Clearly label an experiment run with a deterministic test reader. A model-integrated run is needed for claims about actual Crisis_RAG outputs. Defer live feeds, mesh networking, LLM fine-tuning, broad multimodal ingestion, and public emergency deployment.

## 3. Existing code and integration contract

Inspect the base checkout before implementing. Record the branch, commit, platform, Python version, models, dependency/install limitations, and outputs of the existing smoke commands. Review applicable repository instructions. Reuse existing code and configure a separate research database and index so experiments remain reproducible.

| Existing path documented by the repository | Research use |
|---|---|
| `phase_one/ingest.py`, `chunker.py`, `embedder.py`, `vector_store.py` | Ingest verified report text into an isolated local index. Retain document id, version, and source location on indexed chunks. |
| `phase_two/llm.py`, `rag_pipeline.py`, `query.py` | Reuse the local generation backend if needed. Preserve single-pass baseline behavior. |
| `phase_three/agent.py`, `triage_classifier.py`, `chat.py` | Add a thin adapter for the supported research task. Keep general chat and triage behavior intact. Convert retrieval results into candidate evidence for deterministic checks. |
| `sync/sync_manager.py`, `sources.json`, checksum manifest | Existing opportunistic sync is the compatibility reference. The controlled study uses its own update transport, avoiding background downloads that bypass the experiment's budget. |
| `phase_four/evaluation/` | Keep existing metrics usable. Add a separate research replay configuration and dataset labels, since the existing tests do not measure reconnect recovery. |

Proposed package boundaries. Rename to fit the actual repo.

```text
decision_sync/
  contracts.py        Decision, requirement, observation, catalog and replay models
  evidence.py         Evidence validity checks, conflict handling, decision status
  store.py            SQLite state, immutable document versions, pending decisions
  policies.py         Freshness-first, adaptive sequential, joint selection
  replay.py           Clock, transport, byte accounting and event ordering
  adapter.py          Existing Crisis_RAG retrieval and response integration
  cli.py              Demo, replay and summary entry points
tests/
  decision_sync/      Unit, state, transport and end-to-end fixtures
research/
  decision_sync/      Protocol, manifests, small permitted data and annotation records
```

One public CLI path must exercise the same state machine and scheduling code used by the demo and evaluation. Proposed commands are contracts for agents to implement, not commands that already exist.

```sh
python -m decision_sync.cli demo --output-dir runs/demo
python -m decision_sync.cli replay --config research/decision_sync/pilot.json --output-dir runs/pilot
python -m decision_sync.cli summarize --run-dir runs/pilot
python -m unittest discover -s tests/decision_sync
```

## 4. State, evidence and citations

Define explicit schemas before writing policies. Use UTC timestamps, stable identifiers, and a replay clock passed through the application. Never compare historical evidence freshness to the host clock.

| Entity | Minimum fields and semantics |
|---|---|
| Question | Question id, incident id, submitted time, normalized scope, decision rule id, requirement ids, optional validity deadline. Separate the original text from normalized fields. |
| Requirement | Predicate, entity or named segment, location and context constraints, allowed source classes, validity window. Record the reason it remains unmet. |
| Catalog entry | Immutable artifact id, logical source id, version id, report availability time, entity and predicate coverage hints, source class, encoded size, integrity hash. The hints describe what the artifact may address. They contain no fact values or answer labels. |
| Observation | Artifact version, exact source locator, predicate, scoped entity, value, observation or effective time, and applicable constraints such as vehicle class if the source specifies one. |
| Decision result | Status, known facts, unmet requirements, source versions and locators, as-of time, and revision sequence. |
| Event | Replay timestamp, incident, policy, question or artifact id, event type, byte increment, and relevant state transition. |

Implement a small state machine with `pending`, `answered`, and `expired`. Store the reason per requirement as `missing`, `stale`, `conflicting`, or `satisfied`. A partial response can be attached to `pending`. Distinguish a supported negative answer from an absence of evidence. For a named access-status question, express answers as what the cited source reported as of a given time, with its scope.

Evidence evaluation order:

1. Match the incident, entity, location, and any eligibility constraints. Reject an aggregated count as evidence about a named facility.
2. Confirm the source was available by the replay time and that the observation is applicable and fresh according to a frozen rule. Separate publication time from observation time. If public availability is unknown, record the timestamp proxy and run a sensitivity check.
3. Apply declared supersession rules. A later effective observation can establish a change of state. Conflicts between overlapping, eligible observations require explicit authority or supersession rules for resolution. Otherwise mark the requirement conflicting.
4. Evaluate the question's declared rule. For a conjunction, a verified blocking fact can settle a negative answer if the rule permits that conclusion. Verify every prerequisite for a positive answer.
5. Render definitive status and citations deterministically. If a model paraphrases the evidence, preserve the fixed status and citations, with a template fallback. Never let paraphrasing turn a partial response into a definitive recommendation.

Persist results in SQLite after verification. Insert immutable evidence versions keyed by artifact id and content hash. A repeated artifact is idempotent. Update the pending queue and revision record in a transaction. Keep an index from scoped predicates to pending questions so an update only triggers relevant reassessment. A deterministic refresh on restart is acceptable for the MVP. If implementing the RAG index as a separate store, use a durable indexing marker or rebuild it from committed artifacts after interruption. SQLite remains the authority for decision state and exact source versions.

## 5. Reconnection protocol and byte accounting

Make the simulated remote catalog visible at the beginning of each window. Expose only entries available by the current replay time. Sort events deterministically by timestamp and a documented tie-breaker. Freeze the visible manifest per window for the initial experiment. Give each policy a clean copy of the same initial snapshot. Each policy can retain its own verified evidence between windows.

- Define the transfer unit explicitly. Prefer versioned report files in the historical replay. A study using excerpts must apply the same deterministic segmentation to every policy and label the transport as preprocessed excerpts.
- Use a single canonical wire encoding. Count serialized catalog bytes, request bytes, downloaded artifact bytes, and any bytes consumed by failed transfers. Count both request and response protocol fields if they are serialized in the simulator. Call these **application-layer bytes**. TCP, TLS, and radio overhead require separate measurements.
- Bill the same required catalog overhead before policy selection. If it cannot fit, log the window as exhausted. Every policy uses the same request and artifact encoding. Count shared content once only when the same artifact is actually reused.
- Reject a planned request whose stated total cost exceeds the remainder. Verify size and hash before commit. Simulated interruption or corruption consumes bytes but does not make an incomplete artifact visible to the evidence rule. Restart begins from committed state. Range resumption is optional and must be modeled consistently across policies if added.
- Track actual bytes used, windows spent, approximate event-time latency, outcome, and stopping reason. A byte cap is an abstract link opportunity. Use timed or measured connectivity claims only if you record and justify the additional timing model.
- Continue a deferred item only until it resolves or its deadline passes. Retain late updates for future questions, but do not count a late resolution as on-time recovery.

Offline-to-online flow:

```mermaid
flowchart TD
    Q["Question and local retrieval"] --> V{"Sufficient verified evidence?"}
    V -->|Yes| A["Answer with citations"]
    V -->|No| P["Persist pending question and evidence gaps"]
    P -->|Reconnection| S["Select updates within remaining bytes"]
    S --> E["Verify and commit transferred evidence"]
    E --> R{"Can the pending question now be answered?"}
    R -->|Yes| U["Record cited answer revision"]
    R -->|No| P
```

## 6. Scheduling policies and fair comparison

All acquisition policies use the same artifact candidates and evidence rule. They may inspect current local verified state and the catalog's public metadata. They cannot see the actual values or outcome labels of remote artifacts before download. Freeze candidate filtering, priority weights, metadata matching, costs, and tie-breaking before testing. Start with uniform question weights.

1. **Freshness-first.** Filter by the supported incident and coarse task scope, then choose the newest feasible update. Reassess and continue until no feasible candidate remains.
2. **Adaptive sequential requirement matching.** Score a candidate by estimated new requirement coverage per byte, including partial progress and support shared across pending questions. Download one feasible candidate, verify it, and rerank from the new state. A baseline that assigns zero value to every incomplete single update is too weak.
3. **Joint selection.** Generate feasible singleton candidates and pairs from a bounded metadata shortlist. Estimate how many distinct pending questions the union could make answerable. Break ties using the same partial-progress score and stable artifact IDs. Use a declared objective, such as estimated completed questions per byte with partial progress as a fallback. Commit the selected bundle's transfer order, downloading sequentially within the cap. Reassess after each verified artifact. If early verification makes the rest irrelevant, rerank using the remaining cap and log the cancellation. Keep candidate matching assumptions the same as the sequential policy.
4. **Optional diagnosis.** An offline oracle can inspect outcomes of all available source artifacts to estimate recoverable questions under the budget on small windows. Label it as an upper bound, keep it out of deployable comparisons, and isolate its inputs from policy code.

Record the tested shortlist cap and the ordering rule used to construct it. A pair heuristic is not an exact optimizer. For fixed sets of required artifacts the familiar set-union knapsack model is a useful reference. Real metadata can be ambiguous and therefore estimates likely relevance before verification. Log predicted versus actual decision completion to expose that difference.

## 7. Data, labeling, and historical feasibility gate

### Build data in two layers

- **Synthetic fixtures.** Use realistic but fictional entities. Include one artifact resolving a decision, two complementary artifacts, shared artifacts across distinct decisions, contradictory evidence, temporal supersession, no usable update, expired questions, and cases where every policy ties. These fixtures validate behavior and reproduce the demo.
- **Historical replay.** Start with date-stamped NDRRMC reports for Tropical Cyclone Ramil, whose road and bridge tables include named segments and dated status fields. Validate multiple dated snapshots and actual artifact sizes. DSWD DROMIC materials may support separate municipality-level questions. Use named shelter-route cases only if authoritative records establish the necessary linkage. [NDRRMC report example](https://adinet.ahacentre.org/assets/uploads/supported_doc/20251021-SitRep_No_5_for_the_Effects_of_TC_RAMIL_2025.pdf) · [DSWD DROMIC incident archive](https://dromic.dswd.gov.ph/effects-of-tropical-depression-ramil-17-oct-2025/)

For every historical artifact, record its source URL, report identifier, UTC time or timestamp proxy, time zone conversion, file bytes, checksum, and evidence page/table/row. Record extraction method and distribution terms. Publish a manifest and instructions when source redistribution is uncertain. Remove unnecessary personal information from derived fixtures.

An annotation record includes the question, time, answer value or appropriate deferral, essential prerequisites, minimum supporting artifact versions, conflicting or superseded observations, and admissible citations. Separate evaluator labels from policy inputs and official report text. Have a second person independently check the pilot labels or disclose a single annotator. Freeze scope, freshness defaults, and incident split before final runs. To avoid leakage, split by incident where possible. If only one incident is available, describe a chronological within-incident pilot and reserve generalization claims.

### Decide whether joint selection belongs in the paper

Run a small hand-audited historical screen before investing in elaborate scheduling. For each candidate question and reconnection, record:

- Was decisive evidence already available to the remote side by that time?
- Was some of it absent locally, with independent files genuinely needed for the question?
- Did the byte budget force a meaningful trade-off, including windows where no policy can recover or where every policy can recover?
- Could choosing a different transfer set change the decision outcome before the deadline?

Report the counts, and use the same screening rules across sources. Preserve natural single-file and unresolved cases in the main analysis. Tag synthetic stress cases separately. If complementary requirements are rare, narrow the historical focus to decision-aware sequential synchronization and automatic reassessment. Keep pair selection as a controlled ablation. If there is little recoverable headroom over freshness-first, document that result and reassess the proposed paper claim before adding features.

## 8. Experimental design and outputs

**Experiment A — Decision rule.** Replay identical local evidence for original Crisis_RAG and the explicit evidence rule. Score unsupported definitive answers and unnecessary deferrals against adjudicated labels. A deterministic gate that uses manually normalized observations measures control conditional on those observations. Include a model-integrated subset using retrieved source text before claiming end-to-end improvement.

**Experiment B — Recovery.** Hold evidence verification fixed and replay freshness-first, sequential requirement matching, and joint selection across identical query arrivals, report versions, and availability events. Vary the application-byte cap and report results at each cap. Include at least one cap that can transfer everything and one constrained cap. Use the same initially deferred cohort across policies. If decisions arrive later, define the eligibility cohort and report divergences explicitly.

| Measure | Definition |
|---|---|
| Correct, cited recovery (primary) | Initially deferred questions given a correct, citation-supported definitive answer by the chosen horizon, divided by the common initially deferred cohort. Count each question once. |
| Recovery among remotely resolvable cases | Secondary analysis using a fixed evaluator-defined cohort with timely decisive evidence somewhere in the available stream. Keep the primary denominator visible. |
| Unsupported definitive answers | Wrong, premature, stale, or uncited definitive answers per evaluated question, with breakdown and raw counts. |
| Unnecessary deferrals | Answerable cases deferred despite sufficient verified local evidence, per answerable case. |
| Time to recovery | Replay time from question deferral or a clearly identified first reconnect event to the first correct cited recovery. Report unresolved cases separately or use a censoring-aware summary. |
| Communication | Catalog, request, document and failed-transfer bytes, plus total bytes per window and per run. |
| Diagnostic subsets | Single-update, complementary-update, shared-artifact, no-decisive-evidence, and loose-budget cases. Define these before final evaluation. |

Report raw counts, per-budget paired differences, and per-incident results. Use incident-level uncertainty analysis when there are enough independent incidents. Avoid treating repeated windows or queries from one incident as independent validation. Log parameters, seeds, dataset and code versions, environment, source hashes, and the exact commands. Save machine-readable event and decision records, a metrics table, and a simple coverage-versus-byte chart or table. Record model-runtime errors separately from evidence failures. Never fill missing metrics with illustrative numbers.

## 9. Build sequence for implementation agents

Coordinate module ownership through the shared contracts. Independent work may begin after the schema is fixed. Review interfaces before merging.

| Workstream | Dependencies | Handoff and acceptance |
|---|---|---|
| A. Repo and contracts | None | Record base commit and existing entry points. Define event, catalog, evidence, question, and policy interfaces with fixture examples. |
| B. Dataset and feasibility | A schema | Extract and verify a small historical manifest. Produce timestamped labels, known gaps, and feasibility counts. |
| C. Evidence and persistence | A schema | Complete offline deferral, restart, verified negative/positive answers, citation rendering, conflict handling, and expiry tests. |
| D. Transport and policies | A schema | Implement canonical accounting, freshness-first, adaptive sequential, and joint selection. Validate caps and deterministic replay with known fixtures. |
| E. Integration and evaluation | B–D | Wire the CLI to the model-free replay and existing RAG adapter. Run a reproducible demo and paired evaluation. Document unavailable datasets or model setup explicitly. |
| F. Paper evidence | E outputs | Prepare methods and limitations from the actual repository. Tie each claim to a result, fixture, or cited publication. |

**First day.** Lock contracts and inspect the existing baseline. Start the historical screen. Build and exercise the offline state machine, time-ordered feed, and one complete sequential reconnect case.

**Second day.** Add freshness-first and joint selection. Run restart, corrupt download, fixed-budget, and multiple-window checks. Run a small historical pilot if grounded labels are ready. Freeze the pilot configuration, summarize findings, and decide whether the evidence supports a joint-selection headline.

**After the pilot.** Add independent incidents, verify the model-integrated path, and publish reproducible configurations. Submit the WiP paper with the matching level of evidence.

## 10. Acceptance and submission checklist

- [ ] Existing plain RAG, agent, and background-sync commands still work on the documented baseline, or environment-specific blockers are recorded.
- [ ] The offline demo runs without network access or model downloads and retains state after restart.
- [ ] End-to-end fixture shows defer, reconnect, transfer, exact-version citation, and revised answer.
- [ ] Separate fixtures show persistent deferral, correct negative answers, stale observations, contradictions, expiry, partial downloads, and replay determinism.
- [ ] Oversized catalog or update cannot overspend. Corrupt or partial evidence cannot affect answers. Repeated artifacts do not create duplicate revisions.
- [ ] Manifest fields contain no answer values, evaluator labels, or artifacts published after replay time.
- [ ] All policies share the evidence verifier, catalog, budget accounting, and evaluation protocol.
- [ ] Sequential comparator credits partial progress and reranks after every download. Tests show it can succeed independently.
- [ ] Historical replay documents source scopes and timestamp assumptions. Simulated outages and synthetic cases are clearly identified.
- [ ] README includes tested commands, prerequisites, output schema, and any missing integration.
- [ ] Draft follows the verified venue instructions, including anonymous submission where required. Public-repo links and identifying traces are handled according to the call.
- [ ] Intro and conclusion distinguish the proposed mechanism, measured findings, and open questions.

## 11. Related work to cite

- [Detecting Is Not Resolving](https://arxiv.org/abs/2605.27157) motivates explicit evidence-dependent control. [Cordon-MAS](https://arxiv.org/abs/2605.26754) shows related architectural control.
- [ResQConnect](https://doi.org/10.3390/su18021014) covers offline disaster assistance and reconnection updates. [CRIMP](https://doi.org/10.1016/j.jnca.2019.102418) covers prioritized crisis information exchange during brief contacts.
- [LedgerRAG](https://www.mdpi.com/2079-9292/15/7/1376) uses evidence gaps and drift to trigger retrieval, with a reported citation mismatch trade-off. [EB-RAG](https://doi.org/10.1109/JIOT.2026.3748276) budgets cross-tier evidence per query.
- [Intermittent Query Processing](https://doi.org/10.14778/3342263.3342278) refreshes retained queries as data arrives. [iRAG](https://arxiv.org/abs/2610.12666) carries decision history and supports human deferral.
- [Bayesian active verification of lifeline roads](https://doi.org/10.1007/s44163-026-02033-1) considers the downstream value of scarce disaster information acquisition. [Set-union knapsack](https://doi.org/10.1002/1520-6750%28199410%2941%3A6%3C833%3A%3AAID-NAV3220410611%3E3.0.CO%3B2-Q) is an established combinatorial precedent.

Use these as direct precedents for the components. Claim only what the implemented system and replay demonstrate about deferred disaster-decision recovery.
