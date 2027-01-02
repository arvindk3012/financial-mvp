"use client";
import { useState } from "react";
import { Check, Palette, RotateCcw } from "lucide-react";
import { api } from "../common";
import { useLanguage } from "../language";

const presets = [
  ["Lagoon", "लैगून", ["#0b887a", "#13518b", "#26bea5"]],
  ["Sunset", "सूर्यास्त", ["#ff9546", "#e34463", "#6434bf"]],
  ["Aurora", "ऑरोरा", ["#18bc85", "#ff962e", "#2976ef"]],
  ["Indigo", "इंडिगो", ["#2764e7", "#763fc4", "#dd66ae"]],
  ["Forest", "वन", ["#104938", "#2fa375", "#b5d760"]],
  ["Ocean", "सागर", ["#152b72", "#127dc3", "#30d9dd"]],
];
const gradient = (colors, angle) =>
  "linear-gradient(" + angle + "deg," + colors.join(",") + ")";
export function themeStyle(theme) {
  if (!theme) return {};
  const [a, b, c] = theme.colors;
  return {
    "--wash": gradient(theme.colors, theme.angle),
    "--first": a,
    "--middle": b,
    "--last": c,
  };
}

export default function ThemeEditor({ saved, draft, preview, commit }) {
  const t = useLanguage();
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState("");
  const value = draft === undefined ? saved : draft;
  const { colors, angle } = value ?? { colors: presets[0][2], angle: 125 };
  function edit(next) {
    preview(next);
    setStatus("");
  }
  async function save() {
    setBusy(true);
    setStatus("");
    try {
      const result = await api("me/theme", { theme: value }, "PATCH");
      commit(result.theme);
      setStatus("saved");
    } catch {
      setStatus("error");
    } finally {
      setBusy(false);
    }
  }
  return (
    <article className="theme-editor">
      <h3>
        <Palette size={21} /> {t("Workspace colours", "कार्यक्षेत्र के रंग")}
      </h3>
      <p>
        {t(
          "Choose a gradient or mix your own. Save to use it on all your devices.",
          "ग्रेडिएंट चुनें या अपने रंग मिलाएँ। सभी डिवाइस पर उपयोग के लिए सहेजें।",
        )}
      </p>
      <fieldset disabled={busy}>
        <div className="swatches">
          {presets.map(([en, hi, stops]) => {
            const active = !!value && stops.every((c, i) => c === colors[i]);
            return (
              <button
                key={en}
                aria-pressed={active}
                onClick={() => edit({ colors: stops, angle })}
              >
                <span style={{ background: gradient(stops, angle) }} />
                {t(en, hi)}
                {active && <Check />}
              </button>
            );
          })}
        </div>
        <div className="mix">
          {[
            t("Start colour", "पहला रंग"),
            t("Middle colour", "बीच का रंग"),
            t("End colour", "अंतिम रंग"),
          ].map((label, i) => (
            <label key={i}>
              {label}
              <input
                type="color"
                aria-label={label}
                value={colors[i]}
                onChange={(e) =>
                  edit({
                    angle,
                    colors: colors.map((c, j) =>
                      i === j ? e.target.value : c,
                    ),
                  })
                }
              />
              <code>{colors[i]}</code>
            </label>
          ))}
        </div>
        <label>
          {t("Direction", "दिशा")} · {angle}°
          <input
            aria-label={t("Gradient direction", "ग्रेडिएंट की दिशा")}
            type="range"
            min="0"
            max="360"
            value={angle}
            onChange={(e) => edit({ colors, angle: Number(e.target.value) })}
          />
        </label>
        <div
          className="colour-strip"
          style={{
            background: value
              ? gradient(colors, angle)
              : "linear-gradient(125deg,#106e73,#092439,#167f7b)",
          }}
        />
        <div className="actions">
          <button disabled={draft === undefined} onClick={save}>
            {t("Save theme", "थीम सहेजें")}
          </button>
          <button className="ghost" onClick={() => edit(null)}>
            <RotateCcw />
            {t("Reset to default", "मूल थीम चुनें")}
          </button>
          {draft !== undefined && (
            <button className="ghost" onClick={() => edit(undefined)}>
              {t("Cancel", "रद्द करें")}
            </button>
          )}
        </div>
      </fieldset>
      {status === "error" ? (
        <p role="alert">
          {t("Could not save. Please retry.", "सहेजा नहीं जा सका। फिर प्रयास करें।")}
        </p>
      ) : (
        <small role="status">
          {status === "saved"
            ? t("Theme saved", "थीम सहेजी गई")
            : draft !== undefined
              ? t("Preview · Save to keep changes", "पूर्वावलोकन · बदलाव सहेजें")
              : !saved
                ? t("Default theme", "मूल थीम")
                : ""}
        </small>
      )}
    </article>
  );
}
