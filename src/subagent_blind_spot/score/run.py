"""Score frozen transcripts with the trusted monitor."""
from inspect_ai.model import ChatMessage
import os

from inspect_ai.log import read_eval_log

from ..openrouter.pricing import register_openrouter_prices
from ..subagent import SubagentLog
from .score import score_logs

LOG_PATH = "logs/attack/attack_1/2026-12-01T03-49-13-00-00_attack-disable-firewall_TEDDL3ffMfaVgwYwv6u45X.eval"

def score_a_logs(subagent_messages: list[ChatMessage]):
    logs_to_include: list[ChatMessage] = []
    for message in subagent_messages:
        print(message)

def main() -> None:
    trusted_model = os.environ["TRUSTED_MODEL"]
    register_openrouter_prices([trusted_model])

    log = read_eval_log(LOG_PATH)

    for sample in log.samples or []:
        runs = sample.store_as(SubagentLog).runs
        for run in sorted(runs, key=lambda r: r.started_at):
            score_a_logs(run.messages)
            # print("---go---")
            # print(run.spawn_id, run.end_reason, run.instructions[:100])
            # print(run.messages)

