# MDA Analysis

MDA = Mechanics → Dynamics → Aesthetics.

Sight Creative must evaluate whether implemented mechanics produced the intended dynamics and aesthetics.

## Inputs

```text
DesignExperiment
SightEvidenceBundle
TelemetryTrace
PlaytestResultSummary
PlaywriteSummary
Human notes
```

## Output

```text
MDAAnalysis
```

## Required sections

```text
1. Intended aesthetics
2. Implemented mechanics
3. Predicted dynamics
4. Observed dynamics
5. Evidence by source
6. Mismatch analysis
7. Degenerate strategies
8. Legibility analysis
9. Confidence levels
10. Recommendation: accept, reject, iterate, or reframe
```

## Example finding

```yaml
mechanic: momentum debt dash
predicted_dynamic: players chain dash into risky repayment windows
observed_dynamic: player used dash only to escape, not to create attack windows
aesthetic_confidence:
  speed: 0.8
  tension: 0.4
  mastery: 0.3
recommendation: reframe
reason: evidence suggests dash works better as enemy bait than speed expression
```

## Rule

Functional correctness is not design success.
