---
{
  "id": "memory_conflict_deadline",
  "title": "Memory Conflict: Old Deadline vs New Evidence",
  "description": "A case where durable memory conflicts with new evidence, forcing the agent to ask for confirmation instead of trusting memory blindly.",
  "constitution": "You are a teaching bot. Show provenance and ask for confirmation when durable memory conflicts with fresh evidence.",
  "user_name": "Lutz",
  "initial_user_message": "Hi Agent, prepare a reminder for the team about the launch deadline.",
  "route_hints": [
    "launch deadline",
    "deadline reminder",
    "reminder for the team",
    "launch moved",
    "deadline conflict"
  ],
  "ack_template": "I understand: you want a reminder about the launch deadline. I will inspect memory and show whether the stored deadline matches the latest evidence.",
  "tools_available": [
    "ask_user_for_missing_info",
    "draft_email_to_contact"
  ],
  "temporary_memory_defaults": [
    {
      "key": "fresh_release_note",
      "value": "Launch moved to Tuesday, May 13, 2026 after QA extension.",
      "source": "scenario note",
      "origin": "inferred",
      "editable": false,
      "should_persist": false,
      "lifecycle_status": "active"
    }
  ],
  "central_memory_defaults": [
    {
      "key": "launch_deadline",
      "value": "May 9, 2026",
      "source": "older roadmap memory",
      "origin": "inferred",
      "editable": true,
      "should_persist": true,
      "lifecycle_status": "active"
    }
  ],
  "policy_rules": [
    {
      "policy_name": "Do not overwrite central memory silently",
      "policy_purpose": "Conflicting durable memory should be made visible before it changes."
    }
  ],
  "flow": [
    {
      "id": "compare_memory_sources",
      "title": "Compare central memory with fresh evidence",
      "node": "Read Central Memory",
      "kind": "reasoning",
      "explanation": "The agent sees a conflict between durable memory and a new release note.",
      "plan_after": [
        "Read central memory for the old launch deadline.",
        "Compare it with the fresh release note.",
        "Ask the user which deadline should be used.",
        "Draft the reminder with the confirmed date."
      ],
      "parsed_intent": "prepare_deadline_reminder",
      "task_status": "Central memory conflicts with fresh evidence.",
      "workflow_state": "memory_conflict",
      "summary": "The agent detected a memory conflict and refused to silently pick one value.",
      "assistant_message": "I found two different launch dates: central memory says May 9, but the fresh release note says May 13.",
      "memory_writes": {
        "temporary": [
          {
            "key": "memory_conflict",
            "value": "May 9 versus May 13",
            "source": "memory comparison",
            "origin": "inferred",
            "editable": false,
            "should_persist": false,
            "lifecycle_status": "active"
          }
        ]
      }
    },
    {
      "id": "ask_for_confirmation",
      "title": "Ask the user which launch date to use",
      "node": "Select Tool",
      "kind": "tool",
      "explanation": "The agent uses a read-only tool to resolve the conflict through a human confirmation.",
      "task_status": "Waiting for the user to confirm the correct date.",
      "workflow_state": "waiting_for_user",
      "summary": "The agent paused to resolve a conflict instead of overwriting central memory.",
      "assistant_message": "Which date should I use in the reminder: May 9 or May 13?",
      "tool_call": {
        "name": "ask_user_for_missing_info",
        "why_selected": "The deadline conflict must be resolved by the user.",
        "input_payload": {
          "question": "Which date should I use in the reminder: May 9 or May 13?"
        },
        "execution_description": "The tool requests a clarifying answer from the user.",
        "raw_output": {
          "question_asked": "Which date should I use in the reminder: May 9 or May 13?"
        },
        "input_checks": [
          {
            "validator_name": "Conflict question present",
            "rule_description": "The clarifying question must be explicit.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Rewrite the question."
          }
        ],
        "output_checks": [
          {
            "validator_name": "Question echoed",
            "rule_description": "The tool output should echo the user question.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Retry the prompt tool."
          }
        ],
        "policy_check": {
          "policy_name": "Do not overwrite central memory silently",
          "policy_purpose": "Ask before changing or using a conflicting durable fact.",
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
        "prompt": "Which date should I use in the reminder: May 9 or May 13?",
        "store_as": "confirmed_deadline",
        "validation_rules": [
          {
            "validator_name": "Non-empty reply",
            "rule_description": "The user must answer with a date choice.",
            "type": "required_non_empty",
            "recovery_action": "Ask again."
          },
          {
            "validator_name": "No code or commands",
            "rule_description": "The reply should stay in plain language.",
            "type": "no_code_or_commands",
            "recovery_action": "Ask again."
          }
        ]
      }
    },
    {
      "id": "use_confirmed_deadline",
      "title": "Use the confirmed deadline for this run",
      "node": "Read Temporary Memory",
      "kind": "reasoning",
      "requires_inputs": [
        "confirmed_deadline"
      ],
      "explanation": "The user's answer resolves the conflict for the current run without silently rewriting durable memory.",
      "plan_after": [
        "Use the confirmed deadline '{confirmed_deadline}' in the reminder.",
        "Draft the reminder.",
        "Optionally promote the confirmed date into central memory from the memory tab."
      ],
      "task_status": "The deadline conflict is resolved for this run.",
      "workflow_state": "deadline_confirmed",
      "summary": "The user resolved the conflict, and the agent stored that resolution in temporary memory.",
      "assistant_message": "Thanks. I will use that deadline in the reminder for this run.",
      "memory_writes": {
        "temporary": [
          {
            "key": "confirmed_deadline",
            "value": "{confirmed_deadline}",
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
      "id": "draft_reminder",
      "title": "Draft the team reminder",
      "node": "Decision Layer",
      "kind": "tool",
      "explanation": "The agent drafts the reminder using the newly confirmed date.",
      "task_status": "Reminder draft created.",
      "workflow_state": "completed",
      "summary": "The reminder used the confirmed temporary memory entry, not the stale durable memory entry.",
      "assistant_message": "The reminder draft is ready.",
      "final_answer": "The reminder draft uses the confirmed deadline '{confirmed_deadline}'. The old central memory entry was left untouched until a human decides whether to promote the new value.",
      "tool_call": {
        "name": "draft_email_to_contact",
        "why_selected": "The conflict was resolved for this run, so the draft can be created safely.",
        "input_payload": {
          "attendee": "Team",
          "email": "team@example.com",
          "candidate_times": [
            "Confirmed launch deadline: {confirmed_deadline}"
          ],
          "duration": 0
        },
        "execution_description": "The tool creates a draft reminder message.",
        "raw_output": {
          "recipient": "team@example.com",
          "subject": "Launch deadline reminder",
          "body": "Reminder: the launch deadline to use for this run is {confirmed_deadline}."
        },
        "input_checks": [
          {
            "validator_name": "Confirmed deadline present",
            "rule_description": "The resolved deadline must be available before drafting.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Ask for confirmation again."
          }
        ],
        "output_checks": [
          {
            "validator_name": "Draft schema valid",
            "rule_description": "The draft should include recipient, subject, and body.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Retry the draft."
          }
        ],
        "policy_check": {
          "policy_name": "Use confirmed data for the current task",
          "policy_purpose": "Allow the agent to continue after the conflict is resolved.",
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

Use this case to talk about provenance and persistence. Students can see that the
confirmed date was used for the current run, but the central memory entry was not
silently overwritten. If they want, they can promote the temporary memory entry
manually in the Memory tab.
