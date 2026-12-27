import type { ScopeField } from "./api/client";

export const scopeLabels = {
  trigger: "Zdarzenie uruchamiające",
  outcome: "Rezultat procesu",
  roles: "Role odpowiedzialne",
  boundary: "Granice procesu",
  purpose: "Cel analizy",
} satisfies Record<ScopeField, string>;
