// Unsaid in the browser. No upload, no storage: the logs stay in this tab.
//   await start(onProgress)  ->  loads Python (about 6 MB from cdn.jsdelivr.net, once)
//   await tools(log)         ->  {tools: [...], jobs: n}
//   await check({old, new, undo: [{name, text}], again: [log], also: [log], actions: ['refund'], key})
// A log is a string or a File. A failure rejects with an Error that a visitor can read.
let worker, ready, progress, id = 0;
const waiting = new Map();

function ask(op, args) {
  if (!worker) {
    worker = new Worker(new URL('try-worker.js', import.meta.url), { type: 'module' });
    worker.onmessage = ({ data }) => {
      if (data.progress) return progress?.(data.progress);
      const [resolve, reject] = waiting.get(data.id);
      waiting.delete(data.id);
      data.error === undefined ? resolve(data.result) : reject(new Error(data.error));
    };
    worker.onerror = () => stop(new Error('The Python worker stopped. Reload the page and try again.'));
  }
  return new Promise((resolve, reject) => {
    waiting.set(++id, [resolve, reject]);
    worker.postMessage({ id, op, args });
  });
}

function stop(error) {
  worker?.terminate();
  worker = ready = undefined;
  for (const [, reject] of waiting.values()) reject(error);
  waiting.clear();
}

export function start(onProgress) {
  progress = onProgress ?? progress;
  return ready ??= ask('start').catch(e => {
    const error = new Error(`Cannot load Python from cdn.jsdelivr.net. Check the connection and try again. (${e.message})`);
    stop(error); // a fresh worker next time, so that a retry can work
    throw error;
  });
}

export const tools = async log => (await start(), ask('tools', log));
export const check = async options => (await start(), ask('check', options));
