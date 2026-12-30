import { getJob } from '../../../backend';

function reply(body, status) {
  return Response.json(body, { status, headers: { 'Cache-Control': 'no-store' } });
}

export async function GET(_request, { params }) {
  const { id } = await params;
  if (!/^job-[0-9]{4}$/.test(id)) return reply({ error: 'Invalid job ID' }, 400);

  try {
    const job = await getJob(id);
    return job ? reply(job, 200) : reply({ error: 'Job not found' }, 404);
  } catch {
    return reply({ error: 'Status service unavailable' }, 502);
  }
}
