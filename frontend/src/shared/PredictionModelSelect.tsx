// src/shared/PredictionModelSelect.tsx
// The prediction-model picker. It fetches the list of models itself rather than
// taking it as a prop - the same arrangement as LeagueTable - so any page that
// wants one drops it in and wires nothing but the current value.
//
// Both pages that need it (the season simulator and the predictor) render their
// own instance, and both hit the ["models"] query key, so TanStack Query sends a
// single request and serves the second component from its cache.

import { getModels } from "../backend-requests/predictions";
import { useQuery } from "@tanstack/react-query";

type PredictionModelSelectProps = {
  value: string;
  onChange: (name: string) => void;
};

function PredictionModelSelect({
  value,
  onChange,
}: PredictionModelSelectProps) {
  const { data, isError } = useQuery({
    queryKey: ["models"],
    queryFn: getModels,
  });

  // No loading branch on purpose: a "Loading..." line would flash in place of
  // the picker and push the rest of the page around for a few milliseconds.
  if (isError) return <p>Failed to load models</p>;
  if (!data) return null;
  return (
    <select
      value={value}
      onChange={(e) => onChange(e.target.value)}
      className="border rounded px-2 py-1"
    >
      {/* name is the id that travels in ?model=, label is what a human reads */}
      {data.map((model) => (
        <option key={model.name} value={model.name} title={model.description}>
          {model.label}
        </option>
      ))}
    </select>
  );
}

export default PredictionModelSelect;
