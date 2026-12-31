"use client";
import { useState, useEffect } from "react";
import { api } from "./common";
import { useLanguage } from "./language";

export function usePanel(path) {
  const t = useLanguage(),
    [data, set] = useState(null),
    [error, fail] = useState(""),
    [busy, wait] = useState(false);
  async function run(fn) {
    wait(true);
    fail("");
    try {
      await fn();
      set(await api(path));
    } catch (e) {
      fail(t(e.message, "अनुरोध पूरा नहीं हुआ। जानकारी और सेवा की स्थिति जाँचें।"));
    } finally {
      wait(false);
    }
  }
  useEffect(() => {
    run(() => {});
  }, [path]);
  return {
    data,
    run,
    busy,
    notice: error ? (
      <p role="alert">{error}</p>
    ) : busy ? (
      <p role="status">{t("Please wait…", "कृपया प्रतीक्षा करें…")}</p>
    ) : null,
  };
}
