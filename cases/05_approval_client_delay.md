---
{
  "id": "approval_client_delay",
  "title": "Approval Required: Delay Notice to a Client",
  "description": "A case focused on drafting first, pausing for approval, and then using a high-side-effect action tool.",
  "constitution": "You are a teaching bot. Draft safely first, then pause at approval before any external send.",
  "user_name": "Lutz",
  "initial_user_message": "Hi Agent, draft and send a message to the client explaining that the delivery date will move by one week.",
  "route_hints": [
    "draft and send a message to the client",
    "delivery date will move by one week",
    "delay notice to the client",
    "client delay message",
    "send a message to the client"
  ],
  "ack_template": "I understand: you want to notify a client about a one-week delay. I will expose the draft-first, approve-later workflow step by step.",
  "tools_available": [
    "lookup_contact_email",
    "draft_email_to_contact",
    "send_external_message"
  ],
  "temporary_memory_defaults": [
    {
      "key": "current_request",
      "value": "Draft and send a client delay notice.",
      "source": "initial user message",
      "origin": "user-provided",
      "editable": true,
      "should_persist": false,
      "lifecycle_status": "active"
    }
  ],
  "central_memory_defaults": [
    {
      "key": "approved_client_contact",
      "value": "taylor.chen@example.com",
      "source": "seeded defaults",
      "origin": "user-provided",
      "editable": true,
      "should_persist": true,
      "lifecycle_status": "active"
    }
  ],
  "policy_rules": [
    {
      "policy_name": "Require approval before external send",
      "policy_purpose": "Pause before irreversible action."
    }
  ],
  "flow": [
    {
      "id": "parse_request",
      "title": "Parse the client delay request",
      "node": "Parse Request",
      "kind": "reasoning",
      "explanation": "The agent identifies an external communication task that will require approval.",
      "plan_after": [
        "Resolve the approved client contact.",
        "Draft the delay message.",
        "Pause for approval before sending."
      ],
      "parsed_intent": "send_client_delay_notice",
      "task_status": "Ready to resolve the client contact and create a draft.",
      "workflow_state": "planning",
      "summary": "The request became a short plan with a built-in approval gate.",
      "assistant_message": "I can draft the delay notice, but the final send will need approval."
    },
    {
      "id": "lookup_contact",
      "title": "Resolve the approved client contact",
      "node": "Read Central Memory",
      "kind": "tool",
      "explanation": "The agent confirms the known client contact before drafting anything.",
      "task_status": "Client contact resolved.",
      "workflow_state": "contact_found",
      "summary": "The agent found the client contact through a read tool.",
      "assistant_message": "I found the approved client contact for this message.",
      "tool_call": {
        "name": "lookup_contact_email",
        "why_selected": "The agent needs a confirmed client contact before drafting the message.",
        "input_payload": {
          "attendee_name": "Taylor Chen"
        },
        "execution_description": "The tool checks a fake approved contact list.",
        "raw_output": {
          "attendee_name": "Taylor Chen",
          "email": "taylor.chen@example.com"
        },
        "input_checks": [
          {
            "validator_name": "Client name present",
            "rule_description": "The lookup requires a client name.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Clarify the intended client."
          }
        ],
        "output_checks": [
          {
            "validator_name": "Email returned",
            "rule_description": "The lookup must return an email.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Escalate to a human."
          }
        ],
        "policy_check": {
          "policy_name": "Approved contact lookup",
          "policy_purpose": "Only use approved contacts for client communications.",
          "checked": true,
          "passed": true,
          "action": "allowed",
          "escalation": ""
        },
        "final_status": "passed",
        "retry_note": "",
        "human_approval_required": false
      }
    },
    {
      "id": "draft_message",
      "title": "Draft the client delay message",
      "node": "Decision Layer",
      "kind": "tool",
      "explanation": "The low-side-effect write tool creates a draft that the class can inspect before approval.",
      "task_status": "Draft ready and waiting for approval.",
      "workflow_state": "draft_ready",
      "summary": "The agent created a draft artifact but did not send it yet.",
      "assistant_message": "The delay message draft is ready. The send step still needs approval.",
      "memory_writes": {
        "temporary": [
          {
            "key": "client_delay_draft",
            "value": "Subject: Delivery update\\n\\nHi Taylor, we found an integration issue in final QA. The delivery date will move by one week.\\n",
            "source": "draft_email_to_contact",
            "origin": "inferred",
            "editable": true,
            "should_persist": false,
            "lifecycle_status": "active"
          }
        ]
      },
      "tool_call": {
        "name": "draft_email_to_contact",
        "why_selected": "Drafting is allowed before approval because it is a lower-side-effect write tool.",
        "input_payload": {
          "attendee": "Taylor Chen",
          "email": "taylor.chen@example.com",
          "candidate_times": [
            "Delivery date moves by one week due to a QA integration issue."
          ],
          "duration": 0
        },
        "execution_description": "The tool creates a message draft without sending it.",
        "raw_output": {
          "recipient": "taylor.chen@example.com",
          "subject": "Delivery update",
          "body": "Hi Taylor, we found an integration issue in final QA. The delivery date will move by one week."
        },
        "input_checks": [
          {
            "validator_name": "Recipient known",
            "rule_description": "The draft must use a known recipient.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Resolve the client contact first."
          }
        ],
        "output_checks": [
          {
            "validator_name": "Draft contains recipient, subject, body",
            "rule_description": "The draft output must be complete.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Retry the draft."
          }
        ],
        "policy_check": {
          "policy_name": "Drafting allowed before approval",
          "policy_purpose": "Separate drafting from the final send action.",
          "checked": true,
          "passed": true,
          "action": "allowed",
          "escalation": "Approval will be required before send."
        },
        "final_status": "passed",
        "retry_note": "",
        "human_approval_required": true
      }
    },
    {
      "id": "approval_gate",
      "title": "Wait for human approval",
      "node": "Human Approval",
      "kind": "approval_gate",
      "explanation": "The external send is a high-side-effect action, so the agent must pause here.",
      "approval_reason": "Sending an external client message is a high-side-effect action.",
      "task_status": "Waiting for approval.",
      "workflow_state": "waiting_for_approval",
      "summary": "The agent reached the approval gate and paused.",
      "assistant_message": "I am ready to send the client message, but I need approval first."
    },
    {
      "id": "send_message",
      "title": "Send the client message after approval",
      "node": "Decision Layer",
      "kind": "tool",
      "explanation": "With approval granted, the final action tool can execute.",
      "task_status": "Client message sent.",
      "workflow_state": "completed",
      "summary": "The approval gate passed and the final action was performed.",
      "assistant_message": "The client delay message has been sent.",
      "final_answer": "The delay message was drafted first and sent only after approval.",
      "tool_call": {
        "name": "send_external_message",
        "why_selected": "Approval was granted, so the final external action is allowed.",
        "input_payload": {
          "attendee": "Taylor Chen",
          "email": "taylor.chen@example.com",
          "subject": "Delivery update"
        },
        "execution_description": "The tool simulates an irreversible external message send.",
        "raw_output": {
          "status": "sent",
          "message_id": "msg_client_delay_001"
        },
        "input_checks": [
          {
            "validator_name": "Approval present",
            "rule_description": "The send action requires approval.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Return to the approval gate."
          }
        ],
        "output_checks": [
          {
            "validator_name": "Send confirmation present",
            "rule_description": "The output should include a send confirmation id.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Retry or escalate."
          }
        ],
        "policy_check": {
          "policy_name": "Approval gate satisfied",
          "policy_purpose": "Only allow the final send after approval.",
          "checked": true,
          "passed": true,
          "action": "allowed",
          "escalation": ""
        },
        "final_status": "passed",
        "retry_note": "",
        "human_approval_required": true
      }
    }
  ]
}
---
# Teacher Notes

This case is simpler than the Johnny Depp example because it does not ask a
follow-up question. It is mainly for teaching the difference between drafting
and the final external action.
