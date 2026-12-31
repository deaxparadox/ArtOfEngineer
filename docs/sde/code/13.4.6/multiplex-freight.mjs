import assert from 'node:assert/strict';
import { once } from 'node:events';
import { connect, createServer } from 'node:http2';

const slowArrived = Promise.withResolvers();
let sessions = 0;
const server = createServer();
server.on('session', () => sessions++);
server.on('stream', (stream, headers) => {
  if (headers[':path'] === '/slow') {
    slowArrived.resolve(stream);
    return;
  }
  stream.end('ready');
});
server.listen(0, '127.0.0.1');
await once(server, 'listening');

const client = connect(`http://127.0.0.1:${server.address().port}`);

function read(path) {
  const stream = client.request({ ':path': path });
  const chunks = [];
  stream.setEncoding('utf8');
  stream.on('data', (chunk) => chunks.push(chunk));
  stream.end();
  return { stream, body: once(stream, 'end').then(() => chunks.join('')) };
}

try {
  const slow = read('/slow');
  const held = await slowArrived.promise;
  const fast = read('/fast');
  assert.equal(await fast.body, 'ready');
  assert.equal(held.writableEnded, false);
  assert.equal(sessions, 1);
  assert.notEqual(slow.stream.id, fast.stream.id);
  held.end('processed');
  assert.equal(await slow.body, 'processed');
  console.log('Fast stream finished while slow stream was open on the same HTTP/2 session.');
} finally {
  client.destroy();
  server.close();
  await once(server, 'close');
}
