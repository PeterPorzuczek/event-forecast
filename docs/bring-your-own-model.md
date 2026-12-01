# Bring your own model

Implement `fit(panel) -> self` and
`predict(panel, target_date, data_through_date) -> numpy.ndarray`. Return one finite,
nonnegative expected count in the panel's first-occurrence `(area, category)` order.
The evaluator performs the shared integer rounding, so do not round in your model.
Use the neutral `date`, `area`, `category`, `count` and `complete` columns.

Each factory invocation must return a fresh object. `fit` must return it. The
evaluator supplies only the prefix through the cutoff to both methods; fitting
must ignore missing counts. Historical feature construction must use the same
per-row lag. Do not retain a pre-fitted model trained on later labels or read other
data behind the evaluator's back.

The following is an adapter pattern for your own estimator, not a new bundled model:

```python
from event_forecast import Candidate, Model, evaluate, holdout_report, select

# YourEstimator implements Model and is configured with the same lag as plan.
custom = Candidate(
    name="my_estimator",
    factory=lambda: YourEstimator(lag_days=plan.lag_days),
    baseline=False,
    parameters_json='{"lag_days": 2}',
)
results = [evaluate(factory, panel, plan) for factory in [*baselines, custom]]
decision = select(results)  # Includes at least one baseline.
saved_decision = decision.to_json()  # Persist before requesting the holdout.
report = holdout_report(decision, panel, [*baselines, custom])
```

Declare every configuration value in `parameters_json` and keep factories stable.
If the model exposes `lag_days`, it must equal `plan.lag_days`. Candidate definitions
are checked against the saved decision before holdout evaluation. A protocol
cannot verify the contents of arbitrary custom Python code or whether its declared
parameters accurately describe the implementation. The custom-model author owns
those guarantees and model persistence. The built-in `save_model` intentionally
accepts only built-in model classes.

Choose folds and candidates before examining holdout scores. Return new arrays;
do not mutate the supplied panel. `EvaluationResult.predictions` returns a fresh
DataFrame, and editing it cannot change the frozen result or decision.
