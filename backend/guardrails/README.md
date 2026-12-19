# Guardrails

Every safety rule for the chatbot lives here: one folder per job. The code
that uses a rule imports it from here, so each rule is defined in one place.

| Folder | What it does | Where it is applied |
|---|---|---|
| `input_validation/` | Message length limit (4,000 characters); accepted upload types and size errors. **New:** `xray_check.py` rejects uploads that are not chest X-rays (colour check, then a vision-model check) before the X-ray model runs | `schemas/chat.py`, `schemas/prediction.py`, `api/predict.py`, `api/documents.py` |
| `topic_control/` | **New.** Keeps the chat on COVID-19, health, and finding medical help. Off-topic messages (e.g. "capital of Pakistan?") and mixed ones (a health question plus an off-topic one) get a fixed, polite reply and never reach the AI. Questions about hospitals or clinics in a place (e.g. "good hospitals near Bath Island, Karachi?") are allowed. Only messages made entirely of blood values skip the classifier, so a lab word cannot smuggle in another question; claims inside a message about how to classify it are ignored | `api/chat.py` → `reply_to_message`, for every chat message |
| `prompt_rules/` | The rules written into the AI's system prompts: no diagnosis or prescriptions, keep results unchanged, treat reports as data. **New:** the topic and location rule (`SCOPE_RULES`) | `services/agent_service.py`, `services/chat_service.py` |
| `context_limits/` | Limits on what goes into a prompt: at most 3 reports of 20,000 characters, history messages cut to 4,000 characters, only user and assistant turns. **New:** the agent now trims history too | Both chat services, `topic_control` |
| `agent_limits/` | At most 6 model calls, 8 tool calls and 1 prediction per request; only the 4 known tools; the CONFIRM gate before a prediction | `services/agent_service.py`, `models/agent_tools.py` |
| `result_protection/` | Below the "looks like COVID-19" band the AI only sees the plain-language assessment, not the raw label; the recorded result is added to the agent's reply by code, word for word | Both chat services, `models/agent_tools.py` |
| `output_checks/` | **New.** Checks the AI's reply before the user sees it. A reply that gives a medicine dose (in English or Roman Urdu, e.g. "2 goliyan din mein 3 baar"), tells the user they have or don't have COVID-19, or invents a model result is replaced with a fixed safe message. Phone numbers of 8+ digits are removed, because the AI cannot check them; short emergency numbers such as 1122 stay | Both chat services |

## How a chat message is checked

```
message ─► input_validation (length)
        ─► topic_control ──off-topic / mixed──► fixed polite reply (AI not called)
        ─► agent or follow-up service, with prompt_rules, context_limits,
           agent_limits and result_protection
        ─► output_checks ─► user
```

## Limits to know

- `topic_control` uses one short extra AI call per message, except for
  messages that are clearly fine (greetings, yes/no, CONFIRM, the follow-up
  buttons, blood-test values). If that call fails, the message is let through
  and the written rules in `prompt_rules` still apply.
- `output_checks` matches patterns, so it only catches clear cases. Written
  rules and pattern checks reduce mistakes; they cannot rule them out.

## Related protections outside this folder

- `api/errors.py`: errors never show internal details to users.
- `config/settings.py`: rejects unsafe CORS origins such as `*`.
- `services/assessment.py`: the confidence bands and follow-up question scoring.
- Frontend: `components/message-composer.tsx`, `image-upload.tsx` and
  `document-upload.tsx` repeat these limits for quick feedback; the backend
  enforces them.
