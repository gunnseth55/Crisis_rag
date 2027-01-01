#pip install streamlit

#streamlit run ui/app.py

#add this as model_path in the ui for now :
#  C:\Users\gunn\models\Phi-3-mini-4k-instruct-q4.gguf

import sys
import time
from pathlib import Path
import streamlit as st
sys.path.insert(0,str(Path(__file__).parent.parent))
from phase_three.agent import CrisisAgent
from sync.sync_manager import SyncManager

DEFAULT_DB_PATH="data/lancedb"
SYNC_POLL_INTERVAL_SEC=1800

INTENT_COLORS = {
    "MEDICAL": "#d9534f",
    "EVACUATION": "#f0ad4e",
    "SURVIVAL": "#5bc0de",
    "EMOTIONAL": "#9b6bcc",
    "GENERAL": "#6c757d",
    "NO_TRIAGE": "#6c757d",
}


st.set_page_config(page_title="Crisis RAG", page_icon="🆘", layout="centered")

@st.cache_resource(show_spinner="Loading the model and knowledge base (first load can take a minute, please wait)...")
def load_agent(db_path: str, model_path: str) -> CrisisAgent:
    return CrisisAgent(db_path=db_path, model_path=model_path)


@st.cache_resource(show_spinner=False)
def load_sync_manager(db_path: str) -> SyncManager:
    manager = SyncManager(db_path=db_path, poll_interval_sec=SYNC_POLL_INTERVAL_SEC)
    manager.start()
    return manager


