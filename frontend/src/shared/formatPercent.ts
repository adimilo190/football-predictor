// src/shared/formatPercent.ts
// Display formatting shared by every view that shows a probability. The backend
// sends probabilities as numbers between 0 and 1, so the multiplication by 100
// lives here once instead of in every piece of JSX that prints one.

// Format a probability (0-1) as a percentage string: 0.234 -> "23.4%".
//
// digits is a parameter rather than a fixed 1 because the sensible precision
// depends on where the number came from. The predictor computes its
// probabilities analytically, so one decimal is honest. The simulator counts
// them over a thousand random seasons, where the Monte Carlo error is around
// 1.5 percentage points - those callers pass digits = 0, because "23.4%" would
// claim a precision that is not there.
export function formatPercent(probability: number, digits = 1): string {
  return `${(probability * 100).toFixed(digits)}%`;
}
