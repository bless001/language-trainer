import { type FormEvent, useEffect, useState } from "react";

import type {
  CefrLevel,
  CorrectionIntensity,
  LearnerSettings,
  LearnerSettingsPatch,
} from "../types/tutor";

interface SettingsPanelProps {
  settings: LearnerSettings | undefined;
  loading: boolean;
  saving: boolean;
  error: string | null;
  onSave: (changes: LearnerSettingsPatch) => void;
}

export function SettingsPanel({ settings, loading, saving, error, onSave }: SettingsPanelProps) {
  const [level, setLevel] = useState<CefrLevel>("A2");
  const [intensity, setIntensity] = useState<CorrectionIntensity>("balanced");
  const [speakingRate, setSpeakingRate] = useState(0.92);

  useEffect(() => {
    if (!settings) return;
    setLevel(settings.cefr_level);
    setIntensity(settings.correction_intensity);
    setSpeakingRate(settings.preferred_speaking_rate);
  }, [settings]);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onSave({
      cefr_level: level,
      correction_intensity: intensity,
      preferred_speaking_rate: speakingRate,
    });
  }

  return (
    <form className="settings-panel" onSubmit={submit} aria-label="Learner settings">
      <div className="settings-heading">
        <div>
          <p className="eyebrow">Learner profile</p>
          <h2>Settings</h2>
        </div>
        <span>{loading ? "Loading…" : error ? "Unavailable" : "Saved locally"}</span>
      </div>

      <label htmlFor="settings-level">Default level</label>
      <select
        id="settings-level"
        value={level}
        onChange={(event) => setLevel(event.target.value as CefrLevel)}
        disabled={loading || saving}
      >
        <option value="A1">A1</option>
        <option value="A2">A2</option>
        <option value="B1">B1</option>
        <option value="B2">B2</option>
      </select>

      <label htmlFor="correction-intensity">Correction style</label>
      <select
        id="correction-intensity"
        value={intensity}
        onChange={(event) => setIntensity(event.target.value as CorrectionIntensity)}
        disabled={loading || saving}
      >
        <option value="gentle">Gentle</option>
        <option value="balanced">Balanced</option>
        <option value="strict">Strict</option>
      </select>

      <label htmlFor="speaking-rate">
        Speaking rate <output>{speakingRate.toFixed(2)}×</output>
      </label>
      <input
        id="speaking-rate"
        type="range"
        min="0.6"
        max="1.4"
        step="0.01"
        value={speakingRate}
        onChange={(event) => setSpeakingRate(Number(event.target.value))}
        disabled={loading || saving}
      />

      <button type="submit" disabled={loading || saving || !settings}>
        {saving ? "Saving…" : "Save settings"}
      </button>
      {error && <p className="settings-error" role="alert">{error}</p>}
    </form>
  );
}
