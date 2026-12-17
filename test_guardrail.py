import itertools
import pytest
from guardrail import H, S, W, SIGMA, run, accepts, product, minimize, find_unsafe, load_log, verdict

TABLE = {
    "Idle": {"s": "Searched"},
    "Searched": {"s": "Searched", "r": "Read"},
    "Read": {"s": "Read", "r": "Read", "d": "Drafted"},
    "Drafted": {"s": "Drafted", "r": "Drafted", "d": "Drafted", "a": "Approved", "x": "Read"},
    "Approved": {"s": "Approved", "r": "Approved", "d": "Drafted", "a": "Approved",
                 "x": "Read", "e": "Idle"},
    "Blocked": {},
}
GET_TO = {"Idle": "", "Searched": "s", "Read": "sr", "Drafted": "srd",
          "Approved": "srda", "Blocked": "e"}

@pytest.mark.parametrize("state", list(TABLE))
def test_transitions_from(state):
    for c in SIGMA:
        assert run(H, GET_TO[state] + c)[-1] == TABLE[state].get(c, "Blocked")

@pytest.mark.parametrize("word", ["", "srdae", "srdxdae", "srdaesrdae"])
def test_accepted(word):
    assert accepts(H, word)

@pytest.mark.parametrize("word", ["srde", "srdade", "dae", "srda", "srdaee", "rdae"])
def test_rejected(word):
    assert not accepts(H, word)

def test_product_and_minimize():
    P = product(W, S)
    assert len(P["states"]) == 12
    assert minimize(P) == 6
    assert minimize(H) == 6

def test_same_language_as_product():
    P = product(W, S)
    for n in range(7):
        for w in itertools.product(SIGMA, repeat=n):
            assert accepts(H, w) == accepts(P, w)

def test_safety():
    assert len(find_unsafe(W, "wT")) > 0
    assert find_unsafe(H, "Blocked") == []

def test_data_run():
    log = load_log("agent_log.csv")
    assert sum(len(t) for t in log.values()) >= 30
    results = {}
    for sid, tools in log.items():
        word = "".join({"search": "s", "read": "r", "draft": "d", "approve": "a",
                        "reject": "x", "send": "e"}[t] for t in tools)
        results[sid] = verdict(run(H, word)[-1])
    assert list(results.values()).count("VIOLATION") == 4
    assert results["S07"] == "INCOMPLETE"