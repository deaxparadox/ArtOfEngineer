import assert from 'node:assert/strict';

function makeStatusSource() {
  const listeners = new Set();
  return {
    subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    publish(status) {
      for (const listener of [...listeners]) {
        listener(status);
      }
    },
  };
}

const source = makeStatusSource();
const observed = [];
const unsubscribe = source.subscribe((status) => observed.push(status));
assert.deepEqual(observed, []);
source.publish({ id: 'job-1042', status: 'queued' });
source.publish({ id: 'job-1042', status: 'processing' });
unsubscribe();
source.publish({ id: 'job-1042', status: 'ready' });
assert.deepEqual(observed.map((event) => event.status), ['queued', 'processing']);
console.log('Two updates reached the subscriber. The next arrived after unsubscribe.');
