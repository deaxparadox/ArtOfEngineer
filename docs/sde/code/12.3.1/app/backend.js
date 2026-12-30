import 'server-only';

const statuses = new Set(['queued', 'processing', 'ready']);

function isJob(job) {
  return job !== null && typeof job === 'object'
    && typeof job.id === 'string' && typeof job.invoice === 'string'
    && statuses.has(job.status);
}

async function request(path) {
  const origin = process.env.FREIGHT_BACKEND_ORIGIN ?? 'http://127.0.0.1:3113';
  return fetch(new URL(path, origin), {
    cache: 'no-store',
    signal: AbortSignal.timeout(3000),
  });
}

export async function getJobs() {
  const response = await request('/jobs');
  if (!response.ok) throw new Error('Unable to read the freight queue');
  const jobs = await response.json();
  if (!Array.isArray(jobs) || !jobs.every(isJob)) throw new Error('Invalid jobs response');
  return jobs;
}

export async function getJob(id) {
  const response = await request(`/jobs/${encodeURIComponent(id)}`);
  if (response.status === 404) return null;
  if (!response.ok) throw new Error('Unable to read freight status');
  const job = await response.json();
  if (!isJob(job) || job.id !== id) throw new Error('Invalid job response');
  return job;
}
