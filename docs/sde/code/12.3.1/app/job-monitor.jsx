'use client';

import { useState } from 'react';
import useJobStatus from './use-job-status';

const statusStyle = {
  queued: 'bg-amber-50 text-amber-900',
  processing: 'bg-sky-50 text-sky-900',
  ready: 'bg-teal-50 text-teal-900',
};

function StatusBadge({ status }) {
  return (
    <span className={`inline-block rounded-full px-3 py-1 text-xs font-semibold capitalize ${statusStyle[status]}`}>
      {status}
    </span>
  );
}

export default function JobMonitor({ jobs }) {
  const [selectedId, setSelectedId] = useState(jobs[0]?.id ?? null);
  const [revision, setRevision] = useState(0);
  const selected = jobs.find((job) => job.id === selectedId) ?? jobs[0];
  const status = useJobStatus(selected?.id, revision);

  if (!selected) return <p>No freight jobs have been submitted.</p>;

  function choose(id) {
    if (id === selected.id) return;
    setSelectedId(id);
    setRevision((previous) => previous + 1);
  }

  return (
    <div className="grid gap-6 md:grid-cols-[2fr_3fr]">
      <section aria-labelledby="invoices" className="rounded-xl border border-slate-200 bg-white p-5">
        <h2 id="invoices" className="mb-4 font-semibold">Invoices</h2>
        <ul className="space-y-2">
          {jobs.map((job) => (
            <li key={job.id}>
              <button
                type="button"
                aria-pressed={selected.id === job.id}
                onClick={() => choose(job.id)}
                className="flex min-h-11 w-full items-center justify-between gap-2 rounded-lg border border-slate-200 px-3 py-2 text-left text-sm hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-700 aria-pressed:border-teal-700 aria-pressed:bg-teal-50"
              >
                <span className="font-semibold">{job.invoice}</span>
                <StatusBadge status={job.status} />
              </button>
            </li>
          ))}
        </ul>
      </section>
      <section aria-labelledby="detail" className="rounded-xl border border-slate-200 bg-white p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 id="detail" className="font-semibold">Job details</h2>
          <button
            type="button"
            className="min-h-11 rounded-lg bg-teal-800 px-4 text-sm font-semibold text-white hover:bg-teal-900 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-700"
            onClick={() => setRevision((previous) => previous + 1)}
          >
            Refresh status
          </button>
        </div>
        <p className="mt-5 text-2xl font-semibold">{selected.invoice}</p>
        <div role="status" className="mt-3 text-sm text-slate-700">
          {status.kind === 'loading' && 'Checking status…'}
          {status.kind === 'loaded' && <StatusBadge status={status.job.status} />}
          {status.kind === 'error' && status.message}
        </div>
      </section>
    </div>
  );
}
