// Executes the function nodes of nodered/flows.json outside Node-RED (simulation helper).
// Reads {"topic","payload"} JSON lines on stdin, follows the flow wires exactly like
// Node-RED would, and prints {"publish":{topic,payload}} / {"status"} / {"log"} lines.
// The real system runs the same flows.json in the Node-RED container.
'use strict';
const fs = require('fs');
const readline = require('readline');

const flows = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const byId = Object.fromEntries(flows.map((n) => [n.id, n]));
const flowCtx = {};
const env = { get: (k) => process.env[k] };
const flow = { get: (k) => flowCtx[k], set: (k, v) => { flowCtx[k] = v; } };
const out = (o) => process.stdout.write(JSON.stringify(o) + '\n');
let influxWrites = 0;

const fns = {};
for (const n of flows.filter((n) => n.type === 'function')) {
  const node = {
    status: (s) => out({ status: { node: n.name, ...s } }),
    log: (m) => out({ log: `${n.name}: ${m}` }),
    warn: (m) => out({ log: `WARN ${n.name}: ${m}` }),
    error: (m) => out({ log: `ERROR ${n.name}: ${m}` }),
  };
  const body = new Function('msg', 'node', 'env', 'flow', 'global', 'context', n.func);
  if (n.initialize) new Function('node', 'env', 'flow', 'global', 'context', n.initialize)(node, env, flow, {}, {});
  fns[n.id] = (msg) => body(msg, node, env, flow, {}, {});
}

function deliver(id, msg) {
  const n = byId[id];
  if (!n || !msg) return;
  switch (n.type) {
    case 'switch': {
      n.rules.forEach((r, i) => {
        const v = r.t === 'regex' ? new RegExp(r.v, r.case ? '' : 'i').test(String(msg[n.property]))
                : r.t === 'neq' ? String(msg[n.property]) !== String(r.v) : false;
        if (v) (n.wires[i] || []).forEach((t) => deliver(t, { ...msg }));
      });
      break;
    }
    case 'delay':            // status rate limiter: pass through (history disabled in simulation)
      n.wires[0].forEach((t) => deliver(t, msg));
      break;
    case 'function': {
      let res;
      try { res = fns[id](JSON.parse(JSON.stringify(msg))); }
      catch (e) { out({ log: `ERROR in "${n.name}": ${e.message}` }); return; }
      const arr = n.outputs > 1 ? (res || []) : [res];
      arr.forEach((m, i) => { if (m) (n.wires[i] || []).forEach((t) => deliver(t, m)); });
      break;
    }
    case 'mqtt out':
      out({ publish: { topic: msg.topic || n.topic, payload: msg.payload } });
      break;
    case 'http request':     // InfluxDB write – only happens when INFLUX_TOKEN is set
      influxWrites++;
      break;
    case 'debug':
      out({ log: `debug "${n.name}": ${JSON.stringify(msg.payload)}` });
      break;
    default:
      out({ log: `node type ${n.type} not simulated` });
  }
}

const entry = flows.find((n) => n.type === 'mqtt in');
readline.createInterface({ input: process.stdin }).on('line', (line) => {
  let m;
  try { m = JSON.parse(line); } catch { return; }
  entry.wires[0].forEach((t) => deliver(t, { topic: m.topic, payload: m.payload }));
});
out({ log: `flows.json loaded: ${Object.keys(fns).length} function nodes` });
