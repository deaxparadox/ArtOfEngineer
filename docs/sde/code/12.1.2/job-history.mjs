import assert from 'node:assert/strict';

function makeJobHistory(id) {
  const entries = [];
  return {
    record(status) {
      entries.push(status);
    },
    read() {
      return { id, statuses: [...entries] };
    },
  };
}

const current = makeJobHistory('job-1042');
const earlier = makeJobHistory('job-1041');
const { record, read } = current;
record('queued');
earlier.record('ready');
const saved = read();
record('processing');

assert.deepEqual(saved, { id: 'job-1042', statuses: ['queued'] });
assert.deepEqual(read(), { id: 'job-1042', statuses: ['queued', 'processing'] });
assert.deepEqual(earlier.read(), { id: 'job-1041', statuses: ['ready'] });
console.log('The returned methods retained private, independent job histories.');
