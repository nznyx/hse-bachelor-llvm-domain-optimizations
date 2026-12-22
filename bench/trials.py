"""One-factor trials. The first entry in each group is the unchanged pass."""
TRIALS = {
    "error": ("error", "error-w10", "error-w100"),
    "inline-v1": ("inline-v1", "inline-v1-b1500-f8", "inline-v1-b6000-f8",
                  "inline-v1-b3000-f4", "inline-v1-b3000-f16"),
    "inline-v2": ("inline-v2", "inline-v2-b1500-f8", "inline-v2-b6000-f8",
                  "inline-v2-b3000-f4", "inline-v2-b3000-f16"),
    "transition-split": ("transition-split", "transition-split-w10", "transition-split-w100"),
}
TRIAL_MODES = ("O3", *(mode for group in TRIALS.values() for mode in group), "PGO")
