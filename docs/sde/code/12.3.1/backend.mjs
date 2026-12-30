import { createServer } from 'node:http';

const jobs = [
  { id: 'job-1041', invoice: 'F-1041', status: 'ready' },
  { id: 'job-1042', invoice: 'F-1042', status: 'processing' },
  { id: 'job-1043', invoice: 'F-1043', status: 'queued' },
];

function send(response, status, body) {
  response.writeHead(status, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' });
  response.end(JSON.stringify(body));
}

const server = createServer((request, response) => {
  if (request.method !== 'GET') {
    response.setHeader('Allow', 'GET');
    return send(response, 405, { error: 'Only GET is supported' });
  }
  const path = new URL(request.url, 'http://localhost').pathname;
  if (path === '/jobs') return send(response, 200, jobs);
  const id = path.match(/^\/jobs\/(job-[0-9]{4})$/)?.[1];
  const job = jobs.find((current) => current.id === id);
  return job
    ? send(response, 200, job)
    : send(response, 404, { error: 'Job not found' });
});

server.listen(3113, '127.0.0.1', () => console.log('Freight fixture listens on 127.0.0.1:3113'));
