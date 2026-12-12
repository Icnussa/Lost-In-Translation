// Lost in Translation — tiny game server for Render.
// Serves the game from /public and relays each player's state between phones in the same room.
// The host's phone runs the game; this server only passes messages along.
const http = require('http');
const fs = require('fs');
const path = require('path');
const { WebSocketServer } = require('ws');

const PORT = process.env.PORT || 3000;
const PUBLIC = path.join(__dirname, 'public');
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.png': 'image/png', '.svg': 'image/svg+xml', '.ico': 'image/x-icon', '.json': 'application/json', '.mp3': 'audio/mpeg', '.webmanifest': 'application/manifest+json', '.txt': 'text/plain; charset=utf-8', '.xml': 'application/xml; charset=utf-8' };

const server = http.createServer((req, res) => {
  const url = decodeURIComponent((req.url || '/').split('?')[0]);
  if (url === '/health') { res.writeHead(200, { 'Content-Type': 'text/plain', 'Access-Control-Allow-Origin': '*', 'Cache-Control': 'no-store' }); return res.end('ok'); }
  if (url === '/audio-list') {
    // Which countries have recorded voices (folder names in public/audio).
    let names = [];
    try { names = fs.readdirSync(path.join(PUBLIC, 'audio'), { withFileTypes: true }).filter(d => d.isDirectory()).map(d => d.name); } catch {}
    res.writeHead(200, { 'Content-Type': 'application/json', 'Cache-Control': 'no-cache' });
    return res.end(JSON.stringify(names));
  }
  let file = path.normalize(path.join(PUBLIC, url === '/' ? 'index.html' : url));
  if (!file.startsWith(PUBLIC)) { res.writeHead(403); return res.end(); }
  fs.readFile(file, (err, data) => {
    if (err) { res.writeHead(404, { 'Content-Type': 'text/plain' }); return res.end('Not found'); }
    res.writeHead(200, { 'Content-Type': TYPES[path.extname(file)] || 'application/octet-stream', 'Cache-Control': 'no-cache' });
    res.end(data);
  });
});

// rooms: name -> Map(socketId -> { ws, presence })
const rooms = new Map();
const MAX_PRESENCE = 16 * 1024;
const ROOM_RE = /^[a-z0-9][a-z0-9_.-]{0,47}$/;
let nextId = 1;

function send(ws, msg) { if (ws.readyState === 1) ws.send(JSON.stringify(msg)); }
function broadcast(name) {
  const room = rooms.get(name);
  if (!room) return;
  const peers = [...room.entries()].map(([id, m]) => ({ id, p: m.presence }));
  for (const [id, m] of room) send(m.ws, { t: 'peers', me: id, peers });
}
function leave(ws) {
  if (!ws.room) return;
  const room = rooms.get(ws.room);
  if (room) {
    room.delete(ws.id);
    if (room.size === 0) rooms.delete(ws.room); else broadcast(ws.room);
  }
  ws.room = null;
}

const wss = new WebSocketServer({ server, path: '/ws', maxPayload: 64 * 1024 });
wss.on('connection', ws => {
  ws.id = 'p' + (nextId++).toString(36);
  ws.room = null;
  ws.alive = true;
  ws.on('pong', () => { ws.alive = true; });
  ws.on('message', raw => {
    let m; try { m = JSON.parse(raw); } catch { return; }
    if (!m || typeof m !== 'object') return;
    if (m.t === 'join' && typeof m.room === 'string' && ROOM_RE.test(m.room)) {
      leave(ws);
      ws.room = m.room;
      if (!rooms.has(m.room)) rooms.set(m.room, new Map());
      const p = m.p && typeof m.p === 'object' ? m.p : {};
      rooms.get(m.room).set(ws.id, { ws, presence: JSON.stringify(p).length <= MAX_PRESENCE ? p : {} });
      broadcast(m.room);
    } else if (m.t === 'pres' && ws.room && m.p && typeof m.p === 'object') {
      if (JSON.stringify(m.p).length > MAX_PRESENCE) return;
      const me = rooms.get(ws.room)?.get(ws.id);
      if (me) { me.presence = m.p; broadcast(ws.room); }
    } else if (m.t === 'leave') {
      leave(ws);
    } else if (m.t === 'ping') {
      send(ws, { t: 'pong' });
    }
  });
  ws.on('close', () => leave(ws));
});

// Drop dead connections (phones that locked or lost signal) so they leave their room.
setInterval(() => {
  for (const ws of wss.clients) {
    if (!ws.alive) { ws.terminate(); continue; }
    ws.alive = false;
    try { ws.ping(); } catch {}
  }
}, 25000);

server.listen(PORT, () => console.log(`Lost in Translation running on port ${PORT}`));
