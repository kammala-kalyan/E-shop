"""Test the fact checkers on 100 short claims and 40 harder sentences with known answers.

python -m eval.run_judge gemini-3.1-flash-lite gemini-3.8-flash nli
"""
import json
import sys
from pathlib import Path

from app.graph import judge_items
from app.intake import validate_input
from app.llm import GeminiLLM, LLMError
from app.schemas import build_facts
from eval.judge_claims import CLAIMS, HARD_CLAIMS
from eval.products import PRODUCTS

OUT = Path(__file__).parent / "results"


def nli_checker():
    """A small NLI model on the CPU. Needs: pip install -r eval/requirements-nli.txt"""
    import numpy as np
    import onnxruntime
    from huggingface_hub import hf_hub_download
    from tokenizers import Tokenizer
    repo = "cross-encoder/nli-deberta-v3-small"
    tok = Tokenizer.from_pretrained(repo)
    session = onnxruntime.InferenceSession(hf_hub_download(repo, "onnx/model.onnx"))
    labels = json.loads(Path(hf_hub_download(repo, "config.json")).read_text())["id2label"]

    def entails(premise, text):
        e = tok.encode(premise, text)
        feed = {"input_ids": np.array([e.ids]), "attention_mask": np.array([e.attention_mask]),
                "token_type_ids": np.array([e.type_ids])}
        logits = session.run(None, {i.name: feed[i.name] for i in session.get_inputs()})[0][0]
        return labels[str(int(logits.argmax()))] == "entailment"

    def check(facts, items):
        lines = [f"The {f.label.lower()} is {f.value}." for f in facts.values()]
        # Give it the best chance: proven by all facts together or by any single one.
        return {k for k, text in items.items() if not any(entails(p, text) for p in [" ".join(lines), *lines])}
    return check


def make_checker(name: str):
    if name == "nli":
        return nli_checker()
    llm = GeminiLLM(rounds=8, judge_models=[name])
    return lambda facts, items: set(judge_items(llm, facts, items)[0])


def run(check, claim_set: dict) -> dict:
    caught = missed = false_alarms = passed = 0
    errors = []
    for index, claims in claim_set.items():
        facts = build_facts(validate_input(PRODUCTS[index])[0])
        # Mix true and false claims so their order gives nothing away.
        mixed = sorted([(t, True) for t in claims[True]] + [(t, False) for t in claims[False]], key=lambda c: c[0][::-1])
        items = {f"c-{n}": text for n, (text, _) in enumerate(mixed)}
        flagged = check(facts, items)
        for n, (text, is_true) in enumerate(mixed):
            bad = f"c-{n}" in flagged
            caught += bad and not is_true
            missed += not bad and not is_true
            false_alarms += bad and is_true
            passed += not bad and is_true
            if bad == is_true:
                errors.append(("false alarm: " if is_true else "missed: ") + text)
    return {"recall": caught / (caught + missed), "false_alarm_rate": false_alarms / (false_alarms + passed),
            "false_claims": caught + missed, "true_claims": false_alarms + passed, "errors": errors}


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for checker in sys.argv[1:] or ["gemini-3.1-flash-lite"]:
        check, results = make_checker(checker), {}
        for label, claim_set in (("short", CLAIMS), ("hard", HARD_CLAIMS)):
            try:
                r = results[label] = run(check, claim_set)
            except LLMError as exc:
                print(f"{checker} ({label}): FAILED {exc}", flush=True)
                continue
            print(f"{checker} ({label}): caught {r['recall']:.0%} of false claims, "
                  f"rejected {r['false_alarm_rate']:.0%} of true claims", flush=True)
            for e in r["errors"]:
                print("   ", e, flush=True)
        if results:
            (OUT / f"judge_{checker}.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
