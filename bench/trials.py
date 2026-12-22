"""One-factor trials. The first entry in each group is the unchanged pass."""
ROUNDS = 50

TRIALS = {
    "error": ("error", "error-w10", "error-w100"),
    "inline-v1": ("inline-v1", "inline-v1-b1500-f8", "inline-v1-b6000-f8",
                  "inline-v1-b3000-f4", "inline-v1-b3000-f16"),
    "inline-v2": ("inline-v2", "inline-v2-b1500-f8", "inline-v2-b6000-f8",
                  "inline-v2-b3000-f4", "inline-v2-b3000-f16"),
    "transition-split": ("transition-split", "transition-split-w10", "transition-split-w100"),
}
TRIAL_MODES = ("O3", *(mode for group in TRIALS.values() for mode in group), "PGO")

# Compare each inliner separately. Both versions make decisions at the same call sites.
MODES = (
    "O3", "O2", *TRIALS,
    "transition-split+inline-v1", "transition-split+inline-v2",
    "error+inline-v1", "error+inline-v2", "error+transition-split",
    "error+transition-split+inline-v1", "error+transition-split+inline-v2", "PGO",
)
BASE = {mode: base for base, group in TRIALS.items() for mode in group}


def base_mode(mode):
    return "+".join(BASE.get(part, part) for part in mode.split("+"))


def configured(modes, winners):
    settings = dict(zip(TRIALS, winners, strict=True))
    return tuple("+".join(settings.get(part, part) for part in mode.split("+")) for mode in modes)
