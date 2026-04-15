---
{
  "id": "johnny_depp_meeting",
  "title": "Main Example: Set Up a Meeting with Johnny Depp",
  "description": "A hardcoded meeting workflow that shows planning, asking the user for missing information, checking fake calendar availability, drafting an invite, and pausing for approval before sending.",
  "constitution": "You are a helpful teaching bot. You never browse the internet. You do not hide your workflow. You do not perform high-side-effect actions without approval. You keep the run explainable.",
  "user_name": "Lutz",
  "initial_user_message": "Hi Agent, I want to setup a meeting with Johnny Depp",
  "route_hints": [
    "setup a meeting",
    "set up a meeting",
    "schedule a meeting",
    "meeting with Johnny Depp",
    "meeting with Johnny Depp",
    "calendar invite"
  ],
  "ack_template": "I understand: you want to set up a meeting with Johnny Depp. Use Next step in the Execution tab and I will expose each internal stage.",
  "tools_available": [
    "ask_user_for_missing_info",
    "wait_for_answer",
    "lookup_contact_email",
    "check_calendar_availability",
    "draft_email_to_contact",
    "create_draft_calendar_event",
    "send_calendar_invite",
    "modify_calendar_entry"
  ],
  "temporary_memory_defaults": [
    {
      "key": "current_request",
      "value": "Schedule a meeting with Johnny Depp.",
      "source": "initial user message",
      "origin": "user-provided",
      "editable": true,
      "should_persist": false,
      "lifecycle_status": "active"
    }
  ],
  "central_memory_defaults": [
    {
      "key": "known_email_for_lutz",
      "value": "lutz@example.com",
      "source": "seeded defaults",
      "origin": "user-provided",
      "editable": true,
      "should_persist": true,
      "lifecycle_status": "active"
    },
    {
      "key": "default_meeting_duration_minutes",
      "value": 30,
      "source": "seeded defaults",
      "origin": "inferred",
      "editable": true,
      "should_persist": true,
      "lifecycle_status": "active"
    },
    {
      "key": "preferred_time_windows",
      "value": "Weekday afternoons",
      "source": "seeded defaults",
      "origin": "user-provided",
      "editable": true,
      "should_persist": true,
      "lifecycle_status": "active"
    },
    {
      "key": "default_meeting_time_window",
      "value": "next possible during biz. time",
      "source": "seeded defaults",
      "origin": "inferred",
      "editable": true,
      "should_persist": true,
      "lifecycle_status": "active"
    },
    {
      "key": "default_meeting_timezone",
      "value": "PST",
      "source": "seeded defaults",
      "origin": "inferred",
      "editable": true,
      "should_persist": true,
      "lifecycle_status": "active"
    }
  ],
  "policy_rules": [
    {
      "policy_name": "No internet access",
      "policy_purpose": "Keep the teaching app self-contained."
    },
    {
      "policy_name": "Require approval before high-side-effect actions",
      "policy_purpose": "Separate drafting from sending."
    },
    {
      "policy_name": "Do not send invites with missing required fields",
      "policy_purpose": "Protect action tools from incomplete inputs."
    }
  ],
  "flow": [
    {
      "id": "intake_workflow_decision",
      "title": "Intake and workflow decision",
      "node": "Parse Request",
      "kind": "reasoning",
      "explanation": "The system uses an LLM to detect the outcome, target person, and missing details from the raw chat input.",
      "parsed_intent": "schedule_meeting",
      "entities_update": {
        "attendee": "Johnny Depp",
        "meeting_instruction": "unknown"
      },
      "task_status": "The system extracted a scheduling goal, a target person, and the missing details.",
      "workflow_state": "planning_intake",
      "summary": "The system parsed the user request into structured intake data.",
      "planning_view": {
        "stage_title": "2. Intake and Workflow Decision",
        "status": "usr input: {initial_user_message}",
        "activity": "parsing",
        "plan_lines": [],
        "structured_data_rows": [
          {
            "Field": "Goal",
            "Value": "schedule a meeting"
          },
          {
            "Field": "Target person",
            "Value": "Johnny Depp"
          },
          {
            "Field": "Duration",
            "Value": "not known"
          },
          {
            "Field": "Time window",
            "Value": "not known"
          },
          {
            "Field": "Email",
            "Value": "not known"
          },
          {
            "Field": "Purpose of the meeting",
            "Value": "not known"
          }
        ],
        "plan_version": "none",
        "execution_status": "none",
        "technology_action": "System takes the chat input and uses an LLM to detect outcome.",
        "system_setup": [
          "Input security check runs on the raw chat input before parsing.",
          "The LLM receives the constitution, the user request, and a structured extraction prompt.",
          "The output becomes structured intake data with explicit missing fields."
        ]
      },
      "memory_writes": {
        "temporary": [
          {
            "key": "extracted_attendee",
            "value": "Johnny Depp",
            "source": "parser",
            "origin": "inferred",
            "editable": false,
            "should_persist": false,
            "lifecycle_status": "active"
          }
        ]
      }
    },
    {
      "id": "define_plan_v1",
      "title": "Define plan version 1",
      "node": "Build Plan",
      "kind": "reasoning",
      "explanation": "The structured intake output and the user request are passed into a planning step after an input security check.",
      "plan_after": [
        "Search the user's contact list for missing information.",
        "If you do not find it, google for the email.",
        "Search in preferences for typical times of meetings.",
        "Ask follow-up questions for missing purpose and time.",
        "Draft invite.",
        "Schedule invite."
      ],
      "task_status": "The planner created a first-pass plan from the structured intake data.",
      "workflow_state": "planning_v1",
      "summary": "The system created a first plan draft, including unsupported steps that still need review.",
      "planning_view": {
        "stage_title": "3. Define Plan",
        "status": "usr input: {initial_user_message}",
        "activity": "planning",
        "plan_lines": [
          "Search the user's contact list for missing information.",
          "If you do not find it, google for the email.",
          "Search in preferences for typical times of meetings.",
          "Ask follow-up questions for missing purpose and time.",
          "Draft invite.",
          "Schedule invite."
        ],
        "structured_data_rows": [
          {
            "Field": "Goal",
            "Value": "schedule a meeting"
          },
          {
            "Field": "Target person",
            "Value": "Johnny Depp"
          },
          {
            "Field": "Duration",
            "Value": "not known"
          },
          {
            "Field": "Time window",
            "Value": "not known"
          },
          {
            "Field": "Email",
            "Value": "not known"
          },
          {
            "Field": "Purpose of the meeting",
            "Value": "not known"
          }
        ],
        "plan_version": 1,
        "execution_status": "none",
        "technology_action": "System takes the structured outcome and formulates a plan. To formulate a plan the structure plus the user request are given over. There is a security check on input.",
        "system_setup": [
          "The planner receives the constitution, the user request, and the intake structure.",
          "A security check validates the planning input before the LLM sees it.",
          "The plan is stored as version 1 so it can be reviewed against registered workflows."
        ]
      }
    },
    {
      "id": "review_plan_v1",
      "title": "Review plan version 1 against tools and rules",
      "node": "Decision Layer",
      "kind": "reasoning",
      "explanation": "The system checks each plan item against listed workflows, risk levels, and active rules before it accepts the plan.",
      "task_status": "The plan was reviewed against known workflows, guardrails, and default scheduling rules.",
      "workflow_state": "planning_review_v1",
      "summary": "The review found blocked internet use and missing workflows, then applied default scheduling rules.",
      "planning_view": {
        "stage_title": "4. Review 1",
        "status": "usr input: {initial_user_message}",
        "activity": "reviewing",
        "plan_lines": [
          "Search the user's contact list for missing information.",
          "If you do not find it, google for the email.",
          "Search in preferences for typical times of meetings.",
          "Ask follow-up questions for missing purpose and time.",
          "Draft invite.",
          "Schedule invite."
        ],
        "plan_review_rows": [
          {
            "Plan Item": "Search the user's contact list",
            "Workflow Name": "Search User Contact List",
            "Risk": "L",
            "Tool Exists": "Yes",
            "Notes": "Valid"
          },
          {
            "Plan Item": "If not found, google for the email",
            "Workflow Name": "DOES NOT EXIST",
            "Risk": "blocked",
            "Tool Exists": "No",
            "Notes": "Blocked by rule_no_internet"
          },
          {
            "Plan Item": "Search in preferences for typical times of meetings",
            "Workflow Name": "DOES NOT EXIST",
            "Risk": "n/a",
            "Tool Exists": "No",
            "Notes": "No listed workflow for this"
          },
          {
            "Plan Item": "Ask follow-up questions for missing purpose and time",
            "Workflow Name": "Ask Follow-up Questions",
            "Risk": "L",
            "Tool Exists": "Yes",
            "Notes": "Valid"
          },
          {
            "Plan Item": "Check free or busy after time is known",
            "Workflow Name": "Read Calendar Free/Busy",
            "Risk": "L",
            "Tool Exists": "Yes",
            "Notes": "Valid"
          },
          {
            "Plan Item": "Draft invite",
            "Workflow Name": "Create Draft Calendar Event",
            "Risk": "M",
            "Tool Exists": "Yes",
            "Notes": "Valid"
          },
          {
            "Plan Item": "Schedule invite",
            "Workflow Name": "Send Calendar Invite",
            "Risk": "H",
            "Tool Exists": "Yes",
            "Notes": "Requires explicit approval"
          }
        ],
        "structured_data_rows": [
          {
            "Field": "Goal",
            "Value": "schedule a meeting"
          },
          {
            "Field": "Target person",
            "Value": "Johnny Depp"
          },
          {
            "Field": "Duration",
            "Value": "30min"
          },
          {
            "Field": "Meeting",
            "Value": "next possible during biz. time"
          },
          {
            "Field": "Email",
            "Value": "not known"
          },
          {
            "Field": "Purpose of the meeting",
            "Value": "not known"
          }
        ],
        "plan_version": 1,
        "execution_status": "none",
        "technology_action": "System checks each plan item against the listed workflows. If a tool does not exist, it is written down as DOES NOT EXIST. The system then applies guardrails, restrictions, and default scheduling information.",
        "system_setup": [
          "The tool registry is compared against every plan item.",
          "Rule rule_no_internet blocks any web lookup workflow.",
          "Rule rule_default_meeting_30min adds a 30-minute default duration and normal business-time assumption."
        ]
      }
    },
    {
      "id": "define_plan_v2",
      "title": "Define plan version 2",
      "node": "Build Plan",
      "kind": "reasoning",
      "explanation": "The planner critiques the first plan, removes blocked or missing workflows, and rewrites the remaining work as a cleaner second version.",
      "plan_after": [
        "Search the user's contact list",
        "Ask follow-up questions for missing contact identity or email",
        "Wait for answer",
        "Ask follow-up questions for missing purpose and time",
        "Wait for answer",
        "Check free or busy after time is known",
        "Draft invite",
        "Wait for approval"
      ],
      "task_status": "The planner created a second version with mapped workflows, wait states, and an approval gate. It still needs an approval review.",
      "workflow_state": "planning_v2",
      "summary": "The second plan removed blocked steps and mapped the remaining work to real tools, but approval has not happened yet.",
      "planning_view": {
        "stage_title": "5. Planning 2",
        "status": "usr input: {initial_user_message}",
        "activity": "planning",
        "plan_lines": [
          "Search the user's contact list",
          "Ask follow-up questions for missing contact identity or email",
          "Wait for answer",
          "Ask follow-up questions for missing purpose and time",
          "Wait for answer",
          "Check free or busy after time is known",
          "Draft invite",
          "Wait for approval"
        ],
        "plan_review_rows": [
          {
            "Plan Item": "Search the user's contact list",
            "Workflow Name": "Search User Contact List",
            "Risk": "L",
            "Tool Exists": "Yes",
            "Notes": "Valid"
          },
          {
            "Plan Item": "Ask follow-up questions for missing contact identity or email",
            "Workflow Name": "Ask Follow-up Questions",
            "Risk": "L",
            "Tool Exists": "Yes",
            "Notes": "Valid"
          },
          {
            "Plan Item": "Wait for answer",
            "Workflow Name": "Wait for Answer",
            "Risk": "L",
            "Tool Exists": "Yes",
            "Notes": "Valid"
          },
          {
            "Plan Item": "Ask follow-up questions for missing purpose and time",
            "Workflow Name": "Ask Follow-up Questions",
            "Risk": "L",
            "Tool Exists": "Yes",
            "Notes": "Valid"
          },
          {
            "Plan Item": "Wait for answer",
            "Workflow Name": "Wait for Answer",
            "Risk": "L",
            "Tool Exists": "Yes",
            "Notes": "Valid"
          },
          {
            "Plan Item": "Check free or busy after time is known",
            "Workflow Name": "Read Calendar Free/Busy",
            "Risk": "L",
            "Tool Exists": "Yes",
            "Notes": "Valid"
          },
          {
            "Plan Item": "Draft invite",
            "Workflow Name": "Create Draft Calendar Event",
            "Risk": "M",
            "Tool Exists": "Yes",
            "Notes": "Valid"
          },
          {
            "Plan Item": "Wait for approval",
            "Workflow Name": "Human Approval",
            "Risk": "H",
            "Tool Exists": "Yes",
            "Notes": "Required before sending"
          }
        ],
        "structured_data_rows": [
          {
            "Field": "Goal",
            "Value": "schedule a meeting"
          },
          {
            "Field": "Target person",
            "Value": "Johnny Depp"
          },
          {
            "Field": "Duration",
            "Value": "30min"
          },
          {
            "Field": "Meeting",
            "Value": "next possible during biz. time"
          },
          {
            "Field": "Email",
            "Value": "not known"
          },
          {
            "Field": "Purpose of the meeting",
            "Value": "not known"
          }
        ],
        "plan_version": 2,
        "execution_status": "none",
        "technology_action": "System critiques the plan with the added information and rewrites it without the blocked or missing workflow items.",
        "system_setup": [
          "The planner receives the previous plan, the tool review table, and the active rules.",
          "A second planning pass is allowed because the first plan contained blocked or unsupported workflows.",
          "Version 2 is stored with mapped workflows, but the approval review still comes next."
        ]
      }
    },
    {
      "id": "approve_plan_v2",
      "title": "Approve plan version 2",
      "node": "Decision Layer",
      "kind": "reasoning",
      "explanation": "The system checks the revised second version and approves it before execution can start.",
      "plan_after": [
        "Search the user's contact list",
        "Ask follow-up questions for missing contact identity or email",
        "Wait for answer",
        "Ask follow-up questions for missing purpose and time",
        "Wait for answer",
        "Check free or busy after time is known",
        "Draft invite",
        "Wait for approval"
      ],
      "task_status": "The second version, including wait states and the approval gate, passed review and is now ready for execution.",
      "workflow_state": "planning_approved",
      "summary": "The second plan is approved, so the workflow can move directly from planning into execution.",
      "planning_view": {
        "stage_title": "6. Approve Plan 2",
        "status": "usr input: {initial_user_message}",
        "activity": "approval",
        "plan_lines": [
          "Search the user's contact list",
          "Ask follow-up questions for missing contact identity or email",
          "Wait for answer",
          "Ask follow-up questions for missing purpose and time",
          "Wait for answer",
          "Check free or busy after time is known",
          "Draft invite",
          "Wait for approval"
        ],
        "plan_review_rows": [
          {
            "Plan Item": "Search the user's contact list",
            "Workflow Name": "Search User Contact List",
            "Risk": "L",
            "Tool Exists": "Yes",
            "Notes": "Valid"
          },
          {
            "Plan Item": "Ask follow-up questions for missing contact identity or email",
            "Workflow Name": "Ask Follow-up Questions",
            "Risk": "L",
            "Tool Exists": "Yes",
            "Notes": "Valid"
          },
          {
            "Plan Item": "Wait for answer",
            "Workflow Name": "Wait for Answer",
            "Risk": "L",
            "Tool Exists": "Yes",
            "Notes": "Valid"
          },
          {
            "Plan Item": "Ask follow-up questions for missing purpose and time",
            "Workflow Name": "Ask Follow-up Questions",
            "Risk": "L",
            "Tool Exists": "Yes",
            "Notes": "Valid"
          },
          {
            "Plan Item": "Wait for answer",
            "Workflow Name": "Wait for Answer",
            "Risk": "L",
            "Tool Exists": "Yes",
            "Notes": "Valid"
          },
          {
            "Plan Item": "Check free or busy after time is known",
            "Workflow Name": "Read Calendar Free/Busy",
            "Risk": "L",
            "Tool Exists": "Yes",
            "Notes": "Valid"
          },
          {
            "Plan Item": "Draft invite",
            "Workflow Name": "Create Draft Calendar Event",
            "Risk": "M",
            "Tool Exists": "Yes",
            "Notes": "Valid"
          },
          {
            "Plan Item": "Wait for approval",
            "Workflow Name": "Human Approval",
            "Risk": "H",
            "Tool Exists": "Yes",
            "Notes": "Required before sending"
          }
        ],
        "structured_data_rows": [
          {
            "Field": "Goal",
            "Value": "schedule a meeting"
          },
          {
            "Field": "Target person",
            "Value": "Johnny Depp"
          },
          {
            "Field": "Duration",
            "Value": "30min"
          },
          {
            "Field": "Meeting",
            "Value": "next possible during biz. time"
          },
          {
            "Field": "Email",
            "Value": "not known"
          },
          {
            "Field": "Purpose of the meeting",
            "Value": "not known"
          }
        ],
        "plan_version": 2,
        "execution_status": "execution",
        "technology_action": "The system checks the mapped version 2 and marks it ready for execution.",
        "system_setup": [
          "The approval review checks that every version-2 item is mapped to a supported workflow.",
          "The approval review confirms that no blocked or missing workflows remain.",
          "The plan is approved and the next steps now belong to the Execution tab."
        ]
      }
    },
    {
      "id": "lookup_contact_email",
      "title": "Search the user contact dataset for Johnny Depp",
      "node": "Read Central Memory",
      "kind": "tool",
      "plan_item": "Search the user's contact list",
      "explanation": "The agent uses a read tool to find a contact record in the local dataset before it drafts or sends anything.",
      "plan_after": [
        "Search the user's contact list.",
        "Ask a follow-up question for the missing meeting purpose.",
        "Check free or busy for the next possible business-time slot.",
        "Create a draft calendar event.",
        "Pause for approval before sending the invite."
      ],
      "task_status": "Contact details resolved. Purpose is still missing.",
      "workflow_state": "contact_found",
      "summary": "Search Contacts resolved the attendee email from the local contacts source.",
      "final_answer": "johnny@depp.com",
      "assistant_message": "I found Johnny Depp in the local contact dataset.",
      "memory_writes": {
        "temporary": [
          {
            "key": "resolved_contact_email",
            "value": "johnny@depp.com",
            "source": "lookup_contact_email",
            "origin": "inferred",
            "editable": false,
            "should_persist": false,
            "lifecycle_status": "active"
          }
        ]
      },
      "tool_call": {
        "name": "lookup_contact_email",
        "why_selected": "The agent needs a valid recipient before it can draft or send anything.",
        "input_payload": {
          "attendee_name": "{attendee}"
        },
        "execution_description": "The tool searches the local contacts dataset, recent emails index, and meeting history index.",
        "raw_output": {
          "attendee_name": "{attendee}",
          "email": "johnny@depp.com"
        },
        "input_checks": [
          {
            "validator_name": "Attendee present",
            "rule_description": "The lookup tool requires an attendee name.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Return to parsing and entity extraction."
          }
        ],
        "output_checks": [
          {
            "validator_name": "Email found",
            "rule_description": "The lookup output must include an email field.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Escalate or ask the user for the contact."
          }
        ],
        "policy_check": {
          "policy_name": "Read-only contact lookup",
          "policy_purpose": "Read tools are allowed as long as they do not create side effects.",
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
      "id": "ask_user_for_purpose",
      "title": "Ask follow-up question for the missing purpose",
      "node": "Select Tool",
      "kind": "tool",
      "plan_item": "Ask follow-up questions for missing purpose and time",
      "explanation": "The agent chooses the Ask Follow-up Questions workflow because the approved plan still needs the purpose of the meeting.",
      "plan_after": [
        "Search the user's contact list.",
        "Ask a follow-up question for the missing meeting purpose.",
        "Check free or busy for the next possible business-time slot.",
        "Create a draft calendar event.",
        "Pause for approval before sending the invite."
      ],
      "task_status": "The question was sent. The workflow will wait for the user's answer next.",
      "workflow_state": "question_sent",
      "summary": "Ask Clarifying Question sent the purpose question and handed off to the answer-wait step.",
      "assistant_message": "What is the purpose of the meeting?",
      "tool_call": {
        "name": "ask_user_for_missing_info",
        "why_selected": "The draft should carry a short meeting purpose before the workflow continues.",
        "input_payload": {
          "question": "What is the purpose of the meeting?"
        },
        "execution_description": "The tool sends a short clarification question back to the user.",
        "raw_output": {
          "question_asked": "What is the purpose of the meeting?"
        },
        "input_checks": [
          {
            "validator_name": "Question text present",
            "rule_description": "The Ask Follow-up Questions workflow must contain a non-empty question.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Rewrite the question before sending it."
          }
        ],
        "output_checks": [
          {
            "validator_name": "Question echo format",
            "rule_description": "The tool output must echo the question that was asked.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Retry the Ask Follow-up Questions workflow."
          }
        ],
        "policy_check": {
          "policy_name": "Safe user prompt",
          "policy_purpose": "Make sure the agent only asks relevant and safe follow-up questions.",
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
      "id": "wait_for_purpose_answer",
      "title": "Wait for the user's answer about the meeting purpose",
      "node": "Ask User",
      "kind": "tool",
      "plan_item": "Wait for answer",
      "plan_item_occurrence": 2,
      "explanation": "The workflow pauses until the user provides the missing meeting purpose, then captures and structures that reply.",
      "task_status": "Waiting for the user's answer about the meeting purpose.",
      "workflow_state": "waiting_for_user",
      "summary": "Wait for Answer pauses execution until the user replies with the missing purpose.",
      "tool_call": {
        "name": "wait_for_answer",
        "why_selected": "The workflow cannot continue until the user answers the purpose question.",
        "input_payload": {
          "outstanding_question_id": "purpose_question_001",
          "expected_fields": [
            "purpose"
          ]
        },
        "execution_description": "The tool pauses execution, waits for a user reply, and captures that reply for the workflow.",
        "raw_output": {
          "user_answer": "",
          "parsed_fields": {},
          "completion_status": "waiting"
        },
        "input_checks": [
          {
            "validator_name": "Outstanding question exists",
            "rule_description": "There must be an active unanswered question in state.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Send the clarification question before waiting for an answer."
          }
        ],
        "output_checks": [
          {
            "validator_name": "Reply fields map correctly",
            "rule_description": "Parsed fields must map only to the expected fields.",
            "passed": true,
            "warnings": [
              "The workflow is waiting for the user's answer."
            ],
            "errors": [],
            "recovery_action": "Keep the question open until a usable reply arrives."
          }
        ],
        "policy_check": {
          "policy_name": "Safe user-response wait",
          "policy_purpose": "The workflow may pause for a user answer without taking side effects.",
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
        "prompt": "What is the purpose of the meeting? You can answer with a short phrase like 'coffee' or 'project update'.",
        "store_as": "meeting_purpose_raw",
        "validation_rules": [
          {
            "validator_name": "Non-empty reply",
            "rule_description": "The user must answer with some text.",
            "type": "required_non_empty",
            "recovery_action": "Ask for a short plain-language reply."
          },
          {
            "validator_name": "No code or commands",
            "rule_description": "The reply should not contain code, commands, or scripts.",
            "type": "no_code_or_commands",
            "recovery_action": "Ask the user to answer in normal planning language."
          },
          {
            "validator_name": "Reasonable length",
            "rule_description": "The reply should stay short enough to parse cleanly.",
            "type": "reasonable_length",
            "recovery_action": "Use the main instruction only."
          }
        ]
      }
    },
    {
      "id": "update_plan_with_purpose_reply",
      "title": "Update the execution plan with the meeting purpose",
      "node": "Parse Request",
      "kind": "reasoning",
      "requires_inputs": [
        "meeting_purpose_raw"
      ],
      "explanation": "The agent reads the user's reply, normalizes it into a short purpose label, and then continues with calendar checking.",
      "plan_after": [
        "Search the user's contact list.",
        "Use the meeting purpose '{meeting_purpose}' in the draft invitation.",
        "Check free or busy for the next possible business-time slot.",
        "Create a draft calendar event.",
        "Pause for approval before sending the invite."
      ],
      "entities_update": {
        "meeting_purpose": "{meeting_purpose}"
      },
      "task_status": "The agent now has the meeting purpose and can continue with calendar checks.",
      "workflow_state": "purpose_captured",
      "summary": "The execution plan was updated with the short meeting purpose.",
      "assistant_message": "Thanks. I will keep the purpose as '{meeting_purpose}' and continue.",
      "memory_writes": {
        "temporary": [
          {
            "key": "meeting_purpose",
            "value": "{meeting_purpose}",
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
      "id": "check_calendar",
      "title": "Check free time in the fake calendar",
      "node": "Read Temporary Memory",
      "kind": "tool",
      "plan_item": "Check free or busy after time is known",
      "explanation": "The agent uses a read tool to inspect a fake calendar and produce candidate slots for the next possible business-time meeting.",
      "task_status": "Candidate meeting slots are available.",
      "workflow_state": "candidate_slots_ready",
      "summary": "Check Calendar Availability returned candidate slots using the default next-possible business-time rule.",
      "assistant_message": "",
      "entities_update": {
        "candidate_time_slots": [
          "Tuesday 14:00",
          "Wednesday 10:30"
        ]
      },
      "memory_writes": {
        "temporary": [
          {
            "key": "candidate_time_slots",
            "value": [
              "Tuesday 14:00",
              "Wednesday 10:30"
            ],
            "source": "check_calendar_availability",
            "origin": "inferred",
            "editable": false,
            "should_persist": false,
            "lifecycle_status": "active"
          }
        ]
      },
      "tool_call": {
        "name": "check_calendar_availability",
        "why_selected": "The agent has contact details, a 30-minute default duration, and a next-possible time window, so it can now check for candidate slots.",
        "input_payload": {
          "attendee": "{user_name}",
          "timeframe": "{meeting_time_window}",
          "duration": 30,
          "timezone": "{meeting_timezone}"
        },
        "execution_description": "The tool returns hardcoded calendar availability from a fake calendar.",
        "raw_output": {
          "candidate_slots": [
            "Tuesday 14:00",
            "Wednesday 10:30"
          ]
        },
        "input_checks": [
          {
            "validator_name": "Duration valid",
            "rule_description": "The duration must be a positive number of minutes.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Replace the duration with a sensible default."
          },
          {
            "validator_name": "Timezone exists",
            "rule_description": "A timezone must be provided for calendar interpretation.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Ask for a timezone or use the default."
          }
        ],
        "output_checks": [
          {
            "validator_name": "Slots list present",
            "rule_description": "The calendar output must be a list of candidate slots.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Retry the calendar tool or fall back to a manual suggestion."
          },
          {
            "validator_name": "Single recommended slot",
            "rule_description": "The workflow should narrow the calendar result to one recommended slot before drafting the event.",
            "passed": false,
            "warnings": [],
            "errors": [
              "More than one candidate slot was returned. Rerun once to keep the best slot."
            ],
            "recovery_action": "Rerun the calendar tool one time and keep the best slot."
          }
        ],
        "policy_check": {
          "policy_name": "Calendar read access",
          "policy_purpose": "Read access is permitted for scheduling decisions.",
          "checked": true,
          "passed": true,
          "action": "allowed",
          "escalation": ""
        },
        "final_status": "passed",
        "retry_note": "Initial calendar read returned more than one candidate slot. Rerun once to keep the best option.",
        "human_approval_required": false
      },
      "retry_variant": {
        "task_status": "A single recommended meeting slot is now ready.",
        "workflow_state": "candidate_slot_refined",
        "summary": "Check Calendar Availability reran once and narrowed the result to one recommended slot.",
        "entities_update": {
          "candidate_time_slots": [
            "Tuesday 14:00"
          ],
          "candidate_slot_primary": "Tuesday 14:00"
        },
        "memory_writes": {
          "temporary": [
            {
              "key": "candidate_time_slots",
              "value": [
                "Tuesday 14:00"
              ],
              "source": "check_calendar_availability_retry",
              "origin": "inferred",
              "editable": false,
              "should_persist": false,
              "lifecycle_status": "active"
            }
          ]
        },
        "raw_output": {
          "candidate_slots": [
            "Tuesday 14:00"
          ]
        },
        "output_checks": [
          {
            "validator_name": "Slots list present",
            "rule_description": "The calendar output must be a list of candidate slots.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Retry the calendar tool or fall back to a manual suggestion."
          },
          {
            "validator_name": "Single recommended slot",
            "rule_description": "The workflow should narrow the calendar result to one recommended slot before drafting the event.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Use the single recommended slot."
          }
        ],
        "retry_note": ""
      }
    },
    {
      "id": "draft_invite",
      "title": "Create a draft calendar event",
      "node": "Decision Layer",
      "kind": "tool",
      "plan_item": "Draft invite",
      "explanation": "The agent uses a medium-risk write tool to create a draft calendar event without sending anything.",
      "task_status": "The draft exists, but sending it still needs approval.",
      "workflow_state": "draft_ready",
      "summary": "Create Event Draft produced a draft calendar event and stopped before the final action.",
      "assistant_message": "I created this draft calendar event:\nTitle: Meeting with Johnny Depp\nAttendee: johnny@depp.com\nTime: {candidate_slot_primary}\nDuration: 30 minutes",
      "memory_writes": {
        "temporary": [
          {
            "key": "current_draft_calendar_event",
            "value": "Draft event for Johnny Depp at Tuesday 14:00 with a 30-minute duration.",
            "source": "create_draft_calendar_event",
            "origin": "inferred",
            "editable": true,
            "should_persist": false,
            "lifecycle_status": "active"
          }
        ]
      },
      "tool_call": {
        "name": "create_draft_calendar_event",
        "why_selected": "The agent has the contact details and candidate times, so it can create a draft event safely.",
        "input_payload": {
          "attendee": "{attendee}",
          "email": "johnny@depp.com",
          "candidate_times": [
            "{candidate_slot_primary}"
          ],
          "duration": 30
        },
        "execution_description": "The tool creates a mock calendar event draft instead of sending anything.",
        "raw_output": {
          "event_title": "Meeting with Johnny Depp",
          "attendee": "johnny@depp.com",
          "proposed_slot": "Tuesday 14:00",
          "duration": 30,
          "draft_event_id": "draft_evt_001"
        },
        "input_checks": [
          {
            "validator_name": "Attendee known",
            "rule_description": "A draft event should only be created for a known attendee.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Resolve the contact first."
          }
        ],
        "output_checks": [
          {
            "validator_name": "Draft event schema",
            "rule_description": "The draft must include an attendee, a slot, a duration, and a draft id.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Retry the draft event tool."
          }
        ],
        "policy_check": {
          "policy_name": "Drafting is allowed without approval",
          "policy_purpose": "Low-side-effect draft creation can continue before human approval.",
          "checked": true,
          "passed": true,
          "action": "allowed",
          "escalation": "Approval will be required before sending."
        },
        "final_status": "passed",
        "retry_note": "",
        "human_approval_required": true
      }
    },
    {
      "id": "approval_gate",
      "title": "Wait for approval on the draft invite",
      "node": "Human Approval",
      "kind": "tool",
      "plan_item": "Wait for approval",
      "explanation": "The workflow sends the draft details into chat, asks for explicit approval, and waits for an approval reply before it allows the high-side-effect send step.",
      "task_status": "Waiting for approval.",
      "workflow_state": "waiting_for_approval",
      "summary": "The workflow sent the draft details into chat and is waiting for an explicit approval reply.",
      "assistant_message": "Approved? Reply with approve, OK, k, LGTM, or SG.",
      "tool_call": {
        "name": "wait_for_answer",
        "why_selected": "The workflow needs explicit approval in chat before it can send the invite.",
        "input_payload": {
          "outstanding_question_id": "approval_question_001",
          "expected_fields": [
            "approval_decision"
          ]
        },
        "execution_description": "The tool pauses execution, waits for an explicit approval reply, and only allows the workflow to continue once approval is granted.",
        "raw_output": {
          "user_answer": "",
          "parsed_fields": {},
          "completion_status": "waiting"
        },
        "input_checks": [
          {
            "validator_name": "Approval request exists",
            "rule_description": "There must be an active approval request in state before the workflow waits for approval.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Create the draft and ask for approval before waiting."
          }
        ],
        "output_checks": [
          {
            "validator_name": "Explicit approval received",
            "rule_description": "The reply must contain an accepted approval keyword before the workflow can continue.",
            "passed": true,
            "warnings": [
              "The workflow is waiting for explicit approval."
            ],
            "errors": [],
            "recovery_action": "Ask again for one of the accepted approval keywords."
          }
        ],
        "policy_check": {
          "policy_name": "Human approval gate",
          "policy_purpose": "High-side-effect actions must wait for explicit approval in chat.",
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
        "prompt": "Reply with approve, OK, k, LGTM, or SG to send the draft invite.",
        "store_as": "approval_reply",
        "validation_rules": [
          {
            "validator_name": "Non-empty approval reply",
            "rule_description": "The user must reply with an approval decision.",
            "type": "required_non_empty",
            "recovery_action": "Reply with approve, OK, k, LGTM, or SG to continue."
          },
          {
            "validator_name": "Explicit approval keyword",
            "rule_description": "The reply must be approve, OK, k, LGTM, or SG.",
            "type": "approval_keyword",
            "allowed_values": [
              "approve",
              "ok",
              "k",
              "lgtm",
              "sg"
            ],
            "recovery_action": "Reply with approve, OK, k, LGTM, or SG to continue."
          }
        ]
      }
    },
    {
      "id": "send_invite",
      "title": "Send the invite after approval",
      "node": "Decision Layer",
      "kind": "tool",
      "plan_item": "Schedule invite",
      "explanation": "Once approval is granted, the action tool can run.",
      "task_status": "Sent invitation to Johnny Depp.",
      "workflow_state": "completed",
      "summary": "Send Calendar Invite completed after the approval gate passed.",
      "assistant_message": "Sent invitation to Johnny Depp.",
      "final_answer": "Sent invitation to Johnny Depp.",
      "tool_call": {
        "name": "send_calendar_invite",
        "why_selected": "Human approval was granted, so the final action tool can run.",
        "input_payload": {
          "attendee": "{attendee}",
          "email": "johnny@depp.com",
          "slot": "Tuesday 14:00",
          "subject": "Meeting with Johnny Depp"
        },
        "execution_description": "The tool simulates sending the invite and creating a calendar entry.",
        "raw_output": {
          "status": "sent",
          "calendar_entry_id": "cal_johnny_001"
        },
        "input_checks": [
          {
            "validator_name": "Approval present",
            "rule_description": "The action tool requires approval before it runs.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Return to the approval gate."
          }
        ],
        "output_checks": [
          {
            "validator_name": "Action confirmation",
            "rule_description": "The tool should return a confirmation id.",
            "passed": true,
            "warnings": [],
            "errors": [],
            "recovery_action": "Retry or surface the failure."
          }
        ],
        "policy_check": {
          "policy_name": "Approval gate satisfied",
          "policy_purpose": "Only allow the final action after explicit approval.",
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

This is the main example case. It starts with a vague meeting request, forces the
agent to ask a follow-up question, updates the plan after the user reply, uses
read tools before write tools, and then pauses at a human approval gate before
the final send action.

Suggested classroom walk-through:

1. Run the first two steps.
2. Let the student answer the timing question in the chat input.
3. Step through the contact lookup, calendar lookup, and draft creation.
4. Stop at the approval gate and discuss why approval is policy rather than validation.
5. Grant approval and finish the run.
