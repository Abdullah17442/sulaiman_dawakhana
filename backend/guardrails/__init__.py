"""Safety guardrails for the COVID-19 chatbot, one subpackage per job.

input_validation   checks on what users send (message length, upload type and size)
topic_control      keeps the chat on COVID-19 and medical help; refuses other topics
prompt_rules       the safety rules written into the AI's system prompts
context_limits     limits on what goes into a prompt (history, report text)
agent_limits       caps on the agent's tool and model calls; the CONFIRM gate
result_protection  keeps recorded model results from being changed or overstated
output_checks      checks the AI's reply before the user sees it

See README.md in this folder for where each one is applied. This file imports
nothing on purpose, so importing one guardrail never pulls in the others.
"""
