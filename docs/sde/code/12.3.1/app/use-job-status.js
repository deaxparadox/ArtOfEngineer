import { useEffect, useState } from 'react';

export default function useJobStatus(jobId, revision) {
  const [result, setResult] = useState(null);

  useEffect(() => {
    if (!jobId) return;
    const controller = new AbortController();
    let current = true;

    async function load() {
      try {
        const response = await fetch(`/api/jobs/${encodeURIComponent(jobId)}`, {
          signal: controller.signal,
        });
        if (!response.ok) throw new Error(`Status request failed (${response.status})`);
        const job = await response.json();
        if (current) setResult({ jobId, revision, kind: 'loaded', job });
      } catch (error) {
        if (current) setResult({ jobId, revision, kind: 'error', message: error.message });
      }
    }
    load();

    return () => {
      current = false;
      controller.abort();
    };
  }, [jobId, revision]);

  if (result && result.jobId === jobId && result.revision === revision) return result;
  return { kind: 'loading' };
}
