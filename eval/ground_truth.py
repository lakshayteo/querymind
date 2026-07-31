"""
Ground-truth answers for the benchmark, computed with hand-verified SQL
(not the agent's SQL). Used by run_eval.py to check whether the agent's
final answer was actually CORRECT, not just whether it executed without
crashing.

Each question maps to a list of "requirement groups". Every group must be
satisfied by the agent's answer text, but within a group any ONE of the
listed variants counts (e.g. "11230" OR "11,230" both satisfy the same
requirement -- they're just formatting differences, not different facts).
"""

GROUND_TRUTH = {
    1: [["200"]],
    2: [["North"], ["49"]],
    3: [["240.18"]],
    4: [["Books"]],
    5: [["1021"]],
    6: [["166"]],
    7: [["East"]],
    8: [["West"]],
    9: [["1876914.34", "1,876,914.34"]],
    10: [["38"]],
    11: [["Sports_Product_6", "265"]],
    12: [["11.27"]],
    13: [["16"], ["6"], ["15"], ["11"], ["12"]],
    14: [["11230", "11,230"]],
    15: [["Apparel"]],
    16: [["149"]],
    17: [["7.49"]],
    18: [["28"], ["168"], ["93"]],
    19: [["144"]],
    20: [["Sports_Product_4"]],
    21: [["35"]],
    22: [["99"]],
    23: [["East"], ["39"]],
    24: [["6.76"], ["178.08"]],
    25: [["363"]],
}
