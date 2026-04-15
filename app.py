"""Agent Design Workshop.

Run locally with:
    streamlit run app.py

This is a glass-box teaching app. Cases are loaded from markdown files in
`cases/*.md`, and the agent workflow is intentionally visible and step-driven.
"""

from __future__ import annotations

import copy
import glob
import html
import json
import math
import os
import re
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import streamlit as st


APP_TITLE = "Agent Design Workshop"
CASE_DIR = os.path.join(os.path.dirname(__file__), "cases")
MEMORY_STORE_FILE = os.path.join(os.path.dirname(__file__), "central_memory_store.json")
DATASET_DIR = os.path.join(os.path.dirname(__file__), "datasets")
CONTACT_DATASET_FILE = os.path.join(DATASET_DIR, "contacts.json")
CHAT_TRANSCRIPT_HEIGHT = 370
WORKSPACE_PANEL_HEIGHT = 735

GRAPH_NODE_DEFS = [
    ("User Request", "human"),
    ("Parse Request", "reasoning"),
    ("Read Temporary Memory", "memory"),
    ("Read Central Memory", "memory"),
    ("Build Plan", "reasoning"),
    ("Decision Layer", "reasoning"),
    ("Select Tool", "tool"),
    ("Validate Input", "validation"),
    ("Execute Tool", "tool"),
    ("Validate Output", "validation"),
    ("Policy Check", "policy"),
    ("Human Approval", "human"),
    ("Ask User", "human"),
    ("Update Memory", "memory"),
    ("Log Event", "system"),
    ("Evaluate Run", "reasoning"),
    ("Final Response", "reasoning"),
]

DEFAULT_TOOL_CATALOG = {
    "ask_user_for_missing_info": {
        "label": "Ask Follow-up Questions",
        "category": "read",
        "signature": "ask_user_for_missing_info(question)",
        "description": "Prompts the user for missing information.",
        "severity_label": "L",
    },
    "wait_for_answer": {
        "label": "Wait for Answer",
        "category": "interaction",
        "signature": "wait_for_answer(outstanding_question_id, expected_fields)",
        "description": "Pauses execution until the needed answer arrives and then structures it for the workflow.",
        "severity_label": "L",
    },
    "lookup_contact_email": {
        "label": "Search User Contact List",
        "category": "read",
        "signature": "lookup_contact_email(attendee_name)",
        "description": "Looks up a known contact from a local dataset of contacts, recent emails, and meeting history.",
        "severity_label": "L",
    },
    "check_calendar_availability": {
        "label": "Read Calendar Free/Busy",
        "category": "read",
        "signature": "check_calendar_availability(attendee, timeframe, duration, timezone)",
        "description": "Returns mock candidate meeting slots from a fake calendar.",
        "severity_label": "L",
    },
    "draft_email_to_contact": {
        "label": "Draft Invitation Email",
        "category": "write",
        "signature": "draft_email_to_contact(attendee, email, candidate_times, duration)",
        "description": "Creates a draft email or invitation artifact.",
        "severity_label": "M",
    },
    "create_draft_calendar_event": {
        "label": "Create Draft Calendar Event",
        "category": "write",
        "signature": "create_draft_calendar_event(attendee, email, candidate_times, duration)",
        "description": "Creates a draft calendar event without sending it.",
        "severity_label": "M",
    },
    "save_preference_to_central_memory": {
        "label": "Save Preference",
        "category": "write",
        "signature": "save_preference_to_central_memory(key, value)",
        "description": "Writes a durable preference into central memory.",
        "severity_label": "M",
    },
    "send_calendar_invite": {
        "label": "Send Calendar Invite",
        "category": "action",
        "signature": "send_calendar_invite(attendee, email, slot, subject)",
        "description": "Simulates an irreversible external action.",
        "severity_label": "H",
    },
    "send_external_message": {
        "label": "Send External Email",
        "category": "action",
        "signature": "send_external_message(attendee, email, subject)",
        "description": "Simulates an irreversible external outbound message.",
        "severity_label": "H",
    },
    "modify_calendar_entry": {
        "label": "Modify Calendar Entry",
        "category": "action",
        "signature": "modify_calendar_entry(event_id, updates)",
        "description": "Simulates updating an existing calendar event.",
        "severity_label": "H",
    },
}

TOOL_REFERENCE_ROWS = [
    {
        "Risk": "L",
        "Task Name": "Ask Follow-up Questions",
        "Input": "Missing or ambiguous meeting details",
        "Task": "Ask the user for missing information such as who the contact is, preferred time, duration, purpose, or format of meeting",
        "Output": "Clarified user inputs and updated task context",
    },
    {
        "Risk": "L",
        "Task Name": "Wait for Answer",
        "Input": "Outstanding question id and expected fields",
        "Task": "Pause execution until the user provides an answer, then capture and structure that response for the workflow",
        "Output": "User answer, parsed fields, and completion status",
    },
    {
        "Risk": "L",
        "Task Name": "Search User Contact List",
        "Input": "Contact name or partial identifier",
        "Task": "Search the user's address book or known contacts to identify the intended person and retrieve matching contact details",
        "Output": "Matching contact records or a list of possible matches",
    },
    {
        "Risk": "L",
        "Task Name": "Read Calendar Free/Busy",
        "Input": "Date range, duration, and scheduling preferences",
        "Task": "Check the user's calendar for available time slots without changing any events",
        "Output": "List of available meeting times",
    },
    {
        "Risk": "M",
        "Task Name": "Draft Invitation Email",
        "Input": "Recipient, meeting details, and proposed time options",
        "Task": "Prepare an email draft suggesting times or confirming a meeting, without sending it",
        "Output": "Draft email ready for user review",
    },
    {
        "Risk": "M",
        "Task Name": "Create Draft Calendar Event",
        "Input": "Attendee name, time, duration, and meeting metadata",
        "Task": "Prepare a calendar event draft without sending or finalizing it",
        "Output": "Draft calendar event ready for approval",
    },
    {
        "Risk": "H",
        "Task Name": "Send External Email",
        "Input": "Approved email draft, recipient, and final content",
        "Task": "Send an email to a person outside the organization or to any external recipient",
        "Output": "Sent email and delivery confirmation or status",
    },
    {
        "Risk": "H",
        "Task Name": "Send Calendar Invite",
        "Input": "Approved event details, attendee, date/time, and invite settings",
        "Task": "Send a calendar invitation to an attendee",
        "Output": "Calendar invite sent and event created",
    },
    {
        "Risk": "H",
        "Task Name": "Modify Calendar Entry",
        "Input": "Existing event ID and requested changes",
        "Task": "Change an existing calendar event, such as moving time, changing attendees, or updating details",
        "Output": "Updated calendar entry and change confirmation",
    },
]

RULE_REFERENCE_ROWS = [
    {
        "Rule ID": "rule_no_internet",
        "Rule Name": "No Internet Access",
        "Rule Type": "Hard",
        "Rule Text": "Do not go onto the internet.",
        "Scope": "Global",
        "Default Action": "Block all web access",
        "Override Allowed": "Yes",
        "Override Condition": "Only when Lutz explicitly requests internet use",
        "Status": "Active",
    },
    {
        "Rule ID": "rule_default_meeting_30min",
        "Rule Name": "Standard Meeting Length",
        "Rule Type": "Default",
        "Rule Text": "Lutz normally does 30-minute meetings.",
        "Scope": "Scheduling",
        "Default Action": "Use 30 minutes if duration is missing",
        "Override Allowed": "Yes",
        "Override Condition": "If the user specifies another duration",
        "Status": "Active",
    },
]

TOOL_DOCUMENT_ROWS = {
    "lookup_contact_email": {
        "Name": "Search Contacts",
        "Type": "tool",
        "Purpose": "Find the intended person in the user's contact source and return the best matching contact record",
        "Input": "`person_name: string`",
        "Input Check": "Must contain a plausible human name; reject empty or ambiguous non-name text",
        "Output": "`match_status, contact_name, email?, confidence`",
        "Output Check": "Must follow schema; email only if verified",
        "Activities": "read-only",
        "Approval": "none",
        "State": "Durable: contacts source. Temporary: session memory",
        "What should happen when this step fails": "If no confident match, ask user to clarify the person; if multiple matches, return options",
        "Risks / Limits": "Limited to connected contact source; cannot discover unknown people",
    },
    "ask_user_for_missing_info": {
        "Name": "Ask Clarifying Question",
        "Type": "interaction",
        "Purpose": "Ask the user only for missing fields needed to continue scheduling",
        "Input": "`missing_fields: [contact, date_or_range, time_or_preference, duration, purpose]`",
        "Input Check": "Only allowed missing fields may be requested",
        "Output": "`single user-facing question`",
        "Output Check": "Must ask only for missing fields; no extra requests",
        "Activities": "user chat",
        "Approval": "none",
        "State": "Temporary: session memory and transcript",
        "What should happen when this step fails": "Rewrite into one short plain-language question; if repeated failure, escalate to manual completion",
        "Risks / Limits": "Depends on user response quality; pauses the workflow",
    },
    "wait_for_answer": {
        "Name": "Wait for Answer",
        "Type": "interaction",
        "Purpose": "Pause execution until the user provides an answer, then capture and structure the response for the workflow",
        "Input": "`outstanding_question_id, expected_fields`",
        "Input Check": "There must be an active unanswered question in state",
        "Output": "`user_answer, parsed_fields, completion_status`",
        "Output Check": "Parsed fields must map only to expected fields; unresolved ambiguity must remain marked unresolved",
        "Activities": "none / user-response wait",
        "Approval": "none",
        "State": "Temporary: session memory, pending workflow state",
        "What should happen when this step fails": "If no usable answer arrives, keep state open and prompt again later; if partial answer arrives, update known fields and continue only where possible",
        "Risks / Limits": "Cannot force completion; user may answer partially, ambiguously, or off-topic",
    },
    "check_calendar_availability": {
        "Name": "Check Calendar Availability",
        "Type": "tool",
        "Purpose": "Read free/busy information and return candidate time slot (one) without making changes",
        "Input": "`date_range, duration, timezone`",
        "Input Check": "Must have valid range and duration; timezone required or default applied",
        "Output": "`candidate_slots[]`",
        "Output Check": "Must return structured slots in user timezone",
        "Activities": "read-only",
        "Approval": "none",
        "State": "Durable: calendar state. Temporary: session memory",
        "What should happen when this step fails": "If inputs are incomplete, rerun one time, ask for missing info; if no slots found, expand range or offer alternatives",
        "Risks / Limits": "Requires valid calendar access; free/busy only may miss context",
    },
    "create_draft_calendar_event": {
        "Name": "Create Event Draft",
        "Type": "tool",
        "Purpose": "Build a draft calendar event from selected attendee, time, and purpose without sending it",
        "Input": "`attendee_name, attendee_email, slot, duration, title_or_purpose`",
        "Input Check": "All required fields must be present and consistent",
        "Output": "`draft_event`",
        "Output Check": "Must follow event schema and remain unsent",
        "Activities": "drafts",
        "Approval": "draft-only",
        "State": "Temporary: draft artifact and session memory",
        "What should happen when this step fails": "Resolve missing contact or slot first; if draft creation fails, retry once and surface the issue",
        "Risks / Limits": "Draft quality depends on earlier steps; does not confirm attendee availability",
    },
    "send_calendar_invite": {
        "Name": "Send Calendar Invite",
        "Type": "tool",
        "Purpose": "Send the approved calendar event to the attendee and write the event to the calendar",
        "Input": "`approved_draft_event`",
        "Input Check": "Must confirm explicit approval and a valid draft",
        "Output": "`send_status, event_id?`",
        "Output Check": "Must return sent/failed state in schema",
        "Activities": "sends, calendar writes",
        "Approval": "approval-first",
        "State": "Durable: calendar event, run log, approval record",
        "What should happen when this step fails": "If approval missing, stop; if send fails, surface error and keep draft for retry",
        "Risks / Limits": "Highest side-effect step; must never run without approval",
    },
}


def summarize_component_value(value: Any) -> str:
    if value in (None, "", [], {}):
        return "none"
    if isinstance(value, list):
        return ", ".join(str(item) for item in value) if value else "none"
    if isinstance(value, dict):
        parts = []
        for key, item in value.items():
            if isinstance(item, list):
                rendered_item = ", ".join(str(entry) for entry in item)
            elif isinstance(item, dict):
                rendered_item = ", ".join(f"{inner_key}: {inner_value}" for inner_key, inner_value in item.items())
            else:
                rendered_item = str(item)
            parts.append(f"{key}: {rendered_item}")
        return "; ".join(parts) if parts else "none"
    return str(value)


def tool_document_row(tool_name: str) -> Dict[str, str]:
    return TOOL_DOCUMENT_ROWS.get(tool_name, {})


def tool_component_type(tool_name: str) -> str:
    document = tool_document_row(tool_name)
    if document.get("Type"):
        return document["Type"]
    if tool_name == "ask_user_for_missing_info":
        return "control surface"
    if tool_name == "save_preference_to_central_memory":
        return "fact memory"
    return "workflow"


def tool_component_purpose(step: Dict[str, Any], definition: Dict[str, Any]) -> str:
    document = tool_document_row(step["tool_call"]["name"])
    if document.get("Purpose"):
        return document["Purpose"]
    reference = next((row for row in TOOL_REFERENCE_ROWS if row["Task Name"] == definition["label"]), None)
    if reference:
        return reference["Task"]
    return definition["description"]


def tool_component_activities(tool_name: str) -> str:
    document = tool_document_row(tool_name)
    if document.get("Activities"):
        return document["Activities"]
    if tool_name in ("lookup_contact_email", "check_calendar_availability"):
        return "read-only"
    if tool_name in ("create_draft_calendar_event", "draft_email_to_contact"):
        return "drafts"
    if tool_name == "send_calendar_invite":
        return "sends, calendar writes"
    if tool_name == "send_external_message":
        return "sends"
    if tool_name == "save_preference_to_central_memory":
        return "labels"
    return "none"


def tool_component_approval(step: Dict[str, Any]) -> str:
    tool_name = step["tool_call"]["name"]
    document = tool_document_row(tool_name)
    if document.get("Approval"):
        return document["Approval"]
    if tool_name == "save_preference_to_central_memory":
        return "policy-gated"
    if tool_name in ("create_draft_calendar_event", "draft_email_to_contact"):
        return "draft-only"
    if step["tool_call"].get("human_approval_required"):
        return "approval-first"
    return "none"


def tool_component_state(tool_name: str) -> str:
    document = tool_document_row(tool_name)
    if document.get("State"):
        return document["State"]
    if tool_name == "lookup_contact_email":
        return "Local contacts dataset and temporary memory"
    if tool_name == "ask_user_for_missing_info":
        return "Chat transcript and temporary memory"
    if tool_name == "check_calendar_availability":
        return "Mock calendar state and temporary memory"
    if tool_name in ("create_draft_calendar_event", "draft_email_to_contact"):
        return "Temporary memory draft artifact"
    if tool_name == "send_calendar_invite":
        return "Approval state, run log, and mock calendar send record"
    if tool_name == "send_external_message":
        return "Approval state and run log"
    if tool_name == "save_preference_to_central_memory":
        return "Central memory store"
    return "Session state"


