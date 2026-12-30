import assert from 'node:assert/strict';

const trace = [];
const { promise: timerFinished, resolve: finish } = Promise.withResolvers();
trace.push('handler starts');

setTimeout(() => {
  trace.push('timer');
  finish();
}, 0);

Promise.resolve().then(() => {
  trace.push('promise reaction');
  queueMicrotask(() => trace.push('nested microtask'));
});
queueMicrotask(() => trace.push('second microtask'));
trace.push('handler ends');

await timerFinished;
assert.deepEqual(trace, [
  'handler starts', 'handler ends', 'promise reaction',
  'second microtask', 'nested microtask', 'timer',
]);
console.log(trace.join(' -> '));
