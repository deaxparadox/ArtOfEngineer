import { getJobs } from './backend';
import JobMonitor from './job-monitor';

export const dynamic = 'force-dynamic';

export default async function FreightPage() {
  const jobs = await getJobs();
  return (
    <main className="mx-auto max-w-5xl px-5 py-12 sm:px-10">
      <header className="mb-8">
        <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">Freight queue</h1>
        <p className="mt-2 text-sm text-slate-600">Select an invoice to check its processing status.</p>
      </header>
      <JobMonitor jobs={jobs} />
    </main>
  );
}
