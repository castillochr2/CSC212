A DFA that checks an AI agent's tool calls follow
search -> read -> draft -> approve -> send, and blocks any send that was not approved.

Symbols: s=search, r=read, d=draft, a=approve, x=reject, e=send

Before running program run the followin on the terminal:
pip install -r requirements.txt
python -m pytest -v
python guardrail.py > data_run_output.txt

File:
-guardrail.py - the DFA, product construction, minimization, safety check, data run, JFLAP export
-test_guardrail.py - 20 test cases
-agent_log.csv - simulated agent log (8 sessions, 45 events)
-data_run_output.txt - output of the data run
-guardrail.jff - the DFA for JFLAP (made by guardrail.py)