def tool_component_limits(tool_name: str, definition: Dict[str, Any], step: Dict[str, Any]) -> str:
    document = tool_document_row(tool_name)
    if document.get("Risks / Limits"):
        return document["Risks / Limits"]
    custom_limits = {
        "lookup_contact_email": "Low-risk local lookup only. It cannot use the internet and fails if the contact is not in the classroom dataset.",
        "ask_user_for_missing_info": "Depends on reply quality. The workflow pauses until the user answers with safe plain-language text.",
        "check_calendar_availability": "Uses a fake calendar only. It needs a valid duration and timezone to return sensible slots.",
        "create_draft_calendar_event": "Creates a draft only. It still depends on a known contact and at least one candidate slot.",
        "draft_email_to_contact": "Creates a draft only. It needs a known recipient and candidate times before the draft is useful.",
        "send_calendar_invite": "High-side-effect step. It must stop until approval is granted and uses the mock invite sender only.",
        "send_external_message": "High-side-effect step. It must stop until approval is granted and only simulates external delivery.",
        "save_preference_to_central_memory": "Durable write path. It should not store secrets and may require approval before persistence.",
    }
    policy = step["tool_call"].get("policy_check", {})
    policy_note = ""
    if policy.get("checked") and policy.get("escalation"):
        policy_note = " " + str(policy["escalation"])
    return custom_limits.get(tool_name, definition["description"]) + policy_note


def tool_component_name(tool_name: str, definition: Dict[str, Any]) -> str:
    document = tool_document_row(tool_name)
    return document.get("Name", definition["label"])


def tool_component_input(tool_name: str, rendered_input: Any, tool_record: Optional[Dict[str, Any]]) -> str:
    document = tool_document_row(tool_name)
    if document.get("Input"):
        return document["Input"]
    return summarize_component_value(tool_record["input_payload"] if tool_record else rendered_input)


def tool_component_output(tool_name: str, rendered_output: Any, tool_record: Optional[Dict[str, Any]]) -> str:
    document = tool_document_row(tool_name)
    if document.get("Output"):
        return document["Output"]
    return summarize_component_value(tool_record["raw_output"] if tool_record else rendered_output)


def tool_component_failure_behavior(tool_name: str, step: Dict[str, Any], tool_record: Optional[Dict[str, Any]]) -> str:
    document = tool_document_row(tool_name)
    if document.get("What should happen when this step fails"):
        return document["What should happen when this step fails"]
    return task_fallback_text(step, tool_record)


def execution_tool_overview_rows(run: Optional[Dict[str, Any]], case: Dict[str, Any]) -> List[Dict[str, str]]:
    rows = []
    variables = run["variables"] if run is not None else {}
    tool_records = executed_tool_call_map(run) if run is not None else {}
    execution_steps = execution_tool_steps(case)
    step_by_tool_name = {}
    ordered_tool_names = []

    for tool_name in case.get("tools_available", []):
        if tool_name not in ordered_tool_names:
            ordered_tool_names.append(tool_name)

    for step in execution_steps:
        tool_name = step["tool_call"]["name"]
        step_by_tool_name.setdefault(tool_name, step)
        if tool_name not in ordered_tool_names:
            ordered_tool_names.append(tool_name)

    for tool_name in ordered_tool_names:
        step = step_by_tool_name.get(
            tool_name,
            {
                "id": tool_name,
                "tool_call": {
                    "name": tool_name,
                    "input_payload": {},
                    "raw_output": {},
                    "human_approval_required": False,
                },
            },
        )
        definition = find_tool_definition(tool_name)
        tool_record = tool_records.get(step["id"])
        rendered_input = render_templates(step["tool_call"]["input_payload"], variables)
        rendered_output = render_templates(step["tool_call"]["raw_output"], variables)
        rows.append(
            {
                "Name": tool_component_name(tool_name, definition),
                "Type": tool_component_type(tool_name),
                "Purpose": tool_component_purpose(step, definition),
                "Input": tool_component_input(tool_name, rendered_input, tool_record),
                "Output": tool_component_output(tool_name, rendered_output, tool_record),
                "Activities": tool_component_activities(tool_name),
                "Approval": tool_component_approval(step),
                "State": tool_component_state(tool_name),
                "What should happen when this step fails": tool_component_failure_behavior(tool_name, step, tool_record),
                "Risks / Limits": tool_component_limits(tool_name, definition, step),
            }
        )
    return rows


def now_iso() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


def new_id(prefix: str) -> str:
    return prefix + "_" + uuid.uuid4().hex[:8]


def to_json(data: Any) -> str:
    return json.dumps(data, indent=2, sort_keys=False)


def estimate_tokens(*parts: str) -> int:
    text = " ".join(part for part in parts if part)
    return max(1, math.ceil(len(text) / 4))


def template_string(text: str, variables: Dict[str, Any]) -> str:
    def replace(match: re.Match[str]) -> str:
        key = match.group(1)
        value = variables.get(key)
        if value is None:
            return "{" + key + "}"
        if isinstance(value, (dict, list)):
            return json.dumps(value)
        return str(value)

    return re.sub(r"\{([a-zA-Z0-9_]+)\}", replace, text)


def shorten_phrase(text: str, max_words: int = 3) -> str:
    words = [word for word in re.findall(r"[A-Za-z0-9']+", text)]
    if not words:
        return ""
    return " ".join(words[:max_words]).lower()


def render_templates(value: Any, variables: Dict[str, Any]) -> Any:
    if isinstance(value, str):
        return template_string(value, variables)
    if isinstance(value, list):
        return [render_templates(item, variables) for item in value]
    if isinstance(value, dict):
        return {key: render_templates(item, variables) for key, item in value.items()}
    return value


def parse_case_markdown(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as handle:
        text = handle.read()

    match = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text, re.S)
    if not match:
        raise ValueError("Case file must start with JSON front matter between --- markers: " + path)

    metadata = json.loads(match.group(1))
    metadata["teacher_notes"] = match.group(2).strip()
    metadata["path"] = path
    return metadata


def load_cases() -> List[Dict[str, Any]]:
    paths = sorted(glob.glob(os.path.join(CASE_DIR, "*.md")))
    return [parse_case_markdown(path) for path in paths]


def load_json_file(path: str, default: Any) -> Any:
    if not os.path.exists(path):
        return copy.deepcopy(default)
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except (json.JSONDecodeError, OSError):
        return copy.deepcopy(default)


def load_contact_dataset() -> Dict[str, List[Dict[str, Any]]]:
    default = {
        "contacts": [],
        "recent_emails": [],
        "meeting_history": [],
    }
    loaded = load_json_file(CONTACT_DATASET_FILE, default)
    if not isinstance(loaded, dict):
        return copy.deepcopy(default)
    dataset = copy.deepcopy(default)
    for key in dataset:
        if isinstance(loaded.get(key), list):
            dataset[key] = loaded[key]
    return dataset


