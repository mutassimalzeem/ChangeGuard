import assert from "node:assert/strict";
import { test } from "node:test";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import {
  SurveyFields,
  surveyAnswers,
  utcMonday,
} from "../components/weekly-survey.ts";

test("weekly survey renders every field and distinguishes zero, unknown and no experience", () => {
  const html = renderToStaticMarkup(createElement(SurveyFields));
  const form = new FormData();
  form.set("review_minutes", "0");
  form.set("approval_experience", "not_observed");
  const answers = surveyAnswers(form);
  assert.equal(Object.keys(answers).length, 15);
  for (const field of Object.keys(answers))
    assert.ok(html.includes('name="' + field + '"'));
  assert.equal(answers.review_minutes, 0);
  assert.equal(answers.saved_minutes, null);
  assert.equal(answers.approval_experience, "not_observed");
  assert.equal(utcMonday(new Date("2027-01-03T23:59:59Z")), "2026-12-28");
});

test("onboarding redeems a private code in the request body and opens the assigned pilot", async () => {
  const { client } = await import("../lib/api/client.ts");
  const { pilotApi } = await import("../lib/api/pilot.ts");
  const original = client.defaults.adapter;
  const id = "eea20e0b-c1af-46b1-a01e-2acff3e8cbfd";
  const token = "t".repeat(43);
  const calls: unknown[] = [];
  client.defaults.adapter = async (config) => {
    calls.push([config.method, config.url, JSON.parse(config.data)]);
    return {
      config,
      status: 200,
      statusText: "OK",
      headers: {},
      data: config.url?.endsWith("/accept")
        ? { project_id: id }
        : { token, expires_at: "2026-11-26T12:00:00Z" },
    };
  };
  try {
    const invitation = await pilotApi.invite(id, "crew@example.invalid");
    assert.equal((await pilotApi.redeem(invitation.token)).project_id, id);
    assert.deepEqual(calls, [
      [
        "post",
        `/pilot/projects/${id}/invitations`,
        { email: "crew@example.invalid" },
      ],
      ["post", "/pilot/invitations/accept", { token }],
    ]);
  } finally {
    client.defaults.adapter = original;
  }
});
