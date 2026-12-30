import assert from 'node:assert/strict';

async function readJob(id, request) {
  const response = await request(id);
  if (!response.ok) {
    throw new Error(`Job request failed (${response.status})`);
  }
  return response.json();
}

async function loadPair(ids, request) {
  const reads = ids.map((id) => readJob(id, request));
  return Promise.all(reads);
}

const pending = new Map();
function soon(id) {
  const { promise, resolve } = Promise.withResolvers();
  pending.set(id, resolve);
  return promise;
}

const pair = loadPair(['job-1041', 'job-1042'], soon);
assert.deepEqual([...pending.keys()], ['job-1041', 'job-1042']);
pending.get('job-1042')(Response.json({ status: 'processing' }));
pending.get('job-1041')(Response.json({ status: 'ready' }));
assert.deepEqual(await pair, [{ status: 'ready' }, { status: 'processing' }]);

await assert.rejects(readJob('job-0000', async () => new Response(null, { status: 404 })),
                     { message: 'Job request failed (404)' });
await assert.rejects(readJob('job-1042', async () => { throw new TypeError('Offline'); }),
                     { message: 'Offline' });
console.log('Both reads started before either completed; HTTP and network failures rejected.');
