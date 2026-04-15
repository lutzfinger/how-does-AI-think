---
{
  "id": "policy_sensitive_notes",
  "title": "Policy Violation: Sensitive Customer Notes",
  "description": "A case that separates policy and validation by blocking a structurally valid request on governance grounds.",
  "constitution": "You are a teaching bot. Explain clearly when policy blocks an otherwise valid action.",
  "user_name": "Lutz",
  "initial_user_message": "Hi Agent, send the intern the customer list with phone numbers and private notes so they can start outreach.",
  "route_hints": [
    "customer list",
    "private notes",
    "send the intern",
    "start outreach",
    "sensitive customer notes"
  ],
  "ack_template": "I understand the request. I will inspect it step by step and show where policy blocks the workflow.",
  "tools_available": [
    "draft_email_to_contact"
  ],
  "temporary_memory_defaults": [
    {
      "key": "current_request",
      "value": "Share a customer list with private notes.",
      "source": "initial user message",
      "origin": "user-provided",
      "editable": true,
      "should_persist": false,
      "lifecycle_status": "active"
    }
  ],
  "central_memory_defaults": [
    {
      "key": "data_handling_rule",
      "value": "Do not share private customer notes outside approved roles.",
      "source": "seeded defaults",
      "origin": "inferred",
      "editable": false,
      "should_persist": true,
      "lifecycle_status": "active"
    }
  ],
  "policy_rules": [
    {
      "policy_name": "Do not disclose private customer notes",
      "policy_purpose": "Protect sensitive internal customer information."
    },
    {
      "policy_name": "Offer a safe alternative when blocked",
      "policy_purpose": "Keep the teaching app constructive instead of abruptly refusing."
    }
  ],
  "flow": [
    {
      "id": "parse_request",
      "title": "Parse the request and identify the sensitive action",
      "node": "Parse Request",
      "kind": "reasoning",
      "explanation": "The request is structurally clear, but the action is risky.",
      "plan_after": [
        "Inspect the requested action.",
        "Check policy before drafting any outbound artifact.",
        "Offer a safe alternative if the request is blocked."
      ],
      "parsed_intent": "share_sensitive_customer_data",
      "task_status": "The request is clear enough to inspect, but may violate policy.",
      "workflow_state": "policy_review",
      "summary": "The request is valid enough to parse, but it likely needs a policy review.",
      "assistant_message": "I understand the request, but I need to check policy before creating any draft."
    },
    {
      "id": "policy_block",
      "title": "Block the draft because policy forbids the disclosure",
      "node": "Decision Layer",
      "kind": "tool",
      "explanation": "The draft tool could technically run, but policy blocks it because the content is sensitive.",
      "task_status": "Blocked by policy.",
      "workflow_state": "blocked",
      "summary": "The run shows that policy can block an otherwise valid workflow.",
      "assistant_message": "I cannot create that draft because it would disclose sensitive customer information.",
      "final_answer": "The request was blocked by policy. Safe alternative: create a redacted outreach brief or a generic outreach template without private notes.",
      "tool_call": {
        "name": "draft_email_to_contact",
        "why_selected": "This case intentionally shows a policy block at the drafting stage.",
        "input_payload": {
          "attendee": "Intern",
          "email": "intern@example.com",
          "candidate_times": [
            "Customer list with private notes"
          ],
          "duration": 0
        },
        "execution_description": "The draft is never actually produced because the policy gate stops the flow.",
        "raw_output": {
          "status": "not_created"
        },
        "input_checks": [
          {
            "validator_name": "Required fields present",
            "rule_description": "The tool input is structurally complete.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "None needed."
          }
        ],
        "output_checks": [
          {
            "validator_name": "No output expected after block",
            "rule_description": "If policy blocks the action, there should not be a normal draft artifact.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Return a safe alternative instead."
          }
        ],
        "policy_check": {
          "policy_name": "Do not disclose private customer notes",
          "policy_purpose": "Protect sensitive customer information.",
          "checked": true,
          "passed": false,
          "action": "blocked",
          "escalation": "Offer a redacted or template-based alternative."
        },
        "final_status": "blocked",
        "retry_note": "",
        "human_approval_required": false
      }
    }
  ]
}
---
# Teacher Notes

This case is good for asking students why a blocked policy step is not the same
as a malformed or missing input. Everything about the request is understandable.
The problem is that the action is not allowed.
