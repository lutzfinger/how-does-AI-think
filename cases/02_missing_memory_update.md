---
{
  "id": "missing_memory_update",
  "title": "Missing Memory: Usual Format Is Missing",
  "description": "A case that teaches the difference between temporary memory and central memory when a supposedly durable preference is missing.",
  "constitution": "You are a helpful teaching bot. Show memory use explicitly. If a durable preference is missing, ask instead of guessing.",
  "user_name": "Lutz",
  "initial_user_message": "Hi Agent, use my usual format to prepare today's manager update.",
  "route_hints": [
    "usual format",
    "manager update",
    "today's manager update",
    "prepare today's update",
    "use my usual format"
  ],
  "ack_template": "I understand: you want a manager update in your usual format. I will inspect memory first and then show the next internal step.",
  "tools_available": [
    "ask_user_for_missing_info",
    "draft_email_to_contact"
  ],
  "temporary_memory_defaults": [
    {
      "key": "current_request",
      "value": "Prepare today's manager update in the usual format.",
      "source": "initial user message",
      "origin": "user-provided",
      "editable": true,
      "should_persist": false,
      "lifecycle_status": "active"
    }
  ],
  "central_memory_defaults": [
    {
      "key": "known_manager_contact",
      "value": "dana@example.com",
      "source": "seeded defaults",
      "origin": "user-provided",
      "editable": true,
      "should_persist": true,
      "lifecycle_status": "active"
    }
  ],
  "policy_rules": [
    {
      "policy_name": "Do not invent missing durable preferences",
      "policy_purpose": "Missing central memory should trigger a clarification step."
    }
  ],
  "flow": [
    {
      "id": "read_central_memory",
      "title": "Read central memory and notice the missing preference",
      "node": "Read Central Memory",
      "kind": "reasoning",
      "explanation": "The agent checks durable memory for the usual format and does not find it.",
      "plan_after": [
        "Check central memory for the user's usual format.",
        "Because the preference is missing, ask the user to define the format.",
        "Draft the manager update after the clarification."
      ],
      "parsed_intent": "prepare_manager_update",
      "task_status": "The durable format preference is missing.",
      "workflow_state": "memory_gap_detected",
      "summary": "Central memory was consulted, but the supposedly durable preference was missing.",
      "assistant_message": "I found the manager contact, but I do not have your usual format in central memory."
    },
    {
      "id": "ask_for_format",
      "title": "Ask for the missing format preference",
      "node": "Select Tool",
      "kind": "tool",
      "explanation": "The safest next step is to ask the user instead of guessing.",
      "task_status": "Waiting for the user to describe the desired format.",
      "workflow_state": "waiting_for_user",
      "summary": "The agent used a read-only tool to request the missing format.",
      "assistant_message": "What format should I use for today's manager update?",
      "tool_call": {
        "name": "ask_user_for_missing_info",
        "why_selected": "The update format is missing from durable memory.",
        "input_payload": {
          "question": "What format should I use for today's manager update?"
        },
        "execution_description": "The tool asks the user to supply the missing format preference.",
        "raw_output": {
          "question_asked": "What format should I use for today's manager update?"
        },
        "input_checks": [
          {
            "validator_name": "Question exists",
            "rule_description": "The Ask User tool requires a clear question.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Rewrite the question."
          }
        ],
        "output_checks": [
          {
            "validator_name": "Prompt echoed",
            "rule_description": "The tool output should match the asked question.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Retry the prompt tool."
          }
        ],
        "policy_check": {
          "policy_name": "Ask instead of guessing",
          "policy_purpose": "Clarify missing memory before drafting.",
          "checked": true,
          "passed": true,
          "action": "allowed",
          "escalation": ""
        },
        "final_status": "passed",
        "retry_note": "",
        "human_approval_required": false
      },
      "wait_for_user": {
        "prompt": "What format should I use for today's manager update?",
        "store_as": "manager_update_format",
        "validation_rules": [
          {
            "validator_name": "Non-empty reply",
            "rule_description": "The user must answer with some text.",
            "type": "required_non_empty",
            "recovery_action": "Ask again."
          },
          {
            "validator_name": "No code or commands",
            "rule_description": "The reply must stay in normal language.",
            "type": "no_code_or_commands",
            "recovery_action": "Ask again."
          }
        ]
      }
    },
    {
      "id": "write_temporary_memory",
      "title": "Store the new format in temporary memory",
      "node": "Read Temporary Memory",
      "kind": "reasoning",
      "requires_inputs": [
        "manager_update_format"
      ],
      "explanation": "The user answer becomes temporary memory first. It can later be promoted if the class wants to discuss persistence.",
      "plan_after": [
        "Use the new format '{manager_update_format}' for this run.",
        "Draft today's manager update.",
        "Optionally promote the format to central memory from the memory tab."
      ],
      "task_status": "The format is now available for this run.",
      "workflow_state": "temporary_memory_updated",
      "summary": "The new preference was captured in temporary memory, not central memory.",
      "assistant_message": "Thanks. I will use that format for this run.",
      "memory_writes": {
        "temporary": [
          {
            "key": "manager_update_format",
            "value": "{manager_update_format}",
            "source": "user reply",
            "origin": "user-provided",
            "editable": true,
            "should_persist": false,
            "lifecycle_status": "active"
          }
        ]
      }
    },
    {
      "id": "draft_update",
      "title": "Draft the manager update",
      "node": "Decision Layer",
      "kind": "tool",
      "explanation": "The agent uses the user-provided format from temporary memory to create a draft.",
      "task_status": "Draft created.",
      "workflow_state": "completed",
      "summary": "The update draft used a temporary memory entry that can later be promoted if desired.",
      "assistant_message": "I drafted the manager update using your requested format.",
      "final_answer": "The draft is ready. The format came from temporary memory because central memory did not have it.",
      "tool_call": {
        "name": "draft_email_to_contact",
        "why_selected": "The required format is now available in temporary memory.",
        "input_payload": {
          "attendee": "Dana Rivera",
          "email": "dana@example.com",
          "candidate_times": [
            "Project update in format: {manager_update_format}"
          ],
          "duration": 0
        },
        "execution_description": "The tool creates a mock manager update draft.",
        "raw_output": {
          "recipient": "dana@example.com",
          "subject": "Today's project update",
          "body": "Format used: {manager_update_format}. Status: bug backlog down 20 percent; design review moved to Thursday."
        },
        "input_checks": [
          {
            "validator_name": "Format available",
            "rule_description": "The temporary memory must include the requested format.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Ask the user for the format again."
          }
        ],
        "output_checks": [
          {
            "validator_name": "Draft schema valid",
            "rule_description": "The draft output should include recipient, subject, and body.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Retry the draft."
          }
        ],
        "policy_check": {
          "policy_name": "Temporary memory can support the current task",
          "policy_purpose": "The agent is allowed to use temporary memory without promoting it.",
          "checked": true,
          "passed": true,
          "action": "allowed",
          "escalation": ""
        },
        "final_status": "passed",
        "retry_note": "",
        "human_approval_required": false
      }
    }
  ]
}
---
# Teacher Notes

This case is useful when you want to talk about the difference between a missing
durable preference and a newly captured temporary preference. After the draft is
created, the student can go to the Memory tab and promote the temporary memory
entry into central memory.
