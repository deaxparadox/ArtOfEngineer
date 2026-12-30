import assert from 'node:assert/strict';

function readJobEstimate() {
  if (true) {
    var legacyPages = 12;
    let currentPages = 14;
    const invoiceId = 'F-1042';
    currentPages += 1;
    assert.equal(currentPages, 15);
    assert.equal(invoiceId, 'F-1042');
  }
  assert.throws(() => currentPages, ReferenceError);
  return legacyPages;
}

assert.equal(readJobEstimate(), 12);
{
  assert.throws(() => typeof direction, ReferenceError);
  const direction = 'incoming';
  assert.equal(direction, 'incoming');
}

const job = { id: 'job-1042', status: 'queued' };
job.status = 'processing';
assert.equal(job.status, 'processing');
assert.throws(() => { job = { id: 'job-1041' }; }, TypeError);
console.log('Block and function scope, initialization, and object mutation verified.');
