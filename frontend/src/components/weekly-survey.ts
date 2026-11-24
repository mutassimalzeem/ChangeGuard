import { createElement as h } from "react";

const ratings = ["1", "2", "3", "4", "5", "not_observed"] as const;
const frequency = ["none", "once", "multiple", "not_observed"] as const;
const intent = ["yes", "no", "unsure"] as const;
const questions = [
  ["upload_ease", "Ease of uploading documents", ratings],
  ["processing_status_clarity", "Clarity of processing status", ratings],
  ["extracted_field_trust", "Trust in extracted fields", ratings],
  ["evidence_link_trust", "Trust in evidence links", ratings],
  ["risk_usefulness", "Usefulness of detected risks", ratings],
  [
    "false_positives",
    "How often did you see a risk you consider incorrect?",
    frequency,
  ],
  [
    "false_negatives",
    "How often did you notice a risk the system missed?",
    frequency,
  ],
  ["approval_experience", "How well did the approval process work?", ratings],
  ["weekly_use", "Would you use ChangeGuard weekly?", intent],
  ["willingness_to_pay", "Would you pay after the pilot?", intent],
] as const;
const times = [
  ["review_minutes", "Minutes spent reviewing"],
  ["saved_minutes", "Minutes you estimate you saved"],
] as const;
const comments = [
  ["missing_features", "Which features were missing?"],
  ["blocking_issues", "What blocked your work?"],
  ["renewal_outcome", "What outcome would justify renewal?"],
] as const;
const fieldClass =
  "block mt-1 w-full rounded border border-border bg-surface p-2";
export function surveyAnswers(data: FormData) {
  const answers: Record<string, string | number | null> = {};
  for (const [name] of [...questions, ...comments])
    answers[name] = String(data.get(name) ?? "");
  for (const [name] of times) {
    const raw = data.get(name);
    answers[name] = raw === null || raw === "" ? null : Number(raw);
  }
  return answers;
}
export function SurveyFields() {
  return h(
    "div",
    { className: "grid gap-4 sm:grid-cols-2" },
    h(
      "p",
      { className: "sm:col-span-2" },
      "Rate your experience from 1 (low) to 5 (high), or select Not observed.",
    ),
    ...questions.map(([name, label, options]) =>
      h(
        "label",
        { key: name },
        label,
        h(
          "select",
          { name, required: true, defaultValue: "", className: fieldClass },
          h("option", { value: "", disabled: true }, "Choose an answer"),
          ...options.map((value) =>
            h(
              "option",
              { key: value, value },
              value === "not_observed"
                ? "Not observed"
                : value.charAt(0).toUpperCase() + value.slice(1),
            ),
          ),
        ),
      ),
    ),
    h(
      "p",
      { className: "sm:col-span-2" },
      "Leave minutes blank if unknown. Enter 0 if you measured none.",
    ),
    ...times.map(([name, label]) =>
      h(
        "label",
        { key: name },
        label,
        h("input", {
          name,
          type: "number",
          min: 0,
          max: 10080,
          step: 1,
          className: fieldClass,
        }),
      ),
    ),
    h(
      "p",
      { className: "sm:col-span-2" },
      "Optional comments are visible to pilot administrators. Describe the product experience without including document contents or prices.",
    ),
    ...comments.map(([name, label]) =>
      h(
        "label",
        { key: name },
        label,
        h("textarea", { name, maxLength: 1000, className: fieldClass }),
      ),
    ),
  );
}

export function utcMonday(now: Date) {
  const day = new Date(now);
  day.setUTCDate(day.getUTCDate() - ((day.getUTCDay() + 6) % 7));
  return day.toISOString().slice(0, 10);
}
