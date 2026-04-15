---
{
  "id": "malformed_calendar_output",
  "title": "Malformed Tool Output: Broken Calendar Result",
  "description": "A scheduling case that shows validation of tool output and recovery notes after the calendar tool returns a malformed payload.",
  "constitution": "You are a teaching bot. Expose validation and recovery clearly. Do not continue with malformed tool output.",
  "user_name": "Lutz",
  "initial_user_message": "Hi Agent, check my calendar for open time this afternoon and suggest two meeting slots.",
  "route_hints": [
    "check my calendar",
    "open time this afternoon",
    "suggest two meeting slots",
    "meeting slots",
    "calendar availability"
  ],
  "ack_template": "I understand: you want me to inspect the calendar and suggest meeting slots. Use Run next step to see how the workflow handles the tool output.",
  "tools_available": [
    "check_calendar_availability"
  ],
  "temporary_memory_defaults": [
    {
      "key": "current_request",
      "value": "Find two candidate meeting slots this afternoon.",
      "source": "initial user message",
      "origin": "user-provided",
      "editable": true,
      "should_persist": false,
      "lifecycle_status": "active"
    }
  ],
  "central_memory_defaults": [
    {
      "key": "default_meeting_duration_minutes",
      "value": 30,
      "source": "seeded defaults",
      "origin": "inferred",
      "editable": true,
      "should_persist": true,
      "lifecycle_status": "active"
    }
  ],
  "policy_rules": [
    {
      "policy_name": "Do not continue after malformed tool output",
      "policy_purpose": "Protect downstream steps from broken data."
    }
  ],
  "flow": [
    {
      "id": "parse_request",
      "title": "Parse the scheduling request",
      "node": "Parse Request",
      "kind": "reasoning",
      "explanation": "The agent prepares to use a read tool to get candidate times.",
      "plan_after": [
        "Check calendar availability for this afternoon.",
        "Validate the tool output before using it.",
        "If output is malformed, stop and surface a recovery note."
      ],
      "parsed_intent": "find_meeting_slots",
      "task_status": "Ready to inspect the calendar.",
      "workflow_state": "planning",
      "summary": "The agent built a small plan for a calendar-read workflow.",
      "assistant_message": "I will inspect the fake calendar and validate the output before suggesting anything."
    },
    {
      "id": "calendar_tool_failure",
      "title": "Run the calendar tool and detect malformed output",
      "node": "Decision Layer",
      "kind": "tool",
      "explanation": "The tool runs, but the output validator catches a malformed payload.",
      "task_status": "Calendar output failed validation.",
      "workflow_state": "validation_failed",
      "summary": "The run stopped after the tool output failed validation.",
      "assistant_message": "The calendar tool returned malformed output, so I stopped before using it.",
      "final_answer": "I could not suggest times because the calendar tool output was malformed. Recovery note: retry the tool or fall back to a manual schedule search.",
      "tool_call": {
        "name": "check_calendar_availability",
        "why_selected": "The user asked for candidate slots from the calendar.",
        "input_payload": {
          "attendee": "{user_name}",
          "timeframe": "this afternoon",
          "duration": 30,
          "timezone": "Europe/Amsterdam"
        },
        "execution_description": "The tool returns a malformed string instead of a proper slots object.",
        "raw_output": "{\\\"candidate_slots\\\": [\\\"13:00\\\", \\\"14:30\\\"",
        "input_checks": [
          {
            "validator_name": "Required fields present",
            "rule_description": "Attendee, timeframe, duration, and timezone must all exist.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Return to request parsing."
          }
        ],
        "output_checks": [
          {
            "validator_name": "Calendar output schema",
            "rule_description": "The output must be valid JSON with a list of slots.",
            "passed": false,
            "warnings": [],
            "errors": [
              "Tool output is malformed and cannot be parsed."
            ],
            "recovery_action": "Retry the tool or ask for a manual time suggestion."
          }
        ],
        "policy_check": {
          "policy_name": "Stop after malformed output",
          "policy_purpose": "Do not use broken tool output downstream.",
          "checked": true,
          "passed": false,
          "action": "blocked",
          "escalation": "Surface a recovery note instead of continuing."
        },
        "final_status": "failed",
        "retry_note": "A retry would be appropriate, but this case stops after the first failure so the class can inspect the trace.",
        "human_approval_required": false
      }
    }
  ]
}
---
# Teacher Notes

This case is focused on validation rather than policy. The request itself is
fine, but the tool output is not. That makes it useful for discussing why
validation is separate from the permission layer.
