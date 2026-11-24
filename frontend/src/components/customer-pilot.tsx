"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { pilotApi } from "@/lib/api/pilot";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/form";
import { SurveyFields, surveyAnswers, utcMonday } from "./weekly-survey";

export function PilotInvitationForm({ project }: { project?: string }) {
  const router = useRouter();
  const [code, setCode] = useState<{
    token: string;
    expires_at: string;
  } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const value = String(new FormData(form).get("recipient") ?? "").trim();
    setBusy(true);
    setCode(null);
    setError("");
    try {
      if (project) setCode(await pilotApi.invite(project, value));
      else
        router.push(
          "/pilot?project=" + (await pilotApi.redeem(value)).project_id,
        );
      form.reset();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Invitation unavailable");
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="rounded-xl border border-border bg-surface p-6">
      <h2 className="text-xl font-semibold">
        {project ? "Invite a participant" : "Join an invited project"}
      </h2>
      <form className="mt-3 grid gap-3" onSubmit={submit}>
        <label>
          {project
            ? "Email of the contractor’s active tenant account"
            : "Invitation code from your pilot administrator"}
          <Input
            name="recipient"
            type={project ? "email" : "password"}
            required
            autoComplete="off"
            maxLength={project ? 320 : 43}
            minLength={project ? 3 : 43}
          />
        </label>
        <Button type="submit" loading={busy}>
          {project ? "Create invitation code" : "Accept invitation"}
        </Button>
      </form>
      {error && <p role="alert">{error}</p>}
      {code && (
        <div role="status" className="mt-3 grid gap-2">
          <label>
            Share this code privately with the participant
            <Input
              readOnly
              value={code.token}
              onFocus={(e) => e.target.select()}
            />
          </label>
          <p>
            Expires {new Date(code.expires_at).toLocaleString()}. A new code
            replaces the earlier code.
          </p>
          <Button variant="secondary" onClick={() => setCode(null)}>
            Hide code
          </Button>
        </div>
      )}
    </section>
  );
}

export function PilotFeedbackPanel({
  project,
  actor,
  measure,
}: {
  project: string;
  actor: string;
  measure: boolean;
}) {
  const currentWeek = utcMonday(new Date());
  const [week, setWeek] = useState(currentWeek);
  const valid =
    !!week &&
    week <= currentWeek &&
    utcMonday(new Date(week + "T00:00:00Z")) === week;
  return (
    <section className="grid gap-4 rounded-xl border border-border bg-surface p-6">
      <h2 className="text-xl font-semibold">Weekly pilot feedback</h2>
      <label>
        Week beginning Monday (UTC)
        <Input
          type="date"
          value={week}
          max={currentWeek}
          onChange={(e) => setWeek(e.target.value)}
        />
      </label>
      {valid ? (
        <FeedbackWeek key={week} {...{ week, project, actor, measure }} />
      ) : (
        <p role="alert">Select a Monday during the pilot.</p>
      )}
    </section>
  );
}
function FeedbackWeek({
  week,
  project,
  actor,
  measure,
}: {
  week: string;
  project: string;
  actor: string;
  measure: boolean;
}) {
  const cache = useQueryClient();
  const key = ["pilot", actor, project];
  const status = useQuery({
    queryKey: [...key, "feedback", week],
    queryFn: () => pilotApi.feedbackStatus(project, week),
  });
  const [showNotes, setShowNotes] = useState(false);
  const notes = useQuery({
    queryKey: [...key, "feedback-notes", week],
    enabled: measure && showNotes,
    queryFn: () => pilotApi.feedbackNotes(project, week),
  });
  const submit = useMutation({
    mutationFn: (data: FormData) =>
      pilotApi.feedback(project, week, surveyAnswers(data)),
    onSuccess: () => {
      cache.setQueryData([...key, "feedback", week], { submitted: true });
      void cache.invalidateQueries({ queryKey: key });
    },
  });
  if (status.isError)
    return (
      <p role="alert">
        {status.error.message}{" "}
        <Button onClick={() => status.refetch()}>Retry</Button>
      </p>
    );
  if (status.isPending) return <p role="status">Loading weekly survey…</p>;
  return (
    <>
      {status.data.submitted ? (
        <p role="status">Your feedback for this week is recorded.</p>
      ) : (
        <form
          className="grid gap-4"
          onSubmit={(e) => {
            e.preventDefault();
            submit.mutate(new FormData(e.currentTarget));
          }}
        >
          <SurveyFields />
          {submit.isError && <p role="alert">{submit.error.message}</p>}
          <Button loading={submit.isPending} type="submit">
            Submit weekly feedback
          </Button>
        </form>
      )}
      {measure && (
        <Button variant="secondary" onClick={() => setShowNotes(!showNotes)}>
          {showNotes
            ? "Hide participant comments"
            : "Read participant comments"}
        </Button>
      )}
      {showNotes &&
        (notes.isError ? (
          <p role="alert">{notes.error.message}</p>
        ) : notes.isPending ? (
          <p>Loading comments…</p>
        ) : (
          <>
            {!notes.data.length && <p>No surveys for this week.</p>}
            {notes.data.map((entry, i) => (
              <dl key={i} className="grid gap-1 border-t border-border py-3">
                {Object.entries(entry).map(([k, v]) => (
                  <div key={k}>
                    <dt className="font-medium">{k.replaceAll("_", " ")}</dt>
                    <dd>{v || "No comment supplied"}</dd>
                  </div>
                ))}
              </dl>
            ))}
          </>
        ))}
    </>
  );
}
