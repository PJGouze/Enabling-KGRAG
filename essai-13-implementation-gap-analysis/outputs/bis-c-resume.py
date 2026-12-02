"""Run the historical bis-C driver for target/seed pairs missing from the first run."""
from pathlib import Path
import re
import sys

completed = {
    (target, int(seed))
    for target, seed in re.findall(
        r'^([ABC]) (\d+) \d+ \d+$', Path(sys.argv[1]).read_text(), re.M
    )
}
sys.path.insert(0, str(Path('essai-12-C-bis-benchmark-evaluation/C-capacity-aware-composer/controles').resolve()))
import rejouer

read = rejouer.read
active_target = None

class Seeds(list):
    def __iter__(self):
        return (seed for seed in super().__iter__() if (active_target, seed) not in completed)

class Weights(dict):
    def items(self):
        global active_target
        for target, weights in super().items():
            active_target = target
            yield target, weights

def read_for_remaining_pairs(path):
    value = read(path)
    if path == rejouer.HERE / 'configurations/protocole.json':
        value['paired_seeds'] = Seeds(value['paired_seeds'])
    if path == rejouer.B / 'configurations/nobel-weights.json':
        return Weights(value)
    return value

print('Completed pairs excluded from retry:', sorted(completed), flush=True)
rejouer.read = read_for_remaining_pairs
rejouer.main()
