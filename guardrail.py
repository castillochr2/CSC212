import csv
import sys

# Symbols: s=search r=read d=draft a=approve x=reject e=send
SIGMA = "srdaxe"
TOOLS = {"search": "s", "read": "r", "draft": "d",
         "approve": "a", "reject": "x", "send": "e"}

#DFA
def make_dfa(rows, start, accept, trap):
    delta = {}
    for q in rows:
        for c in SIGMA:
            delta[(q, c)] = rows[q].get(c, trap)
    return {"states": list(rows), "delta": delta, "start": start, "accept": accept}

W = make_dfa({
    "w0": {"s": "w1"},
    "w1": {"s": "w1", "r": "w2"},
    "w2": {"s": "w2", "r": "w2", "d": "w3"},
    "w3": {"s": "w3", "r": "w3", "d": "w3", "a": "w3", "x": "w2", "e": "w0"},
    "wT": {},
}, "w0", {"w0"}, "wT")

S = make_dfa({
    "s0": {"s": "s0", "r": "s0", "d": "s0", "a": "s1", "x": "s0"},
    "s1": {"s": "s1", "r": "s1", "d": "s0", "a": "s1", "x": "s0", "e": "s0"},
    "sT": {},
}, "s0", {"s0", "s1"}, "sT")

H = make_dfa({
    "Idle": {"s": "Searched"},
    "Searched": {"s": "Searched", "r": "Read"},
    "Read": {"s": "Read", "r": "Read", "d": "Drafted"},
    "Drafted": {"s": "Drafted", "r": "Drafted", "d": "Drafted", "a": "Approved", "x": "Read"},
    "Approved": {"s": "Approved", "r": "Approved", "d": "Drafted", "a": "Approved",
                 "x": "Read", "e": "Idle"},
    "Blocked": {},
}, "Idle", {"Idle"}, "Blocked")

def run(dfa, word):
    q = dfa["start"]
    trace = [q]
    for c in word:
        q = dfa["delta"][(q, c)]
        trace.append(q)
    return trace

def accepts(dfa, word):
    return run(dfa, word)[-1] in dfa["accept"]

def product(m1, m2):
    start = (m1["start"], m2["start"])
    states = [start]
    delta = {}
    i = 0
    while i < len(states):
        p, q = states[i]
        for c in SIGMA:
            nxt = (m1["delta"][(p, c)], m2["delta"][(q, c)])
            delta[((p, q), c)] = nxt
            if nxt not in states:
                states.append(nxt)
        i += 1
    accept = {pq for pq in states if pq[0] in m1["accept"] and pq[1] in m2["accept"]}
    return {"states": states, "delta": delta, "start": start, "accept": accept}

def minimize(dfa):
    group = {q: (q in dfa["accept"]) for q in dfa["states"]}
    while True:
        new = {}
        for q in dfa["states"]:
            new[q] = (group[q],) + tuple(group[dfa["delta"][(q, c)]] for c in SIGMA)
        if len(set(new.values())) == len(set(group.values())):
            return len(set(group.values()))
        group = new

def find_unsafe(m, trap):
    pm = product(m, S)
    return [pq for pq in pm["states"] if pq[1] == "sT" and pq[0] != trap]

def verdict(final):
    if final == "Idle":
        return "ALLOW"
    if final == "Blocked":
        return "VIOLATION"
    return "INCOMPLETE"

def load_log(path):
    sessions = {}
    with open(path) as f:
        for row in csv.DictReader(f):
            sessions.setdefault(row["session"], []).append(row["tool"])
    return sessions

def write_jff(dfa, path):
    lines = ["<structure><type>fa</type><automaton>"]
    for i, q in enumerate(dfa["states"]):
        extra = ("<initial/>" if q == dfa["start"] else "") + ("<final/>" if q in dfa["accept"] else "")
        lines.append(f'<state id="{i}" name="{q}"><x>{100 + 130 * i}</x><y>200</y>{extra}</state>')
    for (q, c), r in dfa["delta"].items():
        a, b = dfa["states"].index(q), dfa["states"].index(r)
        lines.append(f"<transition><from>{a}</from><to>{b}</to><read>{c}</read></transition>")
    lines.append("</automaton></structure>")
    with open(path, "w") as f:
        f.write("\n".join(lines))

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "agent_log.csv"
    for sid, tools in load_log(path).items():
        word = "".join(TOOLS[t] for t in tools)
        trace = run(H, word)
        print(f"{sid} {word} -> {verdict(trace[-1])}")
        for t, q in zip(tools, trace[1:]):
            print(f"   {t:8} {q}")
    P = product(W, S)
    print("W x S states:", len(P["states"]), "-> after minimizing:", minimize(P))
    print("W alone unsafe states:", len(find_unsafe(W, "wT")))
    print("H unsafe states:", len(find_unsafe(H, "Blocked")))
    write_jff(H, "guardrail.jff")