def render_decision_sync_replay() -> None:
    """Show the model-free, byte-capped historical replay beside the chat app."""
    from decision_sync.natablaan import (
        ENTITY,
        SNAPSHOTS,
        inspect_road_matches,
        preview_snapshot,
        run_comparison,
        run_inspected_question,
    )

    st.title("Historical decision-sync replay")
    st.caption("Natablaan road-status reassessment across NDRRMC SitReps #10, #17, and #29.")
    st.info(
        "This page replays the policy engine against the saved report PDFs. The shared byte cap "
        "counts the catalog, request JSON, and transferred PDF bytes. It does not cap ordinary "
        "chat or the background sync button. No language model or vector search is used here."
    )

    snapshot_label = st.selectbox("Report availability horizon", list(SNAPSHOTS))
    preview = preview_snapshot(snapshot_label)
    st.caption(f"As of: {preview['as_of']} · Catalog transfer: {preview['catalog_bytes']:,} bytes")

    default_cap = 3_500_000
    byte_cap = st.number_input(
        "Shared byte cap", min_value=0, max_value=12_000_000,
        value=default_cap, step=100_000, format="%d",
        help="The cap includes the catalog, request bodies, and transferred PDFs.",
    )
    policy_options = {
        "Compare all policies": "all",
        "Freshness first": "freshness_first",
        "Adaptive sequential": "adaptive_sequential",
        "Singles and pairs": "singles_and_pairs",
    }
    policy_label = st.selectbox("Update policy", list(policy_options))
    policy_selection = policy_options[policy_label]
    st.dataframe([
        {"Report": entry["artifact_id"], "Available at": entry["available_at"],
         "PDF bytes": entry["size_bytes"],
         "Coverage hints": ", ".join(item[0] for item in entry["coverage"])}
        for entry in preview["entries"]
    ], use_container_width=True, hide_index=True)

    st.subheader("PDF row match inspector")
    st.caption(
        "Inspect the reader's exact road-cell matches for the selected report horizon. "
        "These inputs are diagnostic and do not change the replay questions."
    )
    road_col, locality_col = st.columns(2)
    search_road = road_col.text_input("Road cell search", value=ENTITY, key="pdf_match_road")
    search_locality = locality_col.text_input(
        "Locality", value="Natablaan", key="pdf_match_locality"
    )
    match_diagnostics = inspect_road_matches(snapshot_label, search_road, search_locality)
    disposition_labels = {
        "no_match": "No matching row",
        "unique_match": "One matching row",
        "ambiguous": "Ambiguous: multiple matching rows",
    }
    for diagnostic in match_diagnostics:
        label = disposition_labels[diagnostic["disposition"]]
        with st.expander(f"{diagnostic['report']} — {label}", expanded=True):
            if diagnostic["disposition"] == "no_match":
                st.info(
                    f'No row in this report has road cell "{search_road}" in '
                    f'locality "{search_locality}". This report contributes no evidence for that search.'
                )
            else:
                if diagnostic["disposition"] == "ambiguous":
                    st.warning(
                        "Several rows match, so the reader rejects this report as evidence. "
                        "The question stays pending unless another report supplies eligible evidence."
                    )
                else:
                    st.success(
                        "One row matches. The replay can still reject its evidence if its observation is stale."
                    )
                st.dataframe([
                    {
                        "PDF page": row["page_number"],
                        "Printed page": row["printed_page"] or "not found",
                        "Locality cell": row["locality"],
                        "Road-name cell": row["road_name"],
                        "Status cell": row["status_text"],
                        "Full row text": row["row_text"],
                    }
                    for row in diagnostic["matches"]
                ], use_container_width=True, hide_index=True)

    inspected_key = (snapshot_label, search_road, search_locality)
    if st.button("Evaluate inspected passability question"):
        try:
            st.session_state["inspected_road_decision"] = run_inspected_question(
                snapshot_label,
                search_road,
                search_locality,
            )
            st.session_state["inspected_road_decision_key"] = inspected_key
        except Exception as exc:
            st.error(f"Inspected question could not be evaluated: {exc}")

    inspected = st.session_state.get("inspected_road_decision")
    if inspected and st.session_state.get("inspected_road_decision_key") == inspected_key:
        st.subheader("Inspected question decision")
        decision = inspected["decision"]
        st.markdown(f"**Question:** {inspected['question']}")
        st.write(f"Status: **{decision['status']}** — {decision['answer']}")
        for requirement in decision["requirements"]:
            st.write(f"Requirement reason: `{requirement['reason']}`")
        st.write("Citations:")
        if decision["citations"]:
            st.dataframe(decision["citations"], use_container_width=True, hide_index=True)
        else:
            st.write("None")
        st.write("Candidate rows from the selected report:")
        if inspected["candidate_rows"]:
            st.dataframe([
                {
                    "PDF page": row["page_number"],
                    "Printed page": row["printed_page"] or "not found",
                    "Road-name cell": row["road_name"],
                    "Status cell": row["status_text"],
                    "Full row text": row["row_text"],
                }
                for row in inspected["candidate_rows"]
            ], use_container_width=True, hide_index=True)
        else:
            st.write("No matching rows in the selected report.")

    st.caption(
        "The #29 shared window is the scored comparison. Earlier horizons are shown for "
        "reassessment, but are not scored against the #29 labels."
    )
    button_label = "Compare all policies" if policy_selection == "all" else "Simulate reconnect"
    if st.button(button_label, type="primary"):
        with st.spinner(f"Replaying {policy_label.lower()} under the selected cap…"):
            try:
                st.session_state["decision_sync_result"] = run_comparison(
                    snapshot_label, int(byte_cap), policy_selection
                )
                st.session_state["decision_sync_result_key"] = (
                    snapshot_label, int(byte_cap), policy_selection
                )
            except Exception as exc:
                st.error(f"Replay could not complete: {exc}")

    result = st.session_state.get("decision_sync_result")
    if not result or st.session_state.get("decision_sync_result_key") != (
        snapshot_label, int(byte_cap), policy_selection
    ):
        return

    policy_rows = []
    for name, policy in result["policies"].items():
        transfers = ", ".join(item["artifact_id"] for item in policy["transfers"]) or "none"
        policy_rows.append({
            "Policy": name,
            "Bytes used": f"{policy['bytes_used']:,}",
            "Cap remaining": f"{max(0, result['byte_cap'] - policy['bytes_used']):,}",
            "Transferred reports": transfers,
            "Grounded recoveries": (
                result["annotation_scores"][name]["grounded_recovery_count"]
                if result["annotation_scores"] else "not scored"
            ),
        })
    st.subheader("Policy comparison" if len(policy_rows) > 1 else "Selected policy result")
    st.dataframe(policy_rows, use_container_width=True, hide_index=True)

    if result["annotation_scores"]:
        st.caption("Grounded recovery requires the expected answer value and an accepted artifact/version/row citation.")
    else:
        st.caption("No snapshot-specific annotations are applied at this earlier horizon.")

    for name, policy in result["policies"].items():
        with st.expander(name, expanded=True):
            for question_id, answer in policy["question_results"].items():
                st.markdown(f"**{answer['question']}**")
                st.write(f"Status: **{answer['final_status']}** · {answer['answer']}")
                for requirement in answer["requirements"]:
                    evidence = requirement.get("evidence")
                    value = evidence["value"] if evidence else "No eligible evidence"
                    st.write(f"{requirement['requirement_id']}: {requirement['status']} — {value}")
                if answer["citations"]:
                    st.write("Citations:")
                    for citation in answer["citations"]:
                        st.caption(
                            f"{citation['artifact_id']} · {citation['version_id']} · "
                            f"{citation['locator']}"
                        )
            st.write("Selection rounds:")
            st.json(policy["selection_trace"])
            st.write("Transfers:")
            st.json(policy["transfers"])


workspace_view = st.sidebar.radio("Workspace", ("Crisis assistant", "Decision-sync replay"))
if workspace_view == "Decision-sync replay":
    render_decision_sync_replay()
    st.stop()


