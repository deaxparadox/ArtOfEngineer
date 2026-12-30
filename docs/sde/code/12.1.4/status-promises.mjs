import assert from 'node:assert/strict';

function statusResponse(id) {
  if (id !== 'job-1042') {
    return Promise.reject(new Error('Unknown job'));
  }
  return Promise.resolve({ id, status: 'processing' });
}

const summary = statusResponse('job-1042')
  .then((job) => job.status)
  .then((status) => status.toUpperCase());
assert.equal(await summary, 'PROCESSING');

await assert.rejects(
  statusResponse('job-0000').then(() => assert.fail('success handler ran')),
  { message: 'Unknown job' },
);

const { promise: slow, resolve: finishSlow } = Promise.withResolvers();
const fast = Promise.resolve('job-1042: processing');
const results = Promise.all([slow, fast]);
finishSlow('job-1041: ready');
assert.deepEqual(await results, ['job-1041: ready', 'job-1042: processing']);
console.log('Chaining, rejection propagation, and input order in Promise.all verified.');