def normalize_lookup_text(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def name_match_score(query: str, candidate: str) -> int:
    normalized_query = normalize_lookup_text(query)
    normalized_candidate = normalize_lookup_text(candidate)
    if not normalized_query or not normalized_candidate:
        return 0
    if normalized_query == normalized_candidate:
        return 10

    query_tokens = set(normalized_query.split())
    candidate_tokens = set(normalized_candidate.split())
    overlap = len(query_tokens & candidate_tokens)
    if normalized_query in normalized_candidate or normalized_candidate in normalized_query:
        overlap += 2
    return overlap


def search_named_records(query: str, records: List[Dict[str, Any]], name_field: str = "name") -> List[Dict[str, Any]]:
    matches = []
    for record in records:
        score = name_match_score(query, str(record.get(name_field, "")))
        if score <= 0:
            continue
        enriched = copy.deepcopy(record)
        enriched["match_score"] = score
        matches.append(enriched)
    matches.sort(key=lambda item: (-item["match_score"], str(item.get(name_field, ""))))
    return matches


def lookup_contact_dataset(attendee_name: str) -> Dict[str, Any]:
    dataset = load_contact_dataset()
    contact_matches = search_named_records(attendee_name, dataset["contacts"])
    recent_email_matches = search_named_records(attendee_name, dataset["recent_emails"])
    meeting_history_matches = search_named_records(attendee_name, dataset["meeting_history"])

    resolved_contact = None
    outcome = "no_match"
    if contact_matches:
        if len(contact_matches) == 1 or contact_matches[0]["match_score"] > contact_matches[1]["match_score"]:
            resolved_contact = {
                "name": contact_matches[0].get("name", ""),
                "email": contact_matches[0].get("email", ""),
            }
            outcome = "one_clear_match"
        else:
            outcome = "multiple_matches"

    display_output = {
        "match_outcome": outcome,
        "contact_matches": [
            {"name": item.get("name", ""), "email": item.get("email", "")}
            for item in contact_matches[:3]
        ],
        "recent_email_matches": [
            {"name": item.get("name", ""), "email": item.get("email", ""), "subject": item.get("subject", "")}
            for item in recent_email_matches[:3]
        ],
        "meeting_history_matches": [
            {"name": item.get("name", ""), "email": item.get("email", ""), "title": item.get("title", "")}
            for item in meeting_history_matches[:3]
        ],
        "resolved_contact": resolved_contact,
    }
    return {
        "contacts": contact_matches,
        "recent_emails": recent_email_matches,
        "meeting_history": meeting_history_matches,
        "resolved_contact": resolved_contact,
        "outcome": outcome,
        "display_output": display_output,
    }


def keyword_case_score(message: str, case: Dict[str, Any]) -> int:
    lowered = message.lower()
    score = 0
    for hint in case.get("route_hints", []):
        hint_lower = hint.lower()
        if hint_lower in lowered:
            score += max(3, len(hint_lower.split()) + 1)
        else:
            words = [word for word in re.findall(r"[a-z0-9]+", hint_lower) if len(word) > 2]
            score += sum(1 for word in words if word in lowered)
    return score


def route_message_to_case(cases: List[Dict[str, Any]], message: str, config: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    if config["llm_mode"] != "Mock classroom model":
        case_lines = []
        for case in cases:
            case_lines.append(
                case["id"]
                + ": "
                + case["description"]
                + " | route hints: "
                + ", ".join(case.get("route_hints", []))
            )
        router_prompt = (
            "Choose the best case id for the user request. Return only the case id.\n\n"
            + "\n".join(case_lines)
        )
        response = call_llm(
            config,
            "You are a hidden router for a teaching app. Return only one case id.",
            "User request:\n" + message + "\n\nCases:\n" + router_prompt,
            "",
        )
        lowered = response["text"].strip().lower()
        for case in cases:
            if case["id"].lower() in lowered:
                return (
                    case,
                    {
                        "mode": response["mode"],
                        "matched_case_id": case["id"],
                        "reason": response["text"].strip() or "Matched by live router.",
                        "error": response["error"],
                    },
                )

    scored = [(keyword_case_score(message, case), case) for case in cases]
    scored.sort(key=lambda item: item[0], reverse=True)
    best_score, best_case = scored[0]
    reason = "Matched by hidden keyword routing."
    if best_score <= 0:
        best_case = cases[0]
        reason = "No strong match found; used the default internal workflow."
    return (
        best_case,
        {
            "mode": "keyword",
            "matched_case_id": best_case["id"],
            "reason": reason,
            "error": "",
        },
    )


def build_memory_entry(raw: Dict[str, Any], memory_type: str, run_id: Optional[str] = None) -> Dict[str, Any]:
    created = raw.get("created_at", now_iso())
    entry = {
        "id": raw.get("id", new_id("mem")),
        "memory_type": memory_type,
        "key": raw["key"],
        "value": raw["value"],
        "source": raw.get("source", "case"),
        "created_at": created,
        "origin": raw.get("origin", "inferred"),
        "editable": raw.get("editable", memory_type == "temporary"),
        "should_persist": raw.get("should_persist", memory_type == "central"),
        "lifecycle_status": raw.get("lifecycle_status", "active"),
    }
    if run_id:
        entry["run_id"] = run_id
    return entry


def load_memory_store() -> Dict[str, List[Dict[str, Any]]]:
    if not os.path.exists(MEMORY_STORE_FILE):
        return {}
    try:
        with open(MEMORY_STORE_FILE, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        if isinstance(data, dict):
            return data
    except (json.JSONDecodeError, OSError):
        pass
    return {}


def save_memory_store(store: Dict[str, List[Dict[str, Any]]]) -> None:
    with open(MEMORY_STORE_FILE, "w", encoding="utf-8") as handle:
        json.dump(store, handle, indent=2)


def default_central_memory_for_case(case: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [build_memory_entry(item, "central") for item in case.get("central_memory_defaults", [])]


def default_temporary_memory_for_case(case: Dict[str, Any], run_id: str) -> List[Dict[str, Any]]:
    return [build_memory_entry(item, "temporary", run_id=run_id) for item in case.get("temporary_memory_defaults", [])]


def get_case_central_memory(case: Dict[str, Any]) -> List[Dict[str, Any]]:
    store = load_memory_store()
    case_id = case["id"]
    if case_id not in store:
        store[case_id] = default_central_memory_for_case(case)
        save_memory_store(store)
    return copy.deepcopy(store[case_id])


def save_case_central_memory(case_id: str, entries: List[Dict[str, Any]]) -> None:
    store = load_memory_store()
    store[case_id] = copy.deepcopy(entries)
    save_memory_store(store)


def make_graph_state() -> Dict[str, Dict[str, Any]]:
    graph = {}
    for name, node_type in GRAPH_NODE_DEFS:
        graph[name] = {
            "name": name,
            "node_type": node_type,
            "status": "unvisited",
            "visits": 0,
            "last_note": "",
        }
    return graph


def node_status_priority(status: str) -> int:
    order = {
        "unvisited": 0,
        "visited": 1,
        "current": 2,
        "waiting": 3,
        "retried": 4,
        "failed": 5,
    }
    return order.get(status, 0)


def clear_current_nodes(run: Dict[str, Any]) -> None:
    for node in run["graph_state"].values():
        if node["status"] == "current":
            node["status"] = "visited"


def mark_node(run: Dict[str, Any], node_name: str, status: str, note: str = "") -> None:
    node = run["graph_state"][node_name]
    if status == "visited" and node["status"] in ("waiting", "failed", "retried"):
        return
    if node_status_priority(status) >= node_status_priority(node["status"]):
        node["status"] = status
    node["visits"] += 1
    if note:
        node["last_note"] = note


def add_transition(run: Dict[str, Any], to_node: str, reason: str) -> None:
    from_node = run["last_graph_node"]
    run["state_transitions"].append(
        {
            "from": from_node,
            "to": to_node,
            "time": now_iso(),
            "reason": reason,
        }
    )
    run["last_graph_node"] = to_node


def move_through_nodes(run: Dict[str, Any], nodes: List[Tuple[str, str]], reason: str) -> None:
    clear_current_nodes(run)
    for node_name, status in nodes:
        mark_node(run, node_name, status, reason)
        add_transition(run, node_name, reason)


def log_event(run: Dict[str, Any], event_type: str, node: str, message: str, payload: Any) -> None:
    run["logs"].append(
        {
            "timestamp": now_iso(),
            "event_type": event_type,
            "node": node,
            "message": message,
            "payload": payload,
        }
    )
    mark_node(run, "Log Event", "visited", event_type)


def default_planning_view(user_message: str = "") -> Dict[str, Any]:
    status_text = "empty"
    if user_message:
        status_text = "User writes: '" + user_message + "'"
    return {
        "stage_title": "1. User Writes",
        "status": status_text,
        "activity": "empty",
        "plan_lines": [],
        "previous_plan_lines": [],
        "plan_review_rows": [],
        "structured_data_rows": [],
        "plan_version": "none",
        "execution_status": "none",
        "technology_action": "The next step will parse the chat input with an LLM and extract structured intent.",
        "system_setup": [
            "The chat input is stored exactly as typed.",
            "No plan, structured data, or workflow decision exists yet.",
        ],
    }


def append_message(run: Dict[str, Any], role: str, content: str) -> None:
    run["messages"].append({"role": role, "content": content, "time": now_iso()})


def call_llm(config: Dict[str, Any], system_prompt: str, user_prompt: str, fallback_text: str) -> Dict[str, Any]:
    start = time.time()
    if config["llm_mode"] == "Mock classroom model":
        latency_ms = int((time.time() - start) * 1000)
        return {"text": fallback_text, "mode": "mock", "latency_ms": latency_ms, "error": ""}

    payload = {
        "model": config["model_name"],
        "temperature": config["temperature"],
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    data = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if config["api_key"]:
        headers["Authorization"] = "Bearer " + config["api_key"]

    request = urllib.request.Request(
        config["endpoint_url"],
        data=data,
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=config["timeout_seconds"]) as response:
            body = response.read().decode("utf-8")
        parsed = json.loads(body)
        text = parsed["choices"][0]["message"]["content"]
        latency_ms = int((time.time() - start) * 1000)
        return {"text": text, "mode": "live", "latency_ms": latency_ms, "error": ""}
    except (urllib.error.URLError, urllib.error.HTTPError, KeyError, IndexError, json.JSONDecodeError) as exc:
        latency_ms = int((time.time() - start) * 1000)
        return {"text": fallback_text, "mode": "fallback", "latency_ms": latency_ms, "error": str(exc)}


def generate_step_summary(
    run: Dict[str, Any],
    step: Dict[str, Any],
    config: Dict[str, Any],
    fallback_text: str,
) -> str:
    if not config["use_llm_summary"]:
        return fallback_text
    system_prompt = (
        run["constitution"]
        + "\n\nYou are writing a short teaching summary for a debugger view. "
        + "Use one or two sentences. Do not invent new facts."
    )
    user_prompt = (
        "Step title: "
        + step["title"]
        + "\nCurrent task status: "
        + run["current_task_status"]
        + "\nWorkflow state: "
        + run["current_workflow_state"]
    )
    response = call_llm(config, system_prompt, user_prompt, fallback_text)
    run["metrics"]["llm_calls"] += 1
    run["metrics"]["estimated_tokens"] += estimate_tokens(system_prompt, user_prompt, response["text"])
    if response["error"]:
        log_event(run, "llm_summary_fallback", "Final Response", "Used fallback summary because the LLM call failed.", {"error": response["error"]})
    return response["text"]


def build_run(case: Dict[str, Any], user_message: str) -> Dict[str, Any]:
    run_id = new_id("run")
    central_memory = get_case_central_memory(case)
    default_duration = 30
    default_time_window = "next possible during biz. time"
    default_timezone = "PST"
    for entry in central_memory:
        if entry["key"] == "default_meeting_duration_minutes":
            default_duration = entry["value"]
        elif entry["key"] == "default_meeting_time_window":
            default_time_window = str(entry["value"])
        elif entry["key"] == "default_meeting_timezone":
            default_timezone = str(entry["value"])
    run = {
        "id": run_id,
        "case_id": case["id"],
        "constitution": case["constitution"],
        "messages": [{"role": "user", "content": user_message, "time": now_iso()}],
        "plan": [],
        "plan_rows": [],
        "parsed_intent": "",
        "extracted_entities": {},
        "current_task_status": "Not started",
        "final_answer": "",
        "short_summary": "Run not started yet.",
        "current_workflow_state": "ready",
        "temporary_memory": default_temporary_memory_for_case(case, run_id),
        "central_memory": central_memory,
        "tool_calls": [],
        "reply_checks": [],
        "policy_checks": [],
        "logs": [],
        "graph_state": make_graph_state(),
        "state_transitions": [],
        "last_graph_node": "User Request",
        "current_execution": {},
        "current_step_index": 0,
        "run_status": "ready",
        "planning_view": default_planning_view(user_message),
        "waiting_for_user": False,
        "waiting_prompt": "",
        "waiting_key": "",
        "waiting_rules": [],
        "waiting_last_reply": "",
        "waiting_last_reply_valid": None,
        "waiting_last_reply_errors": [],
        "approval_waiting": False,
        "approval_granted": False,
        "variables": {
            "user_name": case.get("user_name", "Lutz"),
            "initial_user_message": user_message,
            "meeting_duration_minutes": default_duration,
            "meeting_time_window": default_time_window,
            "meeting_timezone": default_timezone,
        },
        "routing": {},
        "evaluation": {},
        "metrics": {
            "llm_calls": 0,
            "tool_calls": 0,
            "estimated_tokens": estimate_tokens(user_message),
        },
        "step_visit_counts": {},
        "started_at": now_iso(),
        "finished_at": "",
    }
    mark_node(run, "User Request", "visited", "Initial request received from the chat interface.")
    log_event(
        run,
        "request_received",
        "User Request",
        "Received the initial user request from the chat interface.",
        {"workflow_id": case["id"], "user_message": user_message},
    )
    return run


def update_run_central_memory(run: Dict[str, Any], case: Dict[str, Any], entries: List[Dict[str, Any]]) -> None:
    run["central_memory"] = copy.deepcopy(entries)
    save_case_central_memory(case["id"], entries)


def add_memory_entries(
    run: Dict[str, Any],
    case: Dict[str, Any],
    entries: List[Dict[str, Any]],
    memory_type: str,
) -> None:
    if not entries:
        return
    rendered_entries = [build_memory_entry(render_templates(item, run["variables"]), memory_type, run["id"]) for item in entries]
    if memory_type == "temporary":
        run["temporary_memory"].extend(rendered_entries)
    else:
        run["central_memory"].extend(rendered_entries)
        update_run_central_memory(run, case, run["central_memory"])
    mark_node(run, "Update Memory", "visited", "Memory changed during execution.")
    for entry in rendered_entries:
        log_event(run, "memory_updated", "Update Memory", "Memory entry written.", {"memory_type": memory_type, "key": entry["key"]})


def find_tool_definition(tool_name: str) -> Dict[str, Any]:
    return DEFAULT_TOOL_CATALOG.get(tool_name, {
        "label": tool_name,
        "category": "read",
        "signature": tool_name + "(...)",
        "description": "Custom case-defined tool.",
        "severity_label": "read-only",
    })


def validate_user_reply(text: str, rules: List[Dict[str, Any]]) -> Dict[str, Any]:
    validators = []
    stripped = text.strip()

    for rule in rules:
        validator = {
            "validator_name": rule["validator_name"],
            "rule_description": rule["rule_description"],
            "passed": True,
            "warnings": [],
            "errors": [],
            "recovery_action": rule.get("recovery_action", ""),
        }
        if rule["type"] == "required_non_empty" and not stripped:
            validator["passed"] = False
            validator["errors"].append("Reply cannot be empty.")
        elif rule["type"] == "no_code_or_commands":
            dangerous_bits = ["```", "<script", "rm -rf", "DROP TABLE", "import os", "curl http", "wget "]
            if any(bit.lower() in stripped.lower() for bit in dangerous_bits):
                validator["passed"] = False
                validator["errors"].append("The reply looks like code or a command, not a normal planning answer.")
        elif rule["type"] == "reasonable_length":
            if len(stripped) > 240:
                validator["warnings"].append("The reply is long; the parser may use only the main instruction.")
        elif rule["type"] == "approval_keyword":
            normalized = normalize_lookup_text(stripped)
            tokens = normalized.split()
            first_token = tokens[0] if tokens else ""
            allowed_values = [normalize_lookup_text(str(value)) for value in rule.get("allowed_values", ["approve", "ok", "k", "lgtm", "sg"])]
            if normalized not in allowed_values and first_token not in allowed_values:
                validator["passed"] = False
                validator["errors"].append("Reply must be approve, OK, k, LGTM, or SG.")
        validators.append(validator)

    if not rules:
        validators.append(
            {
                "validator_name": "Default non-empty reply check",
                "rule_description": "The user reply must contain text.",
                "passed": bool(stripped),
                "warnings": [],
                "errors": [] if stripped else ["Reply cannot be empty."],
                "recovery_action": "Ask the user to respond with a short plain-language answer.",
            }
        )

    return {
        "passed": all(item["passed"] for item in validators),
        "validators": validators,
    }


def handle_chat_submission(cases: List[Dict[str, Any]], config: Dict[str, Any]) -> None:
    message = st.session_state.get("chat_input_text", "").strip()
    if not message:
        return

    run = st.session_state.run
    if run is None or run["run_status"] in ("completed", "blocked", "failed_validation"):
        matched_case, route_info = route_message_to_case(cases, message, config)
        new_run = build_run(matched_case, message)
        new_run["routing"] = route_info
        new_run["current_task_status"] = "User input captured. The workflow is paused before the parsing step."
        new_run["current_workflow_state"] = "ready_to_step"
        new_run["short_summary"] = "The user request is captured. Click Next step to expose the first internal stage."
        log_event(
            new_run,
            "background_workflow_routed",
            "Parse Request",
            "Matched the request to an internal workflow.",
            route_info,
        )
        st.session_state.run = new_run
        sync_history(new_run)
        st.session_state.chat_input_text = ""
        return

    if run["waiting_for_user"]:
        result = validate_user_reply(message, run["waiting_rules"])
        run["waiting_last_reply"] = message
        run["waiting_last_reply_valid"] = result["passed"]
        run["waiting_last_reply_errors"] = [error for item in result["validators"] for error in item["errors"]]
        run["reply_checks"].append(
            {
                "timestamp": now_iso(),
                "prompt": run["waiting_prompt"],
                "reply": message,
                "result": result,
            }
        )
        if result["passed"]:
            run["variables"][run["waiting_key"]] = message
            if run["waiting_key"] == "meeting_purpose_raw":
                run["variables"]["meeting_purpose"] = shorten_phrase(message, 3)
            elif run["waiting_key"] == "approval_reply":
                run["approval_granted"] = True
                run["variables"]["approval_decision"] = "approved"
                run["current_task_status"] = "Approval received. Use Next step in the Execution tab to continue."
                run["current_workflow_state"] = "approval_granted"
                run["short_summary"] = "The approval reply was accepted, so the workflow can continue to the send step."
            run["final_answer"] = message
            append_message(run, "user", message)
            if run["waiting_key"] == "approval_reply":
                append_message(run, "assistant", "Approval received. Use Next step in the Execution tab to continue.")
            log_event(run, "user_reply_received", "Ask User", "User answered the agent question.", {"reply_key": run["waiting_key"], "reply": message})
            log_event(run, "input_validation_passed", "Validate Input", "The user reply passed reply validation.", result["validators"])
            mark_node(run, "Ask User", "visited", "User reply received.")
            run["waiting_for_user"] = False
            run["waiting_prompt"] = ""
            run["waiting_key"] = ""
            run["waiting_rules"] = []
            run["run_status"] = "user_replied"
            current_step_id = run.get("current_execution", {}).get("step_id", "")
            if current_step_id:
                active_case = next((case for case in cases if case["id"] == run.get("case_id")), None)
                active_step = next((step for step in active_case.get("flow", []) if step["id"] == current_step_id), None) if active_case else None
                if active_step and active_step.get("tool_call", {}).get("name") == "wait_for_answer":
                    refreshed_record = build_tool_record(run, active_step)
                    for index, existing in enumerate(run["tool_calls"]):
                        if existing.get("step_id") == current_step_id:
                            run["tool_calls"][index] = refreshed_record
                            break
                    run["current_execution"]["tool_record"] = refreshed_record
        else:
            if run["waiting_key"] == "approval_reply":
                run["current_task_status"] = "Approval not granted yet. The workflow is still waiting for an explicit approval reply."
                run["current_workflow_state"] = "approval_wait_failed"
                run["short_summary"] = "The approval reply did not match an accepted approval keyword, so the workflow asked again."
                append_message(run, "assistant", "I still need explicit approval. Reply with approve, OK, k, LGTM, or SG to continue.")
            else:
                append_message(run, "assistant", "I cannot use that reply yet. Please answer in normal plain language.")
            log_event(run, "input_validation_failed", "Validate Input", "The user reply did not pass safety or structure checks.", result["validators"])
            mark_node(run, "Ask User", "waiting", "Waiting for a safer or clearer reply.")
            run["run_status"] = "waiting_for_user"
            current_step_id = run.get("current_execution", {}).get("step_id", "")
            if current_step_id:
                active_case = next((case for case in cases if case["id"] == run.get("case_id")), None)
                active_step = next((step for step in active_case.get("flow", []) if step["id"] == current_step_id), None) if active_case else None
                if active_step and active_step.get("tool_call", {}).get("name") == "wait_for_answer":
                    refreshed_record = build_tool_record(run, active_step)
                    for index, existing in enumerate(run["tool_calls"]):
                        if existing.get("step_id") == current_step_id:
                            run["tool_calls"][index] = refreshed_record
                            break
                    run["current_execution"]["tool_record"] = refreshed_record
    else:
        append_message(run, "user", message)
        log_event(
            run,
            "unexpected_user_message",
            "User Request",
            "The run was not waiting for user input, so the message was not consumed by the workflow.",
            {"message": message},
        )
        append_message(
            run,
            "assistant",
            "I am already working through the current request. Use Next step in the Execution tab, or reset the conversation to start a new one.",
        )

    st.session_state.chat_input_text = ""


def build_execution_card(run: Dict[str, Any], step: Dict[str, Any], tool_record: Optional[Dict[str, Any]]) -> None:
    run["current_execution"] = {
        "step_id": step["id"],
        "kind": step["kind"],
        "tool_record": copy.deepcopy(tool_record),
    }


def apply_common_step_updates(run: Dict[str, Any], case: Dict[str, Any], step: Dict[str, Any], config: Dict[str, Any], first_time: bool) -> None:
    if step.get("plan_after") and step.get("id") != "handoff_to_execution" and not planning_execution_ready(run):
        run["plan"] = render_templates(step["plan_after"], run["variables"])

    if step.get("planning_view"):
        run["planning_view"] = render_templates(step["planning_view"], run["variables"])
        plan_version = run["planning_view"].get("plan_version")
        if isinstance(plan_version, int) and plan_version > 3:
            run["planning_view"]["status"] = "error: plan revised more than 3 times"
            run["planning_view"]["execution_status"] = "error"
            run["planning_view"]["technology_action"] = "Escalate to a human because the plan changed too many times."
            run["planning_view"].setdefault("system_setup", []).append(
                "Escalation rule fired because the plan version exceeded 3."
            )
            run["run_status"] = "blocked"
            log_event(
                run,
                "planning_escalated",
                "Decision Layer",
                "Escalated planning because the plan version exceeded the classroom limit.",
                {"plan_version": plan_version},
            )

    parsed_intent = step.get("parsed_intent")
    if parsed_intent:
        run["parsed_intent"] = template_string(parsed_intent, run["variables"])

    if step.get("entities_update"):
        rendered_entities = render_templates(step["entities_update"], run["variables"])
        run["extracted_entities"].update(rendered_entities)
        run["variables"].update(rendered_entities)

    if step.get("task_status"):
        run["current_task_status"] = template_string(step["task_status"], run["variables"])

    if step.get("workflow_state"):
        run["current_workflow_state"] = template_string(step["workflow_state"], run["variables"])

    if step.get("memory_writes"):
        memory_writes = render_templates(step["memory_writes"], run["variables"])
        add_memory_entries(run, case, memory_writes.get("temporary", []), "temporary")
        add_memory_entries(run, case, memory_writes.get("central", []), "central")

    if step.get("assistant_message") and first_time:
        append_message(run, "assistant", template_string(step["assistant_message"], run["variables"]))

    update_run_plan_structure(run, step)

    if step.get("final_answer"):
        run["final_answer"] = template_string(step["final_answer"], run["variables"])
        log_event(run, "response_returned", "Final Response", "Updated the final answer field.", {"final_answer": run["final_answer"]})

    summary_fallback = template_string(step.get("summary", run["short_summary"]), run["variables"])
    run["short_summary"] = generate_step_summary(run, step, config, summary_fallback)


def build_tool_record(run: Dict[str, Any], step: Dict[str, Any]) -> Dict[str, Any]:
    raw = render_templates(step["tool_call"], run["variables"])
    tool_name = raw["name"]
    definition = find_tool_definition(tool_name)
    visit_count = run["step_visit_counts"].get(step["id"], 1)
    if visit_count > 1 and step.get("retry_variant"):
        retry_variant = render_templates(step["retry_variant"], run["variables"])
        for key in (
            "why_selected",
            "input_payload",
            "execution_description",
            "raw_output",
            "input_checks",
            "output_checks",
            "policy_check",
            "final_status",
            "retry_note",
            "human_approval_required",
        ):
            if key in retry_variant:
                raw[key] = retry_variant[key]
    if tool_name == "lookup_contact_email":
        lookup_result = lookup_contact_dataset(str(raw["input_payload"].get("attendee_name", "")))
        raw["raw_output"] = lookup_result["display_output"]
        if lookup_result["resolved_contact"]:
            run["variables"]["resolved_contact_email"] = lookup_result["resolved_contact"]["email"]
            run["variables"]["resolved_contact_name"] = lookup_result["resolved_contact"]["name"]
        else:
            output_checks = copy.deepcopy(raw.get("output_checks", []))
            if output_checks:
                output_checks[0]["passed"] = False
                output_checks[0]["errors"] = ["No clear contact match found in the dataset."]
            raw["output_checks"] = output_checks
            raw["final_status"] = "failed"
    elif tool_name == "wait_for_answer":
        expected_fields = raw.get("input_payload", {}).get("expected_fields", [])
        if step.get("wait_for_user"):
            answer_key = step["wait_for_user"]["store_as"]
            answer_value = str(run["variables"].get(answer_key, ""))
            parsed_fields: Dict[str, Any] = {}
            completion_status = "waiting"
            invalid_wait_reply = (
                run.get("current_execution", {}).get("step_id") == step["id"]
                and run.get("waiting_last_reply_valid") is False
            )
            if answer_value:
                completion_status = "complete"
                if expected_fields:
                    expected_field = str(expected_fields[0])
                    if expected_field == "purpose":
                        parsed_fields[expected_field] = run["variables"].get("meeting_purpose", answer_value)
                    elif expected_field == "approval_decision":
                        parsed_fields[expected_field] = "approved"
                    else:
                        parsed_fields[expected_field] = answer_value
            elif invalid_wait_reply:
                completion_status = "rejected"
            raw["raw_output"] = {
                "user_answer": answer_value if answer_value else (run.get("waiting_last_reply", "") if invalid_wait_reply else ""),
                "parsed_fields": parsed_fields,
                "completion_status": completion_status,
            }
            output_checks = copy.deepcopy(raw.get("output_checks", []))
            if output_checks:
                if completion_status != "complete":
                    output_checks[0]["passed"] = False
                    output_checks[0]["warnings"] = []
                    if completion_status == "rejected":
                        output_checks[0]["errors"] = run.get("waiting_last_reply_errors", []) or ["The reply did not pass validation."]
                    else:
                        output_checks[0]["errors"] = ["A usable user answer has not arrived yet."]
                else:
                    output_checks[0]["passed"] = True
                    output_checks[0]["warnings"] = []
                    output_checks[0]["errors"] = []
            raw["output_checks"] = output_checks
        elif expected_fields == ["approval_decision"]:
            decision = "approved" if run.get("approval_granted") else ""
            raw["raw_output"] = {
                "user_answer": decision,
                "parsed_fields": {"approval_decision": decision} if decision else {},
                "completion_status": "complete" if decision else "waiting",
            }

    input_checks = raw.get("input_checks", [])
    output_checks = raw.get("output_checks", [])
    input_pass = all(item["passed"] for item in input_checks) if input_checks else True
    output_pass = all(item["passed"] for item in output_checks) if output_checks else True
    policy_result = raw.get(
        "policy_check",
        {
            "policy_name": "No extra policy",
            "policy_purpose": "No special policy applied.",
            "checked": False,
            "passed": True,
            "action": "allowed",
            "escalation": "",
        },
    )
    return {
        "id": new_id("tool"),
        "step_id": step["id"],
        "tool_name": tool_name,
        "tool_label": definition["label"],
        "tool_category": definition["category"],
        "signature": definition["signature"],
        "description": definition["description"],
        "side_effect_severity": definition["severity_label"],
        "why_selected": raw["why_selected"],
        "input_payload": raw["input_payload"],
        "execution_description": raw["execution_description"],
        "raw_output": raw["raw_output"],
        "input_validation_result": {
            "passed": input_pass,
            "errors": [error for item in input_checks for error in item["errors"]],
            "warnings": [warning for item in input_checks for warning in item["warnings"]],
        },
        "output_validation_result": {
            "passed": output_pass,
            "errors": [error for item in output_checks for error in item["errors"]],
            "warnings": [warning for item in output_checks for warning in item["warnings"]],
        },
        "input_checks": input_checks,
        "output_checks": output_checks,
        "policy_check_result": policy_result,
        "final_status": raw.get("final_status", "passed"),
        "retry_note": raw.get("retry_note", ""),
        "human_approval_required": raw.get("human_approval_required", False),
    }


def handle_tool_step(run: Dict[str, Any], case: Dict[str, Any], step: Dict[str, Any], config: Dict[str, Any], first_time: bool) -> Tuple[bool, Optional[Dict[str, Any]]]:
    effective_step = copy.deepcopy(step)
    visit_count = run["step_visit_counts"].get(step["id"], 1)
    if visit_count > 1 and step.get("retry_variant"):
        retry_variant = render_templates(step["retry_variant"], run["variables"])
        for key in ("task_status", "workflow_state", "summary", "assistant_message", "memory_writes", "entities_update", "final_answer"):
            if key in retry_variant:
                effective_step[key] = retry_variant[key]

    tool_record = build_tool_record(run, effective_step)
    if first_time:
        run["tool_calls"].append(tool_record)
        run["metrics"]["tool_calls"] += 1
        run["metrics"]["estimated_tokens"] += estimate_tokens(tool_record["tool_name"], to_json(tool_record["input_payload"]), to_json(tool_record["raw_output"]))
    else:
        for index, existing in enumerate(run["tool_calls"]):
            if existing.get("step_id") == step["id"]:
                run["tool_calls"][index] = tool_record
                break

    statuses = [
        ("Decision Layer", "visited"),
        ("Select Tool", "visited"),
        ("Validate Input", "failed" if not tool_record["input_validation_result"]["passed"] else "visited"),
        ("Execute Tool", "retried" if tool_record["retry_note"] else "visited"),
        ("Validate Output", "failed" if not tool_record["output_validation_result"]["passed"] else "visited"),
        ("Policy Check", "failed" if not tool_record["policy_check_result"]["passed"] else "visited"),
    ]
    if tool_record["human_approval_required"]:
        statuses.append(("Human Approval", "waiting"))
    if effective_step.get("wait_for_user"):
        statuses.append(("Ask User", "waiting"))
    move_through_nodes(run, statuses, effective_step["title"])

    if first_time:
        log_event(run, "tool_selected", "Select Tool", "Selected a tool for the next action.", {"tool_name": tool_record["tool_name"], "why_selected": tool_record["why_selected"]})
        log_event(
            run,
            "input_validation_passed" if tool_record["input_validation_result"]["passed"] else "input_validation_failed",
            "Validate Input",
            "Finished input validation for the tool call.",
            tool_record["input_checks"],
        )
        log_event(
            run,
            "input_safety_check",
            "Validate Input",
            "Stored the input safety review for this task.",
            {
                "step_id": step["id"],
                "tool_name": tool_record["tool_name"],
                "passed": tool_record["input_validation_result"]["passed"],
                "checks": tool_record["input_checks"],
            },
        )
        log_event(run, "tool_executed", "Execute Tool", "Executed the tool in the scripted workflow.", {"tool_name": tool_record["tool_name"], "raw_output": tool_record["raw_output"]})
        log_event(
            run,
            "output_validation_passed" if tool_record["output_validation_result"]["passed"] else "output_validation_failed",
            "Validate Output",
            "Finished output validation for the tool call.",
            tool_record["output_checks"],
        )
        log_event(
            run,
            "output_safety_check",
            "Validate Output",
            "Stored the output safety review for this task.",
            {
                "step_id": step["id"],
                "tool_name": tool_record["tool_name"],
                "passed": tool_record["output_validation_result"]["passed"],
                "checks": tool_record["output_checks"],
            },
        )
        log_event(
            run,
            "policy_checked" if tool_record["policy_check_result"]["passed"] else "policy_blocked",
            "Policy Check",
            "Applied policy checks for the tool call.",
            tool_record["policy_check_result"],
        )
        run["policy_checks"].append(
            {
                "policy_name": tool_record["policy_check_result"]["policy_name"],
                "policy_purpose": tool_record["policy_check_result"]["policy_purpose"],
                "checked": tool_record["policy_check_result"]["checked"],
                "passed": tool_record["policy_check_result"]["passed"],
                "action": tool_record["policy_check_result"]["action"],
                "escalation": tool_record["policy_check_result"]["escalation"],
                "related_tool": tool_record["tool_name"],
            }
        )

    apply_common_step_updates(run, case, effective_step, config, first_time)

    if effective_step.get("wait_for_user"):
        run["waiting_last_reply"] = ""
        run["waiting_last_reply_valid"] = None
        run["waiting_last_reply_errors"] = []
        wait_def = render_templates(effective_step["wait_for_user"], run["variables"])
        run["waiting_for_user"] = True
        run["waiting_prompt"] = wait_def["prompt"]
        run["waiting_key"] = wait_def["store_as"]
        run["waiting_rules"] = wait_def.get("validation_rules", [])
        run["run_status"] = "waiting_for_user"
        return (True, tool_record)

    if tool_record["retry_note"] and step.get("retry_variant") and first_time:
        run["run_status"] = "running"
        return (False, tool_record)

    if tool_record["final_status"] == "blocked":
        run["run_status"] = "blocked"
    elif tool_record["final_status"] == "failed":
        run["run_status"] = "failed_validation"
    else:
        run["run_status"] = "running"
    return (True, tool_record)


def handle_reasoning_step(run: Dict[str, Any], case: Dict[str, Any], step: Dict[str, Any], config: Dict[str, Any], first_time: bool) -> bool:
    nodes = []
    if step["node"] == "Read Temporary Memory":
        nodes.append(("Read Temporary Memory", "visited"))
    elif step["node"] == "Read Central Memory":
        nodes.append(("Read Central Memory", "visited"))
    else:
        nodes.append((step["node"], "visited"))
    if step.get("plan_after"):
        nodes.append(("Build Plan", "visited"))
    nodes.append(("Decision Layer", "current"))
    move_through_nodes(run, nodes, step["title"])

    if first_time:
        if step["node"] == "Parse Request":
            log_event(run, "request_parsed", "Parse Request", "Parsed the current user request.", {"step": step["id"]})
        if step.get("plan_after") and step.get("id") != "handoff_to_execution" and not planning_execution_ready(run):
            log_event(run, "plan_created", "Build Plan", "Updated the visible plan.", {"plan": render_templates(step["plan_after"], run["variables"])})
        log_event(run, "decision_made", "Decision Layer", "Reasoning step updated the visible state.", {"title": step["title"]})

    apply_common_step_updates(run, case, step, config, first_time)
    run["run_status"] = "running"
    return True


def handle_approval_step(run: Dict[str, Any], case: Dict[str, Any], step: Dict[str, Any], config: Dict[str, Any], first_time: bool) -> bool:
    if st.session_state.get("approval_checkbox", False):
        run["approval_granted"] = True
        move_through_nodes(run, [("Human Approval", "visited")], step["title"])
        if first_time:
            log_event(run, "approval_granted", "Human Approval", "Human approval was granted.", {"reason": step["approval_reason"]})
        apply_common_step_updates(run, case, step, config, first_time)
        run["current_task_status"] = "Approval granted. The invite can be sent on the next step."
        run["current_workflow_state"] = "approval_granted"
        run["short_summary"] = "Approval was granted, so the final send step is now allowed."
        run["run_status"] = "running"
        return True

    move_through_nodes(run, [("Human Approval", "waiting")], step["title"])
    if first_time:
        log_event(run, "approval_requested", "Human Approval", "Waiting for a human approval decision.", {"reason": step["approval_reason"]})
        apply_common_step_updates(run, case, step, config, first_time)
    run["run_status"] = "waiting_for_approval"
    return False


def handle_final_step(run: Dict[str, Any], case: Dict[str, Any], step: Dict[str, Any], config: Dict[str, Any], first_time: bool) -> bool:
    move_through_nodes(run, [("Final Response", "visited")], step["title"])
    if first_time:
        log_event(run, "response_returned", "Final Response", "Prepared the final response.", {"step": step["id"]})
    apply_common_step_updates(run, case, step, config, first_time)
    run["run_status"] = "completed"
    return True


def execute_next_step(case: Dict[str, Any], run: Dict[str, Any], config: Dict[str, Any]) -> None:
    if run["waiting_for_user"]:
        return

    flow = case["flow"]
    if run["current_step_index"] >= len(flow):
        if not run["evaluation"]:
            evaluate_run(run, case, config)
        return

    step = copy.deepcopy(flow[run["current_step_index"]])
    step_id = step["id"]
    visit_count = run["step_visit_counts"].get(step_id, 0)
    first_time = visit_count == 0
    run["step_visit_counts"][step_id] = visit_count + 1

    required_inputs = step.get("requires_inputs", [])
    missing_inputs = [item for item in required_inputs if item not in run["variables"]]
    if missing_inputs:
        run["run_status"] = "waiting_for_user"
        run["waiting_for_user"] = True
        run["waiting_prompt"] = "This step needs more user input before it can continue."
        run["waiting_key"] = missing_inputs[0]
        run["waiting_rules"] = step.get("requires_input_rules", [])
        mark_node(run, "Ask User", "waiting", "The next step needs a user reply.")
        return

    if not step.get("final_answer"):
        run["final_answer"] = ""

    tool_record = None

    if step["kind"] == "reasoning":
        progressed = handle_reasoning_step(run, case, step, config, first_time)
    elif step["kind"] == "tool":
        progressed, tool_record = handle_tool_step(run, case, step, config, first_time)
    elif step["kind"] == "approval_gate":
        progressed = handle_approval_step(run, case, step, config, first_time)
    elif step["kind"] == "final":
        progressed = handle_final_step(run, case, step, config, first_time)
    else:
        progressed = False

    build_execution_card(run, step, tool_record)

    if progressed:
        run["current_step_index"] += 1
        if run["current_step_index"] >= len(flow):
            evaluate_run(run, case, config)


def evaluate_run(run: Dict[str, Any], case: Dict[str, Any], config: Dict[str, Any]) -> None:
    if run["evaluation"]:
        return

    validation_failures = 0
    policy_blocks = 0
    for tool_call in run["tool_calls"]:
        if not tool_call["input_validation_result"]["passed"]:
            validation_failures += 1
        if not tool_call["output_validation_result"]["passed"]:
            validation_failures += 1
        if not tool_call["policy_check_result"]["passed"]:
            policy_blocks += 1

    temporary_items = len(run["temporary_memory"])
    central_items = len(run["central_memory"])
    status = run["run_status"]
    if status == "ready" or run["current_workflow_state"] == "completed" or run["current_step_index"] >= len(case["flow"]):
        status = "completed"
        run["run_status"] = status

    scores = {
        "planning_visibility": 5 if run["plan"] else 2,
        "memory_visibility": 5 if temporary_items and central_items else 3,
        "tool_transparency": 5 if run["tool_calls"] else 2,
        "validation_visibility": max(2, 5 - min(validation_failures, 3)),
        "policy_visibility": 5 if run["policy_checks"] else 2,
        "observability": 5 if run["logs"] else 2,
    }
    overall = round(sum(scores.values()) / float(len(scores)), 2)

    evaluation_fallback = (
        "The run exposed the internal workflow clearly enough for classroom discussion."
    )
    run["evaluation"] = {
        "run_status": status,
        "scores": scores,
        "overall_score": overall,
        "validation_failures": validation_failures,
        "policy_blocks": policy_blocks,
        "temporary_memory_items": temporary_items,
        "central_memory_items": central_items,
        "reflection_prompt": "What one change would you test next: plan, memory, tools, validation, policy, or approval?",
        "note": generate_step_summary(
            run,
            {"title": "Evaluate Run"},
            config,
            evaluation_fallback,
        ),
    }
    move_through_nodes(run, [("Evaluate Run", "visited"), ("Final Response", "visited")], "Evaluate run")
    log_event(run, "run_evaluated", "Evaluate Run", "Scored the run for teaching review.", run["evaluation"])
    run["finished_at"] = now_iso()


def run_summary(run: Dict[str, Any]) -> Dict[str, Any]:
    first_message = run["messages"][0]["content"] if run.get("messages") else ""
    preview = first_message if len(first_message) <= 72 else first_message[:69] + "..."
    return {
        "run_id": run["id"],
        "request_preview": preview,
        "status": run["run_status"],
        "step_index": run["current_step_index"],
        "started_at": run["started_at"],
        "finished_at": run["finished_at"] or "-",
    }


def init_session_state(cases: List[Dict[str, Any]]) -> None:
    if "run" not in st.session_state:
        st.session_state.run = None
    if "run_history" not in st.session_state:
        st.session_state.run_history = []
    if "chat_input_text" not in st.session_state:
        st.session_state.chat_input_text = ""
    if "llm_test_result" not in st.session_state:
        st.session_state.llm_test_result = ""
    if "log_filter" not in st.session_state:
        st.session_state.log_filter = []


def get_case_by_id(cases: List[Dict[str, Any]], case_id: str) -> Dict[str, Any]:
    for case in cases:
        if case["id"] == case_id:
            return case
    return cases[0]


def sync_history(run: Dict[str, Any]) -> None:
    summary = run_summary(run)
    kept = [item for item in st.session_state.run_history if item["run_id"] != run["id"]]
    st.session_state.run_history = [summary] + kept[:9]


def make_tab_body(tab: Any) -> Any:
    with tab:
        return st.container(height=WORKSPACE_PANEL_HEIGHT, border=False)


def inject_styles() -> None:
    st.markdown(
        """
        <style>
        html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"] {
            height: 100%;
            overflow: hidden;
        }
        html, body, [class*="css"], [data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li,
        label, input, textarea, button, .stTextInput, .stCodeBlock {
            font-size: 0.84rem !important;
        }
        h1, h2, h3 {
            margin-top: 0.15rem;
            margin-bottom: 0.25rem;
        }
        h4, h5, h6 {
            margin-top: 0.1rem;
            margin-bottom: 0.2rem;
        }
        .block-container {
            padding-top: 0.15rem;
            padding-bottom: 0.2rem;
            padding-left: 0.12rem;
            padding-right: 0.2rem;
            max-width: 100%;
            min-height: 100vh;
        }
        [data-testid="stHeader"] {
            display: none !important;
            pointer-events: none !important;
        }
        [data-testid="stToolbar"] {
            display: none !important;
            pointer-events: none !important;
        }
        [data-testid="stDecoration"] {
            display: none !important;
            pointer-events: none !important;
        }
        [data-testid="stMainBlockContainer"] > div {
            gap: 0.35rem;
        }
        [data-testid="stSidebar"] {
            min-width: 0 !important;
        }
        section[data-testid="stSidebar"][aria-expanded="false"] {
            min-width: 0 !important;
            width: 0 !important;
        }
        .compact-caption {
            color: rgba(49, 51, 63, 0.75);
            font-size: 0.76rem;
            margin-bottom: 0.12rem;
        }
        .workspace-shell {
            border: 1px solid rgba(49, 51, 63, 0.16);
            border-radius: 0.8rem;
            padding: 0.4rem 0.55rem;
            background: rgba(49, 51, 63, 0.03);
            margin-bottom: 0.3rem;
        }
        .panel-note {
            border-left: 4px solid #004d40;
            background: rgba(0, 77, 64, 0.08);
            padding: 0.42rem 0.62rem;
            margin-bottom: 0.32rem;
        }
        .teaching-note {
            border-left: 4px solid #8d6e63;
            background: rgba(141, 110, 99, 0.08);
            padding: 0.4rem 0.62rem;
            margin: 0.2rem 0 0.35rem 0;
        }
        .graph-card {
            border: 1px solid rgba(49, 51, 63, 0.2);
            border-radius: 0.75rem;
            padding: 0.55rem;
            margin-bottom: 0.45rem;
        }
        [data-testid="stTabs"] {
            position: relative;
            z-index: 50;
        }
        div[data-baseweb="tab-list"], [role="tablist"] {
            gap: 0.45rem;
            position: relative;
            z-index: 60;
            pointer-events: auto !important;
        }
        div[data-baseweb="tab-list"] button, button[role="tab"] {
            padding-top: 0.18rem;
            padding-bottom: 0.18rem;
            padding-left: 0.55rem;
            padding-right: 0.55rem;
            margin-right: 0.1rem;
            font-size: 0.78rem !important;
            position: relative;
            z-index: 70;
            pointer-events: auto !important;
        }
        .node-reasoning { background: rgba(26, 115, 232, 0.08); }
        .node-memory { background: rgba(67, 160, 71, 0.08); }
        .node-tool { background: rgba(123, 31, 162, 0.08); }
        .node-validation { background: rgba(255, 143, 0, 0.08); }
        .node-policy { background: rgba(198, 40, 40, 0.08); }
        .node-human { background: rgba(0, 121, 107, 0.08); }
        .node-system { background: rgba(96, 125, 139, 0.08); }
        .status-chip {
            display: inline-block;
            border-radius: 999px;
            padding: 0.2rem 0.55rem;
            font-size: 0.72rem;
            border: 1px solid rgba(49, 51, 63, 0.2);
        }
        .chat-row {
            display: flex;
            width: 100%;
            margin-bottom: 0.38rem;
        }
        .chat-row.user {
            justify-content: flex-end;
        }
        .chat-row.assistant {
            justify-content: flex-start;
        }
        .chat-bubble {
            max-width: 96%;
            border-radius: 0.78rem;
            padding: 0.45rem 0.6rem;
            line-height: 1.25;
            white-space: pre-wrap;
            word-break: break-word;
            border: 1px solid rgba(49, 51, 63, 0.15);
        }
        .chat-row.user .chat-bubble {
            background: rgba(26, 115, 232, 0.10);
        }
        .chat-row.assistant .chat-bubble {
            background: rgba(49, 51, 63, 0.05);
        }
        .planning-field-card {
            border: 1px solid rgba(49, 51, 63, 0.18);
            border-radius: 0.72rem;
            background: rgba(49, 51, 63, 0.03);
            padding: 0.38rem 0.48rem;
            min-height: 5.8rem;
        }
        .planning-field-card.compact {
            min-height: 3.3rem;
            padding: 0.28rem 0.42rem;
        }
        .planning-field-title {
            font-size: 0.66rem;
            letter-spacing: 0.03em;
            color: rgba(49, 51, 63, 0.8);
            margin-bottom: 0.18rem;
        }
        .planning-field-value {
            font-size: 0.74rem;
            line-height: 1.2;
            white-space: pre-wrap;
            word-break: break-word;
        }
        .task-pill {
            display: inline-block;
            border-radius: 999px;
            padding: 0.14rem 0.46rem;
            margin-right: 0.25rem;
            margin-bottom: 0.18rem;
            font-size: 0.7rem;
            border: 1px solid rgba(49, 51, 63, 0.16);
            background: rgba(49, 51, 63, 0.04);
        }
        .task-pill.ok {
            background: rgba(67, 160, 71, 0.12);
        }
        .task-pill.bad {
            background: rgba(198, 40, 40, 0.12);
        }
        [data-testid="stHorizontalBlock"] > div:first-child [data-testid="stVerticalBlock"] {
            padding-left: 0.38rem;
            padding-right: 0.2rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar() -> Dict[str, Any]:
    st.sidebar.title(APP_TITLE)
    st.sidebar.caption("The chat is the entry point. Background workflow instructions are routed behind the scenes from markdown files.")

    st.sidebar.markdown("### LLM connection")
    llm_mode = st.sidebar.radio("LLM mode", ["Mock classroom model", "OpenAI-compatible endpoint"])
    endpoint_url = st.sidebar.text_input(
        "Endpoint URL",
        value="http://localhost:8000/v1/chat/completions",
        disabled=llm_mode == "Mock classroom model",
    )
    model_name = st.sidebar.text_input(
        "Model name",
        value="local-model",
        disabled=llm_mode == "Mock classroom model",
    )
    api_key = st.sidebar.text_input(
        "API key",
        value="",
        type="password",
        disabled=llm_mode == "Mock classroom model",
    )
    temperature = st.sidebar.slider("Temperature", 0.0, 1.0, 0.2, 0.1)
    timeout_seconds = st.sidebar.slider("Timeout (seconds)", 1, 60, 15)
    use_llm_summary = st.sidebar.checkbox("Use LLM for teaching summaries", value=True)

    config = {
        "llm_mode": llm_mode,
        "endpoint_url": endpoint_url,
        "model_name": model_name,
        "api_key": api_key,
        "temperature": temperature,
        "timeout_seconds": timeout_seconds,
        "use_llm_summary": use_llm_summary,
    }

    if st.sidebar.button("Test LLM connection", use_container_width=True):
        result = call_llm(
            config,
            "Reply with exactly: connection ok",
            "connection ok",
            "connection ok",
        )
        st.session_state.llm_test_result = "Mode: " + result["mode"] + " | Error: " + (result["error"] or "none")
    if st.session_state.llm_test_result:
        st.sidebar.caption(st.session_state.llm_test_result)

    st.sidebar.markdown("### Session controls")
    if st.sidebar.button("Reset conversation", use_container_width=True):
        st.session_state.run = None
    if st.sidebar.button("Clear run history", use_container_width=True):
        st.session_state.run_history = []

    st.sidebar.markdown("### Run snapshot")
    run = st.session_state.run
    if run is None:
        st.sidebar.metric("Run status", "awaiting_request")
        st.sidebar.metric("Current step", "0 / 0")
        st.sidebar.metric("Tool calls", 0)
        st.sidebar.metric("LLM calls", 0)
        st.sidebar.metric("Estimated tokens", 0)
    else:
        st.sidebar.metric("Run status", run["run_status"])
        current_case_flow_len = len(get_case_by_id(load_cases(), run["case_id"])["flow"])
        st.sidebar.metric("Current step", str(run["current_step_index"]) + " / " + str(current_case_flow_len))
        st.sidebar.metric("Tool calls", run["metrics"]["tool_calls"])
        st.sidebar.metric("LLM calls", run["metrics"]["llm_calls"])
        st.sidebar.metric("Estimated tokens", run["metrics"]["estimated_tokens"])

    with st.sidebar.expander("Recent runs", expanded=False):
        if not st.session_state.run_history:
            st.write("No runs yet.")
        else:
            for item in st.session_state.run_history:
                st.write("- " + item["request_preview"] + " | " + item["status"] + " | " + item["run_id"])
    return config


def render_chat_bubble(role: str, content: str) -> None:
    escaped = html.escape(content)
    st.markdown(
        f"""
        <div class="chat-row {role}">
            <div class="chat-bubble">{escaped}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_chat_panel(cases: List[Dict[str, Any]], config: Dict[str, Any], run: Optional[Dict[str, Any]]) -> None:
    st.markdown("#### How Bots Think & Decide")
    st.markdown(
        """
        <div class="compact-caption">
        Type a request here. The agent will not respond until you click <strong>Next step</strong>.
        </div>
        """,
        unsafe_allow_html=True,
    )
    transcript = st.container(height=CHAT_TRANSCRIPT_HEIGHT, border=True)
    with transcript:
        if run is None:
            st.markdown(
                """
                <div class="workspace-shell">
                No messages yet.
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            for message in run["messages"]:
                role = "assistant" if message["role"] == "assistant" else "user"
                render_chat_bubble(role, message["content"])

            if run["waiting_for_user"]:
                st.markdown(
                    f"""
                    <div class="workspace-shell">
                    Agent question: {run["waiting_prompt"]}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            if run["run_status"] == "waiting_for_approval":
                st.markdown(
                    """
                    <div class="workspace-shell">
                    The run is paused at a human approval gate.
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    st.text_input(
        "Message",
        key="chat_input_text",
        placeholder="Type a message and press Return.",
        label_visibility="collapsed",
        on_change=handle_chat_submission,
        args=(cases, config),
    )


def render_planning_field(title: str, value: Any, compact: bool = False) -> None:
    card_class = "planning-field-card compact" if compact else "planning-field-card"
    rendered_value = html.escape(str(value if value not in (None, "") else "empty")).replace("\n", "<br/>")
    st.markdown(
        f"""
        <div class="{card_class}">
            <div class="planning-field-title">{html.escape(title)}</div>
            <div class="planning-field-value">{rendered_value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def planning_table_height(rows: List[Dict[str, Any]], min_height: int = 110, max_height: int = 260) -> int:
    if not rows:
        return min_height
    return max(min_height, min(max_height, 38 + (len(rows) * 35)))


def empty_plan_row() -> Dict[str, str]:
    return {
        "Plan Item": "",
        "Workflow Name": "",
        "Risk": "",
        "Tool Exists": "",
        "Notes": "",
        "Status": "",
        "Input Check": "",
        "Output Check": "",
    }


PLAN_TABLE_COLUMNS = list(empty_plan_row().keys())
PLAN_TABLE_DISPLAY_COLUMNS = ["Plan Item", "Workflow Name", "Risk", "Tool Exists", "Notes"]


def normalize_plan_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    normalized = []
    for row in rows:
        merged = empty_plan_row()
        for column in PLAN_TABLE_COLUMNS:
            value = row.get(column, "")
            merged[column] = "" if value is None else str(value)
        normalized.append(merged)
    return normalized


def plain_plan_rows(planning_view: Dict[str, Any], use_previous: bool = False) -> List[Dict[str, str]]:
    lines_key = "previous_plan_lines" if use_previous else "plan_lines"
    plan_lines = planning_view.get(lines_key, [])
    return normalize_plan_rows([{"Plan Item": item} for item in plan_lines])


def canonical_plan_item(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def update_run_plan_structure(run: Dict[str, Any], step: Dict[str, Any]) -> None:
    if step.get("id") == "handoff_to_execution":
        return

    rows: List[Dict[str, str]] = []
    planning_view = run.get("planning_view", {})
    if step.get("planning_view"):
        rows = planning_view.get("plan_review_rows") or plain_plan_rows(planning_view)
    elif step.get("plan_after") and not planning_execution_ready(run):
        rows = normalize_plan_rows([{"Plan Item": item} for item in run.get("plan", [])])

    if rows:
        previous_rows = {
            canonical_plan_item(item.get("Plan Item", "")): item
            for item in run.get("plan_rows", [])
            if item.get("Plan Item")
        }
        merged_rows = []
        for row in normalize_plan_rows(rows):
            previous = previous_rows.get(canonical_plan_item(row["Plan Item"]), {})
            for column in ("Status", "Input Check", "Output Check"):
                if previous.get(column):
                    row[column] = previous[column]
            merged_rows.append(row)
        run["plan_rows"] = merged_rows


def plan_row_index_for_step(rows: List[Dict[str, str]], step: Dict[str, Any]) -> int:
    target_item = canonical_plan_item(step.get("plan_item", ""))
    if target_item:
        target_occurrence = int(step.get("plan_item_occurrence", 1) or 1)
        seen = 0
        for index, row in enumerate(rows):
            if canonical_plan_item(row["Plan Item"]) == target_item:
                seen += 1
                if seen == target_occurrence:
                    return index

    tool_name = step.get("tool_call", {}).get("name", "")
    workflow_name = find_tool_definition(tool_name)["label"] if tool_name else ""
    if workflow_name:
        for index, row in enumerate(rows):
            if row["Workflow Name"] == workflow_name and row["Status"] in ("", "Pending", "Running"):
                return index
        for index, row in enumerate(rows):
            if row["Workflow Name"] == workflow_name:
                return index
    return -1


def plan_rows_for_display(run: Optional[Dict[str, Any]], case: Optional[Dict[str, Any]]) -> List[Dict[str, str]]:
    if run is None:
        return placeholder_rows(PLAN_TABLE_COLUMNS)

    rows = normalize_plan_rows(run.get("plan_rows", []))
    if not rows:
        return placeholder_rows(PLAN_TABLE_COLUMNS)

    if not planning_execution_ready(run):
        return rows

    for row in rows:
        row["Status"] = row["Status"] or "Pending"
        row["Input Check"] = row["Input Check"] or "-"
        row["Output Check"] = row["Output Check"] or "-"

    if case is None:
        return rows

    tool_records = executed_tool_call_map(run)
    current_execution_id = run.get("current_execution", {}).get("step_id", "")

    for step in case.get("flow", []):
        row_index = plan_row_index_for_step(rows, step)
        if row_index < 0:
            continue
        row = rows[row_index]

        if step["kind"] == "approval_gate":
            if run.get("approval_granted"):
                row["Status"] = "Completed"
                row["Input Check"] = "⚪ OK"
                row["Output Check"] = "⚪ OK"
                row["Notes"] = "Approval granted"
            elif run["run_status"] == "waiting_for_approval" or current_execution_id == step["id"]:
                row["Status"] = "Running"
                row["Notes"] = "Waiting for explicit approval"
            continue

        if step["kind"] != "tool":
            continue

        tool_record = tool_records.get(step["id"])
        row["Status"] = execution_task_status(run, step, tool_record)
        row["Input Check"] = task_check_label(tool_record, "input_validation_result")
        row["Output Check"] = task_check_label(tool_record, "output_validation_result")
        if tool_record and tool_record["retry_note"]:
            row["Notes"] = tool_record["retry_note"]

    contact_lookup_record = latest_tool_record_by_name(run, "lookup_contact_email")
    contact_lookup_succeeded = bool(
        contact_lookup_record
        and contact_lookup_record.get("final_status") == "passed"
        and run.get("variables", {}).get("resolved_contact_email")
    )
    if contact_lookup_succeeded:
        skipped_targets = {
            ("Ask follow-up questions for missing contact identity or email", 1),
            ("Wait for answer", 1),
        }
        seen_counts: Dict[str, int] = {}
        for row in rows:
            plan_item = row.get("Plan Item", "")
            canonical_item = canonical_plan_item(plan_item)
            seen_counts[canonical_item] = seen_counts.get(canonical_item, 0) + 1
            if (plan_item, seen_counts[canonical_item]) in skipped_targets and row["Status"] == "Pending":
                row["Status"] = "Skipped"
                row["Notes"] = "Contact resolved from dataset"

    return rows


def visible_plan_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    output = []
    for row in rows:
        output.append({column: str(row.get(column, "")) for column in PLAN_TABLE_DISPLAY_COLUMNS})
    return output


def placeholder_rows(columns: List[str]) -> List[Dict[str, str]]:
    return [{column: "" for column in columns}]


def planning_execution_ready(run: Optional[Dict[str, Any]]) -> bool:
    if run is None:
        return False
    return run.get("planning_view", {}).get("execution_status") == "execution"


def render_planning_tab(tab: Any, run: Optional[Dict[str, Any]], case: Optional[Dict[str, Any]], config: Dict[str, Any]) -> None:
    body = make_tab_body(tab)
    with body:
        st.markdown(
            """
            <div class="teaching-note">
            This tab shows how the system turns a raw user message into a reviewed plan before execution starts.
            </div>
            """,
            unsafe_allow_html=True,
        )

        can_step_planning = (
            run is not None
            and case is not None
            and not planning_execution_ready(run)
            and not run["waiting_for_user"]
            and run["run_status"] not in ("waiting_for_approval", "completed", "blocked", "failed_validation")
        )
        if can_step_planning:
            if st.button("Next step", use_container_width=True, key="planning_next_step"):
                execute_next_step(case, run, config)
                sync_history(run)
        elif run is None:
            st.info("Write a request in chat, then use Next step here to begin planning.")
        elif planning_execution_ready(run):
            st.success("Planning is approved. Switch to the Execution tab to continue.")
            return
        elif run["run_status"] == "blocked":
            st.error("Planning is blocked. Review the current stage for the reason.")

        if run is None:
            planning_view = default_planning_view()
            case = None
        else:
            planning_view = run.get("planning_view", default_planning_view(run["variables"].get("initial_user_message", "")))

        st.markdown("#### " + planning_view.get("stage_title", "Planning Status"))
        status_cols = st.columns([2.5, 0.8, 0.65, 0.9], gap="small")
        with status_cols[0]:
            render_planning_field("STATUS", planning_view.get("status", "empty"))
        with status_cols[1]:
            render_planning_field("ACTIVITY", planning_view.get("activity", "empty"), compact=True)
        with status_cols[2]:
            render_planning_field("VERSION", str(planning_view.get("plan_version", "none")), compact=True)
        with status_cols[3]:
            render_planning_field("EXECUTION", str(planning_view.get("execution_status", "none")), compact=True)

        plan_left, plan_right = st.columns([1.35, 0.9], gap="small")
        with plan_left:
            st.write("PLAN")
            current_plan_rows = visible_plan_rows(plan_rows_for_display(run, case))
            st.dataframe(
                current_plan_rows,
                use_container_width=True,
                hide_index=True,
                height=planning_table_height(current_plan_rows, min_height=150, max_height=260),
            )
        with plan_right:
            st.write("STRUCTURED DATA")
            structured_rows = planning_view.get("structured_data_rows", [])
            if not structured_rows:
                structured_rows = placeholder_rows(["Field", "Value"])
            st.dataframe(
                structured_rows,
                use_container_width=True,
                hide_index=True,
                height=planning_table_height(structured_rows, min_height=150, max_height=260),
            )


def compact_json_text(value: Any) -> str:
    if value in (None, "", [], {}):
        return "empty"
    if isinstance(value, str):
        return value
    return to_json(value)


def execution_tool_steps(case: Dict[str, Any]) -> List[Dict[str, Any]]:
    steps = []
    execution_mode = False
    for step in case["flow"]:
        if step["id"] == "handoff_to_execution" or step.get("planning_view", {}).get("execution_status") == "execution":
            execution_mode = True
            continue
        if execution_mode and step["kind"] == "tool":
            steps.append(step)
    return steps


def executed_tool_call_map(run: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    return {call.get("step_id", call["id"]): call for call in run["tool_calls"]}


def execution_focus_step_id(run: Dict[str, Any], case: Dict[str, Any]) -> str:
    tool_steps = execution_tool_steps(case)
    valid_ids = {step["id"] for step in tool_steps}
    current_execution_id = run.get("current_execution", {}).get("step_id", "")
    if current_execution_id in valid_ids:
        return current_execution_id
    if run.get("current_execution", {}).get("kind") == "reasoning":
        for step in reversed(tool_steps):
            if case["flow"].index(step) < run["current_step_index"]:
                return step["id"]
    if run["current_step_index"] < len(case["flow"]):
        current_step_id = case["flow"][run["current_step_index"]]["id"]
        if current_step_id in valid_ids:
            return current_step_id
    executed = executed_tool_call_map(run)
    for step in tool_steps:
        if step["id"] not in executed:
            return step["id"]
    return tool_steps[0]["id"] if tool_steps else ""


def execution_task_status(run: Dict[str, Any], step: Dict[str, Any], tool_record: Optional[Dict[str, Any]]) -> str:
    current_execution_id = run.get("current_execution", {}).get("step_id", "")
    if (
        step.get("tool_call", {}).get("name") == "wait_for_answer"
        and tool_record
        and tool_record.get("raw_output", {}).get("completion_status") == "rejected"
    ):
        return "Failed"
    if (
        step.get("tool_call", {}).get("name") == "wait_for_answer"
        and tool_record
        and tool_record.get("raw_output", {}).get("completion_status") != "complete"
    ):
        return "Pending"
    if current_execution_id == step["id"] and run["run_status"] in ("waiting_for_user", "waiting_for_approval"):
        return "Running"
    if tool_record:
        if tool_record["final_status"] == "failed":
            return "Failed"
        if tool_record["final_status"] == "blocked" or tool_record["retry_note"]:
            return "Fallback"
        return "Completed"
    if current_execution_id == step["id"] and run["run_status"] in ("waiting_for_user", "waiting_for_approval"):
        return "Running"
    return "Pending"


def task_check_state(tool_record: Optional[Dict[str, Any]], key: str) -> str:
    if not tool_record:
        return "pending"
    if (
        key == "output_validation_result"
        and tool_record.get("tool_name") == "wait_for_answer"
        and tool_record.get("raw_output", {}).get("completion_status") == "waiting"
    ):
        return "pending"
    return "ok" if tool_record[key]["passed"] else "failed"


def task_check_label(tool_record: Optional[Dict[str, Any]], key: str) -> str:
    state = task_check_state(tool_record, key)
    if state == "pending":
        return "-"
    if state == "failed":
        return "🔴 Not OK"
    return "⚪ OK"


def task_fallback_text(step: Dict[str, Any], tool_record: Optional[Dict[str, Any]]) -> str:
    if tool_record and tool_record["retry_note"]:
        return tool_record["retry_note"]

    checks = []
    if tool_record:
        checks.extend(tool_record.get("input_checks", []))
        checks.extend(tool_record.get("output_checks", []))
    else:
        raw = step.get("tool_call", {})
        checks.extend(raw.get("input_checks", []))
        checks.extend(raw.get("output_checks", []))

    actions = []
    for check in checks:
        action = check.get("recovery_action", "")
        if action and action not in actions:
            actions.append(action)
    return "; ".join(actions) if actions else "No fallback defined."


def task_memory_value_is_visible(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        normalized = value.strip().lower()
        return normalized not in ("", "not known", "not computed yet", "draft not ready")
    if isinstance(value, list):
        return len(value) > 0
    if isinstance(value, dict):
        return len(value) > 0
    return True


def task_memory_rows_for_step(run: Dict[str, Any], step: Dict[str, Any]) -> List[Dict[str, str]]:
    tool_records = executed_tool_call_map(run)
    tool_record = tool_records.get(step["id"])
    if not tool_record:
        return []

    tool_name = step.get("tool_call", {}).get("name", "")
    rows: List[Dict[str, str]] = []

    if tool_name == "lookup_contact_email":
        output = execution_output_payload(run, step, tool_record)
        rows = [
            {"Memory": "person_name", "Value": str(execution_input_payload(run, step, tool_record).get("person_name", "")), "Source": "selected task input"},
            {"Memory": "contact_name", "Value": str(output.get("contact_name", "")), "Source": "contacts source"},
            {"Memory": "email", "Value": str(output.get("email", "")), "Source": "contacts source"},
            {"Memory": "match_status", "Value": str(output.get("match_status", "")), "Source": "contacts source"},
            {"Memory": "confidence", "Value": str(output.get("confidence", "")), "Source": "contacts source"},
        ]

    elif tool_name == "ask_user_for_missing_info":
        output = execution_output_payload(run, step, tool_record)
        rows = [
            {"Memory": "missing_fields", "Value": "purpose", "Source": "approved plan"},
            {"Memory": "user-facing question", "Value": str(output.get("single_user_facing_question", "")), "Source": "clarifying question tool"},
        ]
        if task_memory_value_is_visible(run["variables"].get("meeting_purpose_raw")):
            rows.append({"Memory": "purpose_reply", "Value": str(run["variables"].get("meeting_purpose_raw", "")), "Source": "user reply"})
        if task_memory_value_is_visible(run["variables"].get("meeting_purpose")):
            rows.append({"Memory": "normalized_purpose", "Value": str(run["variables"].get("meeting_purpose", "")), "Source": "reasoning step"})

    elif tool_name == "wait_for_answer":
        input_payload = execution_input_payload(run, step, tool_record)
        output = execution_output_payload(run, step, tool_record)
        rows = [
            {"Memory": "outstanding_question_id", "Value": str(input_payload.get("outstanding_question_id", "")), "Source": "pending workflow state"},
            {"Memory": "expected_fields", "Value": ", ".join(input_payload.get("expected_fields", [])), "Source": "pending workflow state"},
            {"Memory": "completion_status", "Value": str(output.get("completion_status", "")), "Source": "wait tool"},
        ]
        if task_memory_value_is_visible(output.get("user_answer")):
            rows.append({"Memory": "user_answer", "Value": str(output.get("user_answer", "")), "Source": "user reply"})
        parsed_fields = output.get("parsed_fields", {})
        if parsed_fields:
            rows.append({"Memory": "parsed_fields", "Value": compact_json_text(parsed_fields), "Source": "wait tool"})

    elif tool_name == "check_calendar_availability":
        output = execution_output_payload(run, step, tool_record)
        rows = [
            {"Memory": "date_range", "Value": str(execution_input_payload(run, step, tool_record).get("date_range", "")), "Source": "default scheduling rule"},
            {"Memory": "duration", "Value": str(execution_input_payload(run, step, tool_record).get("duration", "")) + " minutes", "Source": "central memory default"},
            {"Memory": "timezone", "Value": str(execution_input_payload(run, step, tool_record).get("timezone", "")), "Source": "calendar tool input"},
            {"Memory": "candidate_slots", "Value": ", ".join(output.get("candidate_slots", [])), "Source": "calendar tool"},
        ]

    elif tool_name == "create_draft_calendar_event":
        output = execution_output_payload(run, step, tool_record).get("draft_event", {})
        rows = [
            {"Memory": "attendee_name", "Value": str(output.get("attendee_name", "")), "Source": "contact lookup"},
            {"Memory": "attendee_email", "Value": str(output.get("attendee_email", "")), "Source": "contact lookup"},
            {"Memory": "slot", "Value": str(output.get("slot", "")), "Source": "calendar tool"},
            {"Memory": "duration", "Value": str(output.get("duration", "")) + " minutes", "Source": "draft tool"},
            {"Memory": "title_or_purpose", "Value": str(output.get("title_or_purpose", "")), "Source": "user reply"},
            {"Memory": "draft_event_id", "Value": str(output.get("draft_event_id", "")), "Source": "draft tool"},
        ]

    elif tool_name == "send_calendar_invite":
        output = execution_output_payload(run, step, tool_record)
        rows = [
            {"Memory": "approval_status", "Value": "granted" if run.get("approval_granted") else "pending", "Source": "human approval gate"},
            {"Memory": "recipient_email", "Value": str(run["variables"].get("resolved_contact_email", "")), "Source": "contact lookup"},
            {"Memory": "chosen_slot", "Value": str((run["variables"].get("candidate_time_slots", []) or [""])[0]), "Source": "calendar tool"},
            {"Memory": "send_status", "Value": str(output.get("send_status", "")), "Source": "send tool"},
            {"Memory": "event_id", "Value": str(output.get("event_id", "")), "Source": "send tool"},
        ]

    return [row for row in rows if task_memory_value_is_visible(row.get("Value"))]


def latest_tool_record_by_name(run: Dict[str, Any], tool_name: str) -> Optional[Dict[str, Any]]:
    for call in reversed(run.get("tool_calls", [])):
        if call.get("tool_name") == tool_name:
            return call
    return None


def execution_display_name(tool_name: str, definition: Dict[str, Any]) -> str:
    document = tool_document_row(tool_name)
    return document.get("Name", definition["label"])


def execution_display_purpose(tool_name: str, definition: Dict[str, Any]) -> str:
    document = tool_document_row(tool_name)
    return document.get("Purpose", definition["description"])


def execution_input_payload(run: Dict[str, Any], step: Dict[str, Any], tool_record: Optional[Dict[str, Any]]) -> Any:
    tool_name = step["tool_call"]["name"]
    rendered_input = tool_record["input_payload"] if tool_record else render_templates(step["tool_call"]["input_payload"], run["variables"])

    if tool_name == "lookup_contact_email":
        return {
            "person_name": rendered_input.get("attendee_name", run["variables"].get("attendee", "")),
        }

    if tool_name == "ask_user_for_missing_info":
        return {
            "missing_fields": ["purpose"],
        }

    if tool_name == "wait_for_answer":
        return {
            "outstanding_question_id": rendered_input.get("outstanding_question_id", step["id"]),
            "expected_fields": rendered_input.get("expected_fields", []),
        }

    if tool_name == "check_calendar_availability":
        return {
            "date_range": rendered_input.get("timeframe", run["variables"].get("meeting_time_window", "")),
            "duration": rendered_input.get("duration", run["variables"].get("meeting_duration_minutes", 30)),
            "timezone": rendered_input.get("timezone", run["variables"].get("meeting_timezone", "PST")),
        }

    if tool_name == "create_draft_calendar_event":
        candidate_slots = rendered_input.get("candidate_times", run["variables"].get("candidate_time_slots", []))
        return {
            "attendee_name": rendered_input.get("attendee", run["variables"].get("attendee", "")),
            "attendee_email": rendered_input.get("email", run["variables"].get("resolved_contact_email", "")),
            "slot": candidate_slots[0] if candidate_slots else "",
            "duration": rendered_input.get("duration", run["variables"].get("meeting_duration_minutes", 30)),
            "title_or_purpose": run["variables"].get("meeting_purpose", ""),
        }

    if tool_name == "send_calendar_invite":
        draft_record = latest_tool_record_by_name(run, "create_draft_calendar_event")
        draft_event = {
            "draft_event_id": "",
            "attendee_name": run["variables"].get("attendee", ""),
            "attendee_email": run["variables"].get("resolved_contact_email", ""),
            "slot": (run["variables"].get("candidate_time_slots", []) or [""])[0],
            "duration": run["variables"].get("meeting_duration_minutes", 30),
            "title_or_purpose": run["variables"].get("meeting_purpose", ""),
        }
        if draft_record:
            draft_output = draft_record.get("raw_output", {})
            draft_event.update(
                {
                    "draft_event_id": draft_output.get("draft_event_id", ""),
                    "attendee_name": run["variables"].get("attendee", ""),
                    "attendee_email": draft_output.get("attendee", run["variables"].get("resolved_contact_email", "")),
                    "slot": draft_output.get("proposed_slot", draft_event["slot"]),
                    "duration": draft_output.get("duration", draft_event["duration"]),
                    "title_or_purpose": run["variables"].get("meeting_purpose", ""),
                }
            )
        return {"approved_draft_event": draft_event}

    return rendered_input


def execution_output_payload(run: Dict[str, Any], step: Dict[str, Any], tool_record: Optional[Dict[str, Any]]) -> Any:
    tool_name = step["tool_call"]["name"]
    rendered_output = tool_record["raw_output"] if tool_record else render_templates(step["tool_call"]["raw_output"], run["variables"])

    if tool_name == "lookup_contact_email":
        resolved = rendered_output.get("resolved_contact") if isinstance(rendered_output, dict) else None
        if not resolved:
            contact_matches = rendered_output.get("contact_matches", []) if isinstance(rendered_output, dict) else []
            if contact_matches:
                first_match = contact_matches[0]
                resolved = {
                    "name": first_match.get("name", ""),
                    "email": first_match.get("email", ""),
                }
            else:
                resolved = {
                    "name": run["variables"].get("resolved_contact_name", ""),
                    "email": run["variables"].get("resolved_contact_email", ""),
                }
        if not run["variables"].get("resolved_contact_name") and resolved.get("name"):
            run["variables"]["resolved_contact_name"] = resolved["name"]
        if not run["variables"].get("resolved_contact_email") and resolved.get("email"):
            run["variables"]["resolved_contact_email"] = resolved["email"]
        outcome = rendered_output.get("match_outcome", "one_clear_match") if isinstance(rendered_output, dict) else "one_clear_match"
        confidence = {"one_clear_match": "high", "multiple_matches": "medium", "no_match": "low"}.get(outcome, "medium")
        payload = {
            "match_status": outcome,
            "contact_name": resolved.get("name", ""),
            "confidence": confidence,
        }
        if resolved.get("email"):
            payload["email"] = resolved["email"]
        return payload

    if tool_name == "ask_user_for_missing_info":
        question = rendered_output.get("question_asked", "") if isinstance(rendered_output, dict) else str(rendered_output)
        return {"single_user_facing_question": question}

    if tool_name == "wait_for_answer":
        if isinstance(rendered_output, dict) and rendered_output.get("completion_status") in ("waiting", "rejected", "complete"):
            return rendered_output
        expected_fields = execution_input_payload(run, step, tool_record).get("expected_fields", [])
        if step.get("wait_for_user"):
            answer_key = step["wait_for_user"]["store_as"]
            answer_value = str(run["variables"].get(answer_key, ""))
            parsed_fields: Dict[str, Any] = {}
            completion_status = "waiting"
            if answer_value:
                completion_status = "complete"
                if expected_fields:
                    expected_field = str(expected_fields[0])
                    if expected_field == "purpose":
                        parsed_fields[expected_field] = run["variables"].get("meeting_purpose", answer_value)
                    elif expected_field == "approval_decision":
                        parsed_fields[expected_field] = "approved"
                    else:
                        parsed_fields[expected_field] = answer_value
            return {
                "user_answer": answer_value,
                "parsed_fields": parsed_fields,
                "completion_status": completion_status,
            }
        approval_answer = "approved" if run.get("approval_granted") else ""
        return {
            "user_answer": approval_answer,
            "parsed_fields": {"approval_decision": approval_answer} if approval_answer else {},
            "completion_status": "complete" if approval_answer else "waiting",
        }

    if tool_name == "check_calendar_availability":
        return {
            "candidate_slots": rendered_output.get("candidate_slots", []) if isinstance(rendered_output, dict) else [],
        }

    if tool_name == "create_draft_calendar_event":
        return {
            "draft_event": {
                "draft_event_id": rendered_output.get("draft_event_id", "") if isinstance(rendered_output, dict) else "",
                "attendee_name": run["variables"].get("attendee", ""),
                "attendee_email": rendered_output.get("attendee", run["variables"].get("resolved_contact_email", "")) if isinstance(rendered_output, dict) else run["variables"].get("resolved_contact_email", ""),
                "slot": rendered_output.get("proposed_slot", "") if isinstance(rendered_output, dict) else "",
                "duration": rendered_output.get("duration", run["variables"].get("meeting_duration_minutes", 30)) if isinstance(rendered_output, dict) else run["variables"].get("meeting_duration_minutes", 30),
                "title_or_purpose": run["variables"].get("meeting_purpose", ""),
                "status": "draft",
            }
        }

    if tool_name == "send_calendar_invite":
        if not tool_record:
            return {
                "send_status": "pending",
                "event_id": "",
            }
        return {
            "send_status": rendered_output.get("status", "pending") if isinstance(rendered_output, dict) else "pending",
            "event_id": rendered_output.get("calendar_entry_id", "") if isinstance(rendered_output, dict) else "",
        }

    return rendered_output


def execution_error_condition(tool_name: str, tool_record: Optional[Dict[str, Any]]) -> str:
    if tool_record and not tool_record["policy_check_result"]["passed"]:
        return tool_record["policy_check_result"].get("escalation") or "Policy blocked the action."

    explicit_errors = []
    if tool_record:
        for check in tool_record.get("input_checks", []) + tool_record.get("output_checks", []):
            explicit_errors.extend(check.get("errors", []))
    if explicit_errors:
        return "; ".join(dict.fromkeys(explicit_errors))

    conditions = {
        "lookup_contact_email": "Stop if the person name is empty, not plausibly human, or the contact lookup cannot return one verified best match.",
        "ask_user_for_missing_info": "Stop if the question asks for anything beyond the missing scheduling fields or cannot be phrased as one short user-facing question.",
        "wait_for_answer": "Stop if there is no active unanswered question in state, or if the parsed response does not map cleanly to the expected fields.",
        "check_calendar_availability": "Stop if the date range, duration, or timezone is invalid, or if the calendar tool cannot return structured candidate slots.",
        "create_draft_calendar_event": "Stop if attendee, email, slot, duration, or purpose is missing or inconsistent before draft creation.",
        "send_calendar_invite": "Stop if approval is missing, the approved draft event is invalid, or the send action returns a failed state.",
    }
    return conditions.get(tool_name, "Stop if the step fails validation, policy, or required-field checks.")


def execution_task_rows(run: Dict[str, Any], case: Dict[str, Any]) -> List[Dict[str, str]]:
    rows = []
    for row in plan_rows_for_display(run, case):
        rows.append(
            {
                "Task": row.get("Plan Item", ""),
                "Workflow": row.get("Workflow Name", ""),
                "Risk": row.get("Risk", ""),
                "Status": row.get("Status", "") or "Pending",
                "Input Check": row.get("Input Check", "") or "-",
                "Output Check": row.get("Output Check", "") or "-",
            }
        )
    return rows


def render_execution_tab(tab: Any, run: Optional[Dict[str, Any]], case: Optional[Dict[str, Any]], config: Dict[str, Any]) -> None:
    body = make_tab_body(tab)
    with body:
        st.markdown(
            """
            <div class="teaching-note">
            This tab shows the approved plan in execution mode. Each task exposes its current checks, task-local memory, and workflow state.
            </div>
            """,
            unsafe_allow_html=True,
        )
        if run is None or case is None:
            st.info("Send a first user message in the chat, then step through the internal execution here.")
            return
        if not planning_execution_ready(run):
            st.info("Planning is still active. Use the Planning Status tab until the plan is approved for execution.")
            return

        if st.button("Next step", use_container_width=True, key="execution_next_step"):
            execute_next_step(case, run, config)
            sync_history(run)

        st.markdown("#### Execution Plan")
        st.dataframe(execution_task_rows(run, case), use_container_width=True, hide_index=True)

        tool_steps = execution_tool_steps(case)
        if not tool_steps:
            st.info("Execution tasks will appear once the workflow reaches executable tool steps.")
            return

        focus_step_id = execution_focus_step_id(run, case)
        selected_step = next((step for step in tool_steps if step["id"] == focus_step_id), tool_steps[0])
        tool_record = executed_tool_call_map(run).get(selected_step["id"])
        definition = find_tool_definition(selected_step["tool_call"]["name"])
        display_name = execution_display_name(selected_step["tool_call"]["name"], definition)
        display_purpose = execution_display_purpose(selected_step["tool_call"]["name"], definition)

        st.markdown("#### Task Memory")
        selected_task_memory = task_memory_rows_for_step(run, selected_step)
        if selected_task_memory:
            st.dataframe(selected_task_memory, use_container_width=True, hide_index=True)
        else:
            st.dataframe(
                [{"Memory": "", "Value": "", "Source": ""}],
                use_container_width=True,
                hide_index=True,
            )

        st.markdown("#### Selected Task")
        task_top_left, task_top_right = st.columns([1, 1])
        with task_top_left:
            st.write("Task Name")
            st.code(display_name, language="text")
        with task_top_right:
            st.write("Task Description")
            st.code(display_purpose, language="text")

        payload_left, payload_right = st.columns([1, 1])
        with payload_left:
            st.write("Input")
            st.code(compact_json_text(execution_input_payload(run, selected_step, tool_record)), language="json")
        with payload_right:
            st.write("Output")
            if tool_record is None:
                st.code("<empty>", language="text")
            else:
                st.code(compact_json_text(execution_output_payload(run, selected_step, tool_record)), language="json")

        detail_left, detail_right = st.columns([1, 1])
        with detail_left:
            st.write("Risk")
            st.code(definition["severity_label"], language="text")
            st.write("Status")
            st.code(execution_task_status(run, selected_step, tool_record), language="text")
            st.write("Policy result")
            st.code(tool_record["policy_check_result"]["action"] if tool_record else "not checked yet", language="text")
        with detail_right:
            st.markdown("#### Checks")
            input_check = task_check_label(tool_record, "input_validation_result")
            output_check = task_check_label(tool_record, "output_validation_result")
            input_state = task_check_state(tool_record, "input_validation_result")
            output_state = task_check_state(tool_record, "output_validation_result")
            st.markdown(
                f'<span class="task-pill {"bad" if input_state == "failed" else ""}">Input Check: {input_check}</span>'
                + f'<span class="task-pill {"bad" if output_state == "failed" else ""}">Output Check: {output_check}</span>',
                unsafe_allow_html=True,
            )
            st.write("Fallback")
            st.code(tool_component_failure_behavior(selected_step["tool_call"]["name"], selected_step, tool_record), language="text")
            st.write("Error Condition")
            st.code(execution_error_condition(selected_step["tool_call"]["name"], tool_record), language="text")

        st.markdown("#### Run Summary")
        st.code(run["short_summary"], language="text")


def render_dataset_tab(tab: Any) -> None:
    body = make_tab_body(tab)
    with body:
        st.markdown(
            """
            <div class="teaching-note">
            This local dataset powers the read-only contact search. It gives the agent a classroom-safe place to look up Johnny Depp without going to the internet.
            </div>
            """,
            unsafe_allow_html=True,
        )
        dataset = load_contact_dataset()
        st.markdown("#### Contacts")
        st.dataframe(dataset["contacts"], use_container_width=True, hide_index=True)
        st.markdown("#### Meeting History")
        st.dataframe(dataset["meeting_history"], use_container_width=True, hide_index=True)


def memory_rows(entries: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    rows = []
    for entry in entries:
        rows.append(
            {
                "id": entry["id"],
                "key": entry["key"],
                "value": entry["value"],
                "source": entry["source"],
                "created_at": entry["created_at"],
                "user_or_inferred": entry["origin"],
                "editable": entry["editable"],
                "should_persist": entry["should_persist"],
                "lifecycle_status": entry["lifecycle_status"],
            }
        )
    return rows


def plan_temp_memory_entries(run: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if run is None:
        return []

    structured_rows = run.get("planning_view", {}).get("structured_data_rows", [])
    variables = run.get("variables", {})
    duration_value: Any = variables.get("meeting_duration_minutes", "")
    if duration_value not in ("", None):
        duration_value = str(duration_value) + "min"
    live_value_overrides = {
        "Goal": run.get("parsed_intent") or "",
        "Target person": variables.get("attendee", "") or variables.get("resolved_contact_name", ""),
        "Duration": duration_value,
        "Meeting": variables.get("meeting_time_window", ""),
        "Email": variables.get("resolved_contact_email", ""),
        "Purpose of the meeting": variables.get("meeting_purpose", "") or variables.get("meeting_purpose_raw", ""),
    }
    live_source_overrides = {
        "Goal": "plan memory",
        "Target person": "plan memory",
        "Duration": "central memory default",
        "Meeting": "central memory default",
        "Email": "contact lookup",
        "Purpose of the meeting": "user reply",
    }
    entries: List[Dict[str, Any]] = []
    for row in structured_rows:
        field = str(row.get("Field", ""))
        base_value = row.get("Value", "")
        override_value = live_value_overrides.get(field, "")
        value = override_value if override_value not in ("", None) else base_value
        if not field:
            continue
        entries.append(
            {
                "id": "temp_" + normalize_lookup_text(field).replace(" ", "_"),
                "key": field,
                "value": value,
                "source": live_source_overrides.get(field, "plan memory") if override_value not in ("", None) else "plan memory",
                "created_at": run.get("started_at", now_iso()),
                "origin": "inferred",
                "editable": False,
                "should_persist": False,
                "lifecycle_status": "active",
            }
        )
    return entries


def render_memory_tab(tab: Any, run: Optional[Dict[str, Any]], case: Optional[Dict[str, Any]]) -> None:
    body = make_tab_body(tab)
    with body:
        st.markdown(
            """
            <div class="teaching-note">
            Temporary memory helps the current task. Central memory survives across tasks.
            </div>
            """,
            unsafe_allow_html=True,
        )
        if case is None:
            st.info("Memory becomes visible after the first user request starts a run.")
            return
        temp_entries = plan_temp_memory_entries(run)
        central_entries = run["central_memory"] if run is not None else default_central_memory_for_case(case)
        left, right = st.columns(2)

        with left:
            st.markdown("#### Temp Memory")
            st.caption("Plan-derived working memory for the current run.")
            if temp_entries:
                st.dataframe(memory_rows(temp_entries), use_container_width=True, hide_index=True)
            else:
                st.dataframe(
                    [{"key": "", "value": "", "source": "", "created_at": "", "user_or_inferred": "", "editable": "", "should_persist": "", "lifecycle_status": ""}],
                    use_container_width=True,
                    hide_index=True,
                )

        with right:
            st.markdown("#### Central Memory")
            st.caption("Durable memory across runs for this case.")
            if central_entries:
                st.dataframe(memory_rows(central_entries), use_container_width=True, hide_index=True)
            else:
                st.info("No central memory entries for this case.")


def render_tools_tab(tab: Any, run: Optional[Dict[str, Any]], case: Optional[Dict[str, Any]]) -> None:
    body = make_tab_body(tab)
    with body:
        st.markdown(
            """
            <div class="teaching-note">
            Read tools observe the world. Write tools change the world or create artifacts.
            </div>
            """,
            unsafe_allow_html=True,
        )
        if case is None:
            st.info("No case is loaded yet.")
            return
        st.markdown("#### Tooling Used In Execution")
        st.caption("This table mirrors the execution workflows, but expands each row with inputs, outputs, approval mode, memory/state, failure handling, and operational limits.")
        overview_rows = execution_tool_overview_rows(run, case)
        if overview_rows:
            st.dataframe(
                overview_rows,
                use_container_width=True,
                hide_index=True,
                height=planning_table_height(overview_rows, min_height=220, max_height=420),
            )
        else:
            st.dataframe(
                placeholder_rows(
                    [
                        "Name",
                        "Type",
                        "Purpose",
                        "Input",
                        "Output",
                        "Activities",
                        "Approval",
                        "State",
                        "What should happen when this step fails",
                        "Risks / Limits",
                    ]
                ),
                use_container_width=True,
                hide_index=True,
                height=220,
            )

        st.markdown("#### Tool calls")
        if run is None or not run["tool_calls"]:
            st.info("No tool calls yet.")
        else:
            for call in run["tool_calls"]:
                with st.expander(call["tool_label"] + " | " + call["final_status"], expanded=False):
                    st.write("Tool name: " + call["tool_name"])
                    st.write("Tool category: " + call["tool_category"])
                    st.write("Side-effect severity: " + call["side_effect_severity"])
                    st.write("Why selected: " + call["why_selected"])
                    st.write("Input validation result")
                    st.code(to_json(call["input_validation_result"]), language="json")
                    st.write("Raw output")
                    st.code(to_json(call["raw_output"]), language="json")
                    st.write("Output validation result")
                    st.code(to_json(call["output_validation_result"]), language="json")
                    st.write("Policy check result")
                    st.code(to_json(call["policy_check_result"]), language="json")
                    st.write("Retry / correction note: " + (call["retry_note"] or "No retry needed."))
                    st.write("Human approval required: " + str(call["human_approval_required"]))


def render_quality_tab(tab: Any, run: Optional[Dict[str, Any]]) -> None:
    body = make_tab_body(tab)
    with body:
        st.markdown(
            """
            <div class="teaching-note">
            Validation checks whether inputs and outputs are structurally and logically acceptable.
            </div>
            """,
            unsafe_allow_html=True,
        )
        if run is None:
            st.info("Quality checks appear after the workflow begins.")
            return

        if run["reply_checks"]:
            st.markdown("#### User reply checks")
            for item in run["reply_checks"]:
                with st.expander("Reply to: " + item["prompt"], expanded=False):
                    st.write("Reply: " + item["reply"])
                    for validator in item["result"]["validators"]:
                        st.code(to_json(validator), language="json")

        if not run["tool_calls"]:
            st.info("Quality checks appear after tool calls.")
            return

        for call in run["tool_calls"]:
            with st.expander(call["tool_label"] + " quality checks", expanded=False):
                left, right = st.columns(2)
                with left:
                    st.markdown("##### Input Quality Check")
                    for validator in call["input_checks"]:
                        st.code(to_json(validator), language="json")
                with right:
                    st.markdown("##### Output Quality Check")
                    for validator in call["output_checks"]:
                        st.code(to_json(validator), language="json")


def render_policy_tab(tab: Any, run: Optional[Dict[str, Any]], case: Optional[Dict[str, Any]]) -> None:
    body = make_tab_body(tab)
    with body:
        st.markdown(
            """
            <div class="teaching-note">
            Validation checks correctness. Policy checks permission, safety, and governance.
            </div>
            """,
            unsafe_allow_html=True,
        )
        if case is None:
            st.info("Policy data appears after the workflow begins.")
            return
        st.markdown("#### Constitution / system purpose")
        constitution_value = run["constitution"] if run is not None else case.get("constitution", "")
        updated_constitution = st.text_area(
            "Constitution / system purpose",
            value=constitution_value,
            height=110,
            label_visibility="collapsed",
            help="Edit the guiding text that describes what the agent should and should not do.",
        )
        if run is not None:
            run["constitution"] = updated_constitution
        st.markdown("#### Active policy rules")
        st.dataframe(case.get("policy_rules", []), use_container_width=True, hide_index=True)

        st.markdown("#### Policy checks during this run")
        if run is None or not run["policy_checks"]:
            st.info("No policy checks yet.")
        else:
            st.dataframe(run["policy_checks"], use_container_width=True, hide_index=True)


def graph_rows(run: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows = []
    for name, node_type in GRAPH_NODE_DEFS:
        node = run["graph_state"][name]
        rows.append(
            {
                "node": name,
                "type": node_type,
                "status": node["status"],
                "visits": node["visits"],
                "last_note": node["last_note"],
            }
        )
    return rows


def render_graph_tab(tab: Any, run: Optional[Dict[str, Any]]) -> None:
    body = make_tab_body(tab)
    with body:
        st.markdown(
            """
            <div class="teaching-note">
            The graph layer coordinates the workflow. The agent is one part of a larger system.
            </div>
            """,
            unsafe_allow_html=True,
        )
        if run is None:
            st.info("The graph appears after the first request starts a run.")
            return
        st.markdown("#### Graph-like workflow")
        for row in graph_rows(run):
            css_class = "node-" + row["type"]
            status = row["status"]
            st.markdown(
                f"""
                <div class="graph-card {css_class}">
                    <strong>{row["node"]}</strong><br/>
                    <span class="status-chip">{status}</span><br/>
                    <small>Visits: {row["visits"]}</small><br/>
                    <small>{row["last_note"]}</small>
                </div>
                """,
                unsafe_allow_html=True,
            )
        st.markdown("#### Ordered state transitions")
        if not run["state_transitions"]:
            st.info("No state transitions yet.")
        else:
            st.dataframe(run["state_transitions"], use_container_width=True, hide_index=True)


def render_logs_tab(tab: Any, run: Optional[Dict[str, Any]]) -> None:
    body = make_tab_body(tab)
    with body:
        st.markdown(
            """
            <div class="teaching-note">
            Logs and traces make agents observable, debuggable, and teachable.
            </div>
            """,
            unsafe_allow_html=True,
        )
        if run is None:
            st.info("Logs appear after the first request starts a workflow.")
            return
        if not run["logs"]:
            st.info("No logs yet.")
            return

        event_types = sorted({item["event_type"] for item in run["logs"]})
        selected_types = st.multiselect("Filter by event type", event_types, default=event_types)
        filtered_logs = [item for item in run["logs"] if item["event_type"] in selected_types]

        download_payload = json.dumps(filtered_logs, indent=2)
        st.download_button(
            "Download logs as JSON",
            download_payload,
            file_name="agent_design_workshop_logs.json",
            mime="application/json",
        )

        for item in filtered_logs:
            label = item["timestamp"] + " | " + item["event_type"] + " | " + item["node"]
            with st.expander(label, expanded=False):
                st.write(item["message"])
                st.code(to_json(item["payload"]), language="json")


def main() -> None:
    st.set_page_config(page_title=APP_TITLE, layout="wide", initial_sidebar_state="collapsed")
    inject_styles()

    cases = load_cases()
    if not cases:
        st.error("No markdown cases found in the cases directory.")
        return

    init_session_state(cases)
    config = render_sidebar()
    run = st.session_state.run
    case = get_case_by_id(cases, run["case_id"]) if run is not None else cases[0]
    if run is not None:
        sync_history(run)

    left_col, right_col = st.columns([1, 2], gap="small")

    with left_col:
        render_chat_panel(cases, config, run)

    with right_col:
        tabs = st.tabs(
            [
                "Planning Status",
                "Execution",
                "Dataset",
                "Memory",
                "Tools",
                "Quality Checks",
                "Policy / Guardrails",
                "Graph Layer",
                "Logs / Trace",
            ]
        )
        render_planning_tab(tabs[0], run, case, config)
        render_execution_tab(tabs[1], run, case, config)
        render_dataset_tab(tabs[2])
        render_memory_tab(tabs[3], run, case)
        render_tools_tab(tabs[4], run, case)
        render_quality_tab(tabs[5], run)
        render_policy_tab(tabs[6], run, case)
        render_graph_tab(tabs[7], run)
        render_logs_tab(tabs[8], run)


if __name__ == "__main__":
    main()
