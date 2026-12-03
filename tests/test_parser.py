from agent.parser import parse_diagnosis

GOOD = '{"root_cause":"cooling_failure","confidence":0.9,"evidence":["fan_rpm=0"],"recommended_action":"Replace fan"}'

def test_clean_json():
    d = parse_diagnosis(GOOD); assert d["parse_ok"] and d["root_cause"] == "cooling_failure"

def test_markdown_and_chatter():
    d = parse_diagnosis("Sure!\n```json\n" + GOOD + "\n```\nHope it helps"); assert d["parse_ok"]

def test_confidence_percent_and_string_evidence():
    d = parse_diagnosis('{"root_cause":"cooling_failure","confidence":"85%","evidence":"fan 0","recommended_action":"x"}')
    assert d["parse_ok"] and d["confidence"] == 0.85 and d["evidence"] == ["fan 0"]

def test_invalid_cause_falls_back():
    d = parse_diagnosis('{"root_cause":"aliens","confidence":1,"evidence":[],"recommended_action":"x"}')
    assert not d["parse_ok"] and d["root_cause"] == "unknown"

def test_garbage_and_empty():
    assert not parse_diagnosis("no json here")["parse_ok"]
    assert not parse_diagnosis("")["parse_ok"]