#sidebar
with st.sidebar:
    st.header("Setup")
    model_path=st.text_input(
        "Model Path (.gguf)",
        value=st.session_state.get("model_path", ""),
        placeholder=r"C:\Users\you\models\Phi-3-mini-4k-instruct-q4.gguf",
        help="Path to your Phi-3 Mini GGUF file — same one you'd pass with --model on the CLI.",
    )
    db_path= st.text_input("Vector database path", value=DEFAULT_DB_PATH)
    load_clicked=st.button("Load your Crisis Assistant", type="primary", use_container_width=True)
    if load_clicked:
        if not model_path or not Path(model_path).exists():
            st.error("Model file not founf at that path. Double check it and try again.")
        elif not Path(db_path).exists():
            st.error(f"database not found at :'{db_path}'. Run phase_one/ingest.py first.")
        else:
            st.session_state.model_path=model_path
            st.session_state.db_path=db_path
            st.session_state.system_ready=True
    st.divider()
    if st.session_state.get("system_ready"):
        st.success("System Loaded and ready")
        st.subheader("background sync")
        sync_manager=load_sync_manager(st.session_state.db_path)
        st.caption(f"Check every {SYNC_POLL_INTERVAL_SEC // 60} min when online, "
                   "Offline is unaffected either ways."
                   )
        if st.button("Sync now", use_container_width=True):
            with st.spinner("Check for updates.."):
                result=sync_manager.check_and_sync_once()
            if result["status"]=="offline":
                st.info("Currently offline, nothing to sync.")
            elif result["status"]=="no_sources":
                st.info("No sources configured yet , check your sync/sources.json")
            else:
                st.success(
                    f"Updated :{result['updated'] or 'none'} |"
                    f"Unchanged: {len(result['unchanged'])} |"
                    f"Failed: {result['failed'] or 'none'}"
                )
        st.divider()
        if st.button("Clear conversation", use_container_width=True):
            st.session_state["messages"]=[]
            st.rerun()
    else:
        st.info("Enter your model path above and click **Load Crisis RAG** to begin." )


st.title("Crisis Rag")
st.caption("Offline-first crisis assistance. Answers are grounded in the local knowledge base and are not a substitute for professional emergency services")
if "messages" not in st.session_state:
    st.session_state.messages=[]

if not st.session_state.get("system_ready"):
    st.warning("Load the system from the sidebar before asking any question")
    st.stop()

agent=load_agent(st.session_state.db_path, st.session_state.model_path)

# Replay conversation history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "assistant" and msg.get("meta"):
            meta = msg["meta"]
            color = INTENT_COLORS.get(meta["intent"], "#6c757d")
            st.markdown(
                f"<span style='background-color:{color};color:white;padding:2px 8px;"
                f"border-radius:10px;font-size:0.8em;'>{meta['intent']}</span> "
                f"<span style='font-size:0.8em;color:#888;'>"
                f"confidence: {meta['confidence']} · {meta['iterations']} search iteration(s) · "
                f"{meta['latency']:.1f}s</span>",
                unsafe_allow_html=True,
            )
            if meta["sources"]:
                with st.expander(f"Sources ({len(meta['sources'])})"):
                    for s in meta["sources"]:
                        st.markdown(f"- **{s['source']}** — retrieval score: {s['score']:.3f}")

#next question
query=st.chat_input("Describe your situation...")
if query:
    st.session_state.messages.append({"role":"user","content":query})
    with st.chat_message("user"):
        st.markdown(query)
    with st.chat_message("assistant"):
        with st.spinner("Classifying and searching"):
            t0=time.time()
            try:
                response=agent.run(query)
                latency=time.time()-t0
                error=None
            except Exception as e:
                response=None
                latency=time.time()-t0
                error=str(e)
        if error:
            st.error(f"something went wrong generating a response: {error}")
            st.session_state.messages.append({
                "role":"assistant",
                "content":f"Error:{error}",
                "meta":None ,
            })
        else:
            st.markdown(response.answer)
            color=INTENT_COLORS.get(response.intent,"#6c757d")
            st.markdown(
                f"<span style='background-color:{color};color:white;padding:2px 8px;'>{response.intent}</span>"
                f"<span style='font-size:0.8em;color:#888;'>"
                f"confidence:{response.confidence}."
                f"{response.iterations} search iterations"
                f"{latency:.1f}s</span>",
                unsafe_allow_html=True,
            )
            if response.sources:
                with st.expander(f"Sources ({len(response.sources)})"):
                    for s in response.sources:
                        st.markdown(f"- **{s['source']}** — retrieval score: {s['score']:.3f}")
            st.session_state.messages.append({
                "role":"assistant",
                "content":response.answer,
                "meta":{
                    "intent":response.intent,
                    "confidence":response.confidence,
                    "iterations":response.iterations,
                    "latency":latency,
                    "sources":response.sources,
                },
            })
