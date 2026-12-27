"""Mask -> LLM -> unmask, and a check of what the model did with the labels.

    uv sync --extra llm
    ant auth login            # or set ANTHROPIC_API_KEY
    uv run python examples/llm_demo.py
    uv run python examples/llm_demo.py --offline   # no API call: a scripted reply

Only the masked text leaves the machine. The mapping stays in this process.
"""

from __future__ import annotations

import argparse
import sys

from maska import Masker
from maska.check import check_labels

MODEL = "claude-opus-5-5"

DOCUMENT = """\
Наказ № 57-к від 12.02.2026
ПРИЙНЯТИ Ковальчука Дмитра Сергійовича на посаду інженера-програміста з 16.02.2026.
Підстава: заява Ковальчука Д.С. від 10.02.2026. Контакти працівника:
dmytro.kovalchuk@example.net, +380 67 318 22 41, РНОКПП 3030526017.
Зарплату перераховувати на IBAN UA873005282616751361341252427.
Адреса: 02094, м. Київ, вул. Червоноткацька, буд. 44, кв. 17.
Погоджено: начальник відділу кадрів Мороз Н.П.
"""

TASK = (
    "Напиши короткий лист працівнику з привітанням і переліком того, що треба принести "
    "у відділ кадрів. Укажи, хто погодив наказ."
)

SYSTEM = (
    "У тексті персональні дані замінено мітками на зразок <PERSON_1>, <EMAIL_1>. "
    "Використовуй мітки точно так, як вони написані: не змінюй, не перекладай, "
    "не вигадуй нових і не намагайся відновити дані за ними. Відповідай українською."
)


def ask_claude(prompt: str) -> str:
    import anthropic

    client = anthropic.Anthropic()
    response = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM,
        output_config={"effort": "low"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",  # on a policy decline, retry on a fallback model
        messages=[{"role": "user", "content": prompt}],
    )
    if response.stop_reason == "refusal":
        raise SystemExit(f"The model declined: {response.stop_details}")
    return "".join(b.text for b in response.content if b.type == "text")


def scripted_reply(prompt: str) -> str:
    """What a model that misbehaves a little might write, to show every check firing."""
    return (
        "Шановний <PERSON_1>!\n"
        "Вітаємо з прийняттям на посаду. Принесіть, будь ласка, паспорт і копію РНОКПП "
        "<RNOKPP_1>. Лист продублюємо на < email_1 >.\n"
        "Наказ погодив [PERSON_3]. З питань звертайтеся до <PERSON_4>."
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--offline", action="store_true", help="do not call the API")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    masked = Masker().mask(DOCUMENT)
    prompt = f"{TASK}\n\n{masked.text}"
    print("== Sent to the model ==\n" + prompt)

    reply = scripted_reply(prompt) if args.offline else ask_claude(prompt)
    print("== Model reply (masked) ==\n" + reply + "\n")

    report = check_labels(reply, masked.mapping, masked.text)
    print("== Label check ==")
    print(f"  kept verbatim : {report.kept}")
    print(f"  reformatted   : {report.reformatted}  (restored anyway)")
    print(f"  mangled       : {report.mangled}  (NOT restored)")
    print(f"  unknown       : {report.unknown}  (model invented them)")
    print(f"  not used      : {report.dropped}\n")

    restored = Masker.unmask(reply, masked.mapping)
    print("== Restored reply ==\n" + restored.text)
    if restored.unknown_labels:
        print(f"\nUnknown labels left as they are: {restored.unknown_labels}")
    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